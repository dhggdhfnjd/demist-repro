"""D2（診斷，論文沒有這一步）：DEMIST 的訓練目標「解到最好」會定位得多準？DEMIST 離這個最佳解多遠？

DEMIST 的 loss（作者 eeg2source2eeg.py）對一個窗 x（C × T，先 z-score）：
    loss(J) = mean_{c,t} (L J − x)² + α · mean_{v,t} J_vᵀ W_v J_v，α = 0.1
乘上 C·T 後，每個時間點各自是加權最小範數問題，最佳解有公式：
    J* = W⁻¹ Lᵀ (L W⁻¹ Lᵀ + λ I)⁻¹ x，λ = α · C / V
（L 是模型看到的 leadfield，已除以全域常數 lf_scale；62 通道 λ = 0.00124，256 通道 λ = 0.0051。）
J* 就是「DEMIST 練到完美時」的答案；它的 loss 是 DEMIST 能達到的最低值。

λ 跟 leadfield 單位有關（PLAN 修訂 2 第 6 點），所以另外算兩種讀法：
    SI 單位：λ 小約 1.9e10 倍（≈ 0，等於沒有正則化）。
    FieldTrip mm：λ 大約 53 倍（接近標準 eLORETA）。
輸出：
    results/d2_optimum_s1.csv：S1 全部 4,732 筆，每筆三種 λ 的 DLE、SD、AUC。
    results/d2_optimum_lmi.csv：Localize-MI 61 場，三種 λ 的 session DLE、SD、AUC（trial 功率平均，同 r2）。
    results/d2_loss.csv（--loss，要 GPU）：S1 子集與 Localize-MI 子集上，DEMIST 的 loss 與最佳解的 loss。
用法：d2_objective_optimum.py [--loss <pretrain.pt> <finetune.pt>]
"""
import argparse
import os

import numpy as np
import pandas as pd

from common import ASSETS, DATA, RES, load_head, metrics
from model_io import lf_scale

ap = argparse.ArgumentParser()
ap.add_argument("--loss", nargs=2, default=None)
a = ap.parse_args()
ALPHA = 0.1
SCALES = {"SI（≈0）": 1 / 1.9e10, "我們": 1.0, "FieldTrip mm（×53）": 53.0}
src = load_head()["cortex"][0]
pos = np.load(f"{ASSETS}/source_pos.npy").astype(float)
V = len(pos)


def operator(L, W, lam):
    """回傳 A (V*3, C)：J = A x；K = L W⁻¹ Lᵀ。"""
    Winv = np.linalg.inv(W)
    K = np.einsum("cvi,vij,dvj->cd", L, Winv, L)
    M = np.linalg.inv(K + lam * np.eye(len(K)))
    return np.einsum("vij,cvj,cd->vid", Winv, L, M).reshape(V * 3, -1)


def zs(x):
    x = np.asarray(x, float)
    return (x - x.mean()) / x.std()


def power(A, x):
    """sum_t sum_k |j|²，(V,)。"""
    return ((A @ (x @ x.T)) * A).sum(1).reshape(-1, 3).sum(1)


def loss(L, W, A, x):
    J = (A @ x).reshape(V, 3, -1)
    rec = np.mean((np.einsum("cvi,vit->ct", L, J) - x) ** 2)
    reg = np.einsum("vit,vij,vjt->", J, W, J) / (V * x.shape[1])
    return rec + ALPHA * reg, rec, reg


s = lf_scale()
L62 = np.load(f"{ASSETS}/lf62.npy").astype(float) / s
W62 = np.load(f"{ASSETS}/eloreta_W62.npy").astype(float).transpose(2, 0, 1)
lam62 = ALPHA * L62.shape[0] / V

