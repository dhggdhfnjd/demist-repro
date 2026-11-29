"""模型建立、資料集、批次組裝（取代 HF Trainer，方便在 MPS 上控制時間）。"""
import numpy as np
import torch
from torch.utils.data import Dataset

from common import ASSETS, repo_on_path

repo_on_path()
from eeg_sl.models import EEG2Source2EEG_autoregressive, SLTConfig  # noqa: E402

CFG = dict(d_model=256, d_ff=1024, h=8, dropout=0.1, N=6, N_feature_encoder=1, sensor_time=200,
           source_voxel_time=600, tgt_len=5003, K=150, use_embedding=True,
           embedding_type="leadfield_projection", pos_embedding_type="Learned", use_generator="linear",
           sdp_attention=False, regularization_loss="eloreta", reg_alpha=0.1)


def build_model(**over):
    return EEG2Source2EEG_autoregressive(SLTConfig(**{**CFG, **over}))


_LF_SCALE = None


def lf_scale():
    """全域 leadfield 尺度 = 62 通道 Colin27 leadfield 的 sqrt(trace(L W^-1 L^T)/C)（SI 單位下約 1.37e5）。"""
    global _LF_SCALE
    if _LF_SCALE is None:
        L = np.load(f"{ASSETS}/lf62.npy").astype(float)
        Winv = np.linalg.inv(np.load(f"{ASSETS}/eloreta_W62.npy").astype(float).transpose(2, 0, 1))
        _LF_SCALE = float(np.sqrt(np.einsum("cvi,vij,cvj->", L, Winv, L) / L.shape[0]))
    return _LF_SCALE


def normalize_lf(L, W33V=None):
    """所有 leadfield 除以同一個常數 lf_scale()，讓 62 通道那組的 trace(L W^-1 L^T)/C = 1。

    為什麼除：重建項和 eLORETA 項的比例跟 leadfield 單位有關；論文／repo 的 FieldTrip 單位沒公開（PLAN 偏離表）。
    為什麼用同一個常數（修訂 2）：repo 裡各組 leadfield 單位相同，彼此的相對大小有物理意義。
    舊版每組各自除自己的 trace；對 62 通道結果完全相同，對 Localize-MI（256 通道，trace/C 小 1.6 倍）不同。
    eLORETA 的 W 對 L 的尺度不變，所以 W 不用改。
    """
    return L / lf_scale()


class Geometry:
    """一組 montage 的固定幾何：leadfield (C,V,3)、eLORETA (3,3,V)、電極、源點位置。"""

    def __init__(self, lf, W, sensor, source, lf_id):
        lf = normalize_lf(np.asarray(lf, float), np.asarray(W, float))
        self.lf = torch.as_tensor(lf, dtype=torch.float32)
        self.W = torch.as_tensor(W, dtype=torch.float32)
        self.sensor = torch.as_tensor(sensor, dtype=torch.float32)
        self.source = torch.as_tensor(source, dtype=torch.float32)
        self.lf_id = lf_id

    def to(self, dev):
        for k in ("lf", "W", "sensor", "source"):
            setattr(self, k, getattr(self, k).to(dev))
        return self


def colin62():
    return Geometry(np.load(f"{ASSETS}/lf62.npy"), np.load(f"{ASSETS}/eloreta_W62.npy"),
                    np.load(f"{ASSETS}/sensor62.npy"), np.load(f"{ASSETS}/source_pos.npy"), 0)


class WindowSet(Dataset):
    """(N, C, 200) 陣列 + 一組幾何。每窗全域 z-score（同 repo）。"""

    def __init__(self, X, geom):
        self.X, self.g = X, geom

    def __len__(self):
        return len(self.X)

    def __getitem__(self, i):
        x = torch.as_tensor(np.asarray(self.X[i]), dtype=torch.float32)
        x = (x - x.mean()) / x.std().clamp(min=1e-6)
        return x, self.g


def collate(items):
    """同一批只放同一個幾何（同 montage）；leadfield 用 expand 不複製。"""
    xs, gs = zip(*items)
    g = gs[0]
    assert all(h is g for h in gs), "一批只能有一種幾何"
    B = len(xs)
    x = torch.stack(xs).to(g.lf.device)
    C = x.shape[1]
    return dict(src=x, labels=x, src_mask=torch.ones(B, C, device=x.device), sensor_pos=g.sensor.expand(B, -1, -1),
                source_pos=g.source.expand(B, -1, -1), leadfield=g.lf.expand(B, -1, -1, -1),
                leadfield_id=torch.full((B,), g.lf_id, dtype=torch.long, device=x.device),
                eloreta_weight=g.W.expand(B, -1, -1, -1), return_dict=True)


def collate_mixed(items):
    """一批可以放不同人（不同幾何），同 repo 微調：HF RandomSampler 跨受試者洗牌，EEG_2_Source_DataCollector 逐筆疊。

    模型內部對同一個 leadfield_id 只取批中第一筆的 leadfield 建源點 token（repo 原本行為）；
    重建項與 eLORETA 項用每筆自己的 leadfield 與 W。Localize-MI 都是 256 通道，不用補零。
    """
    xs, gs = zip(*items)
    dev = gs[0].lf.device
    x = torch.stack(xs).to(dev)
    B, C = x.shape[:2]
    return dict(src=x, labels=x, src_mask=torch.ones(B, C, device=dev),
                sensor_pos=torch.stack([g.sensor for g in gs]), source_pos=torch.stack([g.source for g in gs]),
                leadfield=torch.stack([g.lf for g in gs]),
                leadfield_id=torch.tensor([g.lf_id for g in gs], dtype=torch.long, device=dev),
                eloreta_weight=torch.stack([g.W for g in gs]), return_dict=True)


def to(batch, dev):
    return {k: (v.to(dev) if torch.is_tensor(v) else v) for k, v in batch.items()}


@torch.no_grad()
def infer_power(model, X, geom, dev, bs=32):
    """回傳每筆每源點 sum_t sum_k |j|²，(N, V)。"""
    model.eval()
    ds = WindowSet(X, geom)
    out = []
    for s in range(0, len(ds), bs):
        b = to(collate([ds[i] for i in range(s, min(s + bs, len(ds)))]), dev)
        b.pop("labels")
        with torch.autocast(dev, dtype=torch.bfloat16):
            o = model(**b)
        h = o.hidden_states.float()  # (B,3,V,T)
        out.append((h ** 2).sum((1, 3)).cpu().numpy())
    return np.concatenate(out)