if a.loss is None:
    # ---- S1：每筆 ----
    X = np.load(f"{DATA}/sim_test_S1.npy", mmap_mode="r")
    meta = np.load(f"{DATA}/sim_test_S1_meta.npy")
    ops = {k: operator(L62, W62, lam62 * f) for k, f in SCALES.items()}
    rows = []
    for i in range(len(X)):
        x = zs(X[i])
        v = int(meta[i, 2])
        for k, A in ops.items():
            rows.append((k, int(meta[i, 0]), int(meta[i, 1]), v, meta[i, 3], *metrics(power(A, x), pos, pos[v])))
    df = pd.DataFrame(rows, columns=["lam", "roi", "rep", "vertex", "snr", "dle", "sd", "sd_p", "auc"])
    df.to_csv(os.path.join(RES, "d2_optimum_s1.csv"), index=False)
    print(df.groupby(["lam", "snr"])[["dle", "sd", "auc"]].median().round(3).unstack(0).to_string(), flush=True)

    # ---- Localize-MI：每場（trial 功率平均，同 r2） ----
    rows = []
    for sub in [f"sub-{i:02d}" for i in range(1, 8)]:
        Z = np.load(os.path.join(DATA, "lmi", f"{sub}.npz"))
        L = Z["lf"].astype(float) / s
        W = Z["W"].astype(float).transpose(2, 0, 1)
        lam = ALPHA * L.shape[0] / V
        opsl = {k: operator(L, W, lam * f) for k, f in SCALES.items()}
        for k_, run in enumerate(Z["runs"]):
            Xr = np.load(os.path.join(DATA, "lmi", f"{sub}_{run}.npy"))
            Xz = [zs(x) for x in Xr]
            C = np.mean([x @ x.T for x in Xz], axis=0)
            for k, A in opsl.items():
                P = ((A @ C) * A).sum(1).reshape(-1, 3).sum(1)
                rows.append((k, sub, run, *metrics(P, src, Z["truth"][k_])))
        print(sub, flush=True)
    dl = pd.DataFrame(rows, columns=["lam", "sub", "run", "dle", "sd", "sd_p", "auc"])
    dl.to_csv(os.path.join(RES, "d2_optimum_lmi.csv"), index=False)
    print(dl.groupby("lam")[["dle", "sd", "auc"]].median().round(3).to_string(), flush=True)
else:
    # ---- loss：DEMIST 對最佳解（要 GPU） ----
    import torch

    from model_io import Geometry, build_model, colin62, collate, to, WindowSet
    dev = "mps"
    rows = []

    def model_loss(m, X, g):
        """每窗的 (loss, 重建, 正則)，同作者的公式（bf16 autocast，同訓練）。"""
        out = []
        ds = WindowSet(X, g)
        m.eval()
        with torch.no_grad():
            for b0 in range(0, len(ds), 16):
                b = to(collate([ds[i] for i in range(b0, min(b0 + 16, len(ds)))]), dev)
                with torch.autocast(dev, dtype=torch.bfloat16):
                    o = m(**b)
                J = o.hidden_states.float()                     # (B,3,V,T)
                Lb = b["leadfield"].float()                     # (B,C,V,3)
                xb = b["src"].float()
                rec = ((torch.einsum("bcvi,bivt->bct", Lb, J) - xb) ** 2).mean((1, 2))
                Wb = b["eloreta_weight"].float().permute(0, 3, 1, 2)
                reg = torch.einsum("bivt,bvij,bjvt->b", J, Wb, J) / (J.shape[2] * J.shape[3])
                out += list(zip((rec + ALPHA * reg).cpu().numpy(), rec.cpu().numpy(), reg.cpu().numpy()))
        return out

    models = {}
    for tag, path in (("DEMIST_zeroshot", a.loss[0]), ("DEMIST_ftA_ep10", a.loss[1])):
        m = build_model().to(dev)
        m.load_state_dict(torch.load(path, map_location=dev)["model"])
        models[tag] = m
    # S1 子集：每 ROI 前 2 點
    X = np.load(f"{DATA}/sim_test_S1.npy", mmap_mode="r")
    meta = np.load(f"{DATA}/sim_test_S1_meta.npy")
    keep = np.where(meta[:, 1] < 2)[0]
    Xs = np.asarray(X[keep], np.float32)
    A = operator(L62, W62, lam62)
    for i, x in zip(keep, Xs):
        rows.append(("S1", "最佳解", meta[i, 3], *loss(L62, W62, A, zs(x))))
    g = colin62().to(dev)
    for i, r in zip(keep, model_loss(models["DEMIST_zeroshot"], Xs, g)):
        rows.append(("S1", "DEMIST_zeroshot", meta[i, 3], *r))
    print("S1 loss 好了", flush=True)
    # Localize-MI 子集：每場前 10 個 trial
    for sub in [f"sub-{i:02d}" for i in range(1, 8)]:
        Z = np.load(os.path.join(DATA, "lmi", f"{sub}.npz"))
        L = Z["lf"].astype(float) / s
        W = Z["W"].astype(float).transpose(2, 0, 1)
        A = operator(L, W, ALPHA * L.shape[0] / V)
        G = Geometry(Z["lf"], Z["W"], Z["sensor"], src, 2).to(dev)
        for run in Z["runs"]:
            Xr = np.load(os.path.join(DATA, "lmi", f"{sub}_{run}.npy"))[:10]
            for x in Xr:
                rows.append(("LMI", "最佳解", np.nan, *loss(L, W, A, zs(x))))
            for tag, m in models.items():
                for r in model_loss(m, Xr, G):
                    rows.append(("LMI", tag, np.nan, *r))
        print(sub, flush=True)
    dfl = pd.DataFrame(rows, columns=["data", "who", "snr", "loss", "recon", "reg"])
    dfl.to_csv(os.path.join(RES, "d2_loss.csv"), index=False)
    print(dfl.groupby(["data", "who"])[["loss", "recon", "reg"]].median().round(4).to_string())
print("完成", flush=True)
