"""共用：路徑、Colin27 頭模型、BEM leadfield、eLORETA 權重、平均參考。

座標都在頭模型原生框（公尺；x 朝前、y 朝左、z 朝上）。
"""
import os
import sys

os.environ.setdefault("OMP_NUM_THREADS", "4")
import mne
import numpy as np
import scipy.io as sio

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
DATA = os.path.join(EXP, "data")
ASSETS = os.path.join(DATA, "assets")
RES = os.path.join(EXP, "results")
# 作者 repo（github.com/CCHENYUCHI/DEMIST-EEG-Source-Localization，commit aa2092f）的本機複本。
# repo 沒有授權檔 → 只在本機用、不進 git（claude_experiments/ 整個被忽略）。
REPO = os.path.join(EXP, "data", "ext_code", "demist_repo")
HEAD_MODEL = os.path.join(ASSETS, "head_modelColin27_5003_Standard-10-5-Cap339.mat")
SIGMA = (0.3, 0.006, 0.3)  # brain, skull, scalp（S/m）
ELORETA_ALPHA = 0.05      # 論文：相對於 leadfield trace
os.makedirs(RES, exist_ok=True)
mne.set_log_level("ERROR")

# 62 通道（repo constants.py 的 TSINGHUA_CHANNELS）
TSINGHUA62 = [
    "Fp1", "Fpz", "Fp2", "AF3", "AF4", "F7", "F5", "F3", "F1", "Fz", "F2", "F4", "F6", "F8",
    "FT7", "FC5", "FC3", "FC1", "FCz", "FC2", "FC4", "FC6", "FT8", "T7", "C5", "C3", "C1",
    "Cz", "C2", "C4", "C6", "T8", "M1", "TP7", "CP5", "CP3", "CP1", "CPz", "CP2", "CP4",
    "CP6", "TP8", "M2", "P7", "P5", "P3", "P1", "Pz", "P2", "P4", "P6", "P8", "PO7", "PO5",
    "PO3", "POz", "PO4", "PO6", "PO8", "O1", "Oz", "O2",
]


def repo_on_path():
    if REPO not in sys.path:
        sys.path.insert(0, REPO)


def load_head():
    h = sio.loadmat(HEAD_MODEL)
    out = {
        "labels": [l.item() for l in h["labels"][0]],
        "chan": h["channelSpace"].astype(float),
        "K": h["K"].astype(float),
        "roi": h["atlas"]["colorTable"][0, 0][:, 0].astype(int),
        "roi_names": [x[0].item() if hasattr(x[0], "item") else str(x[0]) for x in h["atlas"]["label"][0, 0][:, 0]],
    }
    for s in ("cortex", "inskull", "outskull", "scalp"):
        out[s] = (h[s][0, 0]["vertices"].astype(float), h[s][0, 0]["faces"].astype(int) - 1)
    return out


def vertex_normals(rr, tris):
    """面法向面積加權平均，方向朝外（離中心）。"""
    v = np.cross(rr[tris[:, 1]] - rr[tris[:, 0]], rr[tris[:, 2]] - rr[tris[:, 0]])
    nn = np.zeros_like(rr)
    for k in range(3):
        np.add.at(nn, tris[:, k], v)
    nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-20
    c = rr.mean(0)
    flip = np.sum(nn * (rr - c), 1) < 0
    if flip.mean() > 0.5:  # 大部分朝內就整體翻
        nn = -nn
    return nn


def bem_solution(head):
    from mne.bem import _surfaces_to_bem
    from mne.io.constants import FIFF
    surfs = [dict(rr=head[s][0], tris=head[s][1]) for s in ("scalp", "outskull", "inskull")]
    ids = [FIFF.FIFFV_BEM_SURF_ID_HEAD, FIFF.FIFFV_BEM_SURF_ID_SKULL, FIFF.FIFFV_BEM_SURF_ID_BRAIN]
    sig = [SIGMA[2], SIGMA[1], SIGMA[0]]
    bem = _surfaces_to_bem(surfs, ids, sig, rescale=False)
    return mne.make_bem_solution(bem)


def forward(head, bem, ch_names, ch_pos, return_fwd=False):
    """自由方向 leadfield，平均參考。回傳 (C, V, 3)。trans = 恆等（head 框 = mri 框）。"""
    rr = head["cortex"][0]
    nn = vertex_normals(*head["cortex"])
    src = mne.setup_volume_source_space(pos=dict(rr=rr, nn=nn), bem=None, sphere=(0, 0, 0, 0.2), mindist=0.0)
    info = mne.create_info(list(ch_names), 1000.0, "eeg")
    mont = mne.channels.make_dig_montage(dict(zip(ch_names, ch_pos)), coord_frame="head")
    info.set_montage(mont)
    fwd = mne.make_forward_solution(info, mne.transforms.Transform("head", "mri"), src, bem, eeg=True, meg=False, mindist=0.0, n_jobs=4)
    G = fwd["sol"]["data"]
    assert G.shape[1] == 3 * len(rr), f"有源點被丟掉：{G.shape[1] // 3} / {len(rr)}"
    G = G - G.mean(0, keepdims=True)
    if return_fwd:
        return G.reshape(len(ch_names), len(rr), 3), nn, fwd
    return G.reshape(len(ch_names), len(rr), 3), nn


def eloreta_weights(L, alpha=ELORETA_ALPHA, n_iter=100, tol=1e-6):
    """Pascual-Marqui eLORETA（向量版，同 FieldTrip mkfilt_eloreta）。

    L: (C, V, 3) 平均參考 leadfield。回傳 W (V, 3, 3)，正則項 = sum_v j_v^T W_v j_v。
    alpha 相對 trace(L W^-1 L^T)/C。
    """
    C, V, _ = L.shape
    H = np.eye(C) - 1.0 / C
    Lv = np.einsum("cd,dvk->cvk", H, L)
    W = np.tile(np.eye(3), (V, 1, 1))
    for it in range(n_iter):
        Winv = np.linalg.inv(W)
        K = np.einsum("cvi,vij,dvj->cd", Lv, Winv, Lv)
        reg = alpha * np.trace(K) / C
        M = np.linalg.pinv(K + reg * np.eye(C))
        A = np.einsum("cvi,cd,dvj->vij", Lv, M, Lv)  # L_v^T M L_v
        ev, U = np.linalg.eigh(A)
        Wn = np.einsum("vij,vj,vkj->vik", U, np.sqrt(np.clip(ev, 1e-30, None)), U)
        ch = np.abs(Wn - W).max() / np.abs(W).max()
        W = Wn
        if ch < tol:
            break
    return W, it + 1, ch


def eloreta_inverse(L, W, alpha=ELORETA_ALPHA):
    """J = W^-1 L^T (L W^-1 L^T + a I)^-1。回傳 (V*3, C) 的算子（平均參考資料）。"""
    C, V, _ = L.shape
    Winv = np.linalg.inv(W)
    K = np.einsum("cvi,vij,dvj->cd", L, Winv, L)
    reg = alpha * np.trace(K) / C
    M = np.linalg.pinv(K + reg * np.eye(C))
    return np.einsum("vij,cvj,cd->vid", Winv, L, M).reshape(V * 3, C)


def avg_ref(x, axis=-2):
    return x - x.mean(axis=axis, keepdims=True)


def mne_inverse(L, noise_var=1.0, lambda2=1.0 / 9.0, depth=0.8, limit=10.0):
    """MNE-Python 風格最小範數（自由方向、depth 0.8、λ² = 1/9、白雜訊 σ²）。回傳 (V*3, C)。"""
    C, V, _ = L.shape
    G = L.reshape(C, V * 3) / np.sqrt(noise_var)
    d = np.linalg.eigvalsh(np.einsum("cvi,cvj->vij", L, L) / noise_var)[:, -1]
    d = np.maximum(d, d.max() / limit ** 2) if limit else d  # MNE 的 limit_depth_chs 簡化
    w = np.repeat(d ** (-depth), 3)
    Gw = G * np.sqrt(w)[None]
    s = np.trace(Gw @ Gw.T) / (C - 1)  # 平均參考 → 秩 C-1
    Gw /= np.sqrt(s)
    M = np.linalg.pinv(Gw @ Gw.T + lambda2 * np.eye(C))
    return (np.sqrt(w)[:, None] * Gw.T @ M) / np.sqrt(s) / np.sqrt(noise_var)


def source_power(J, V):
    """J: (..., V*3, T) 或 (..., 3, V, T) → 每源點 sum_t sum_k |j|²。"""
    J = np.asarray(J)
    if J.shape[-2] == V * 3:
        J = J.reshape(*J.shape[:-2], V, 3, J.shape[-1])
        return (J ** 2).sum((-1, -2))
    return (J ** 2).sum(-1).sum(-3)  # (3,V,T)


def metrics_multi(P, src_pos, trues, radius=0.02):
    """多個真源（雙源模擬，論文 Fig 5）。距離 = 每個源點到「最近的」真源。

    論文沒寫雙源時 SD、AUC 怎麼算；我們把單源的定義推廣（11-28）：
    SD：權重 P²（同單源，作者評估程式）；SD_P：權重 P；AUC：離任一真源 20 mm 內的源點當正例；
    DLE（只參考）：P 最大的源點到最近真源的距離。回傳 (DLE, SD, SD_P, AUC)，單位 mm。
    """
    from sklearn.metrics import roc_auc_score
    P = np.asarray(P, float)
    d = np.min([np.linalg.norm(src_pos - np.asarray(t)[None], axis=1) for t in trues], axis=0)
    dle = d[np.argmax(P)] * 1000
    Pn = P / P.max()
    w2 = Pn ** 2
    sd = np.sqrt((d ** 2 * w2).sum() / w2.sum()) * 1000
    sd_p = np.sqrt((d ** 2 * Pn).sum() / Pn.sum()) * 1000
    y = d <= radius
    auc = roc_auc_score(y, P) if 0 < y.sum() < len(y) else np.nan
    return dle, sd, sd_p, auc


def metrics(P, src_pos, true_xyz, radius=0.02):
    """回傳 (DLE, SD, SD_P, AUC)，單位 mm。P = 每源點 sum_t |j|²。

    DLE：P 最大的源點到真值的距離。
    SD：權重 = P²。作者的評估程式這樣算（repo MODEL_CARD：SD weighted by (sum_t |j|^2)^2），論文的數字由它產生 → 主要。
    SD_P：權重 = P，論文 Table 1 公式的字面讀法 → 次要。
    AUC：真值 20 mm 內的源點當正例。
    """
    from sklearn.metrics import roc_auc_score
    P = np.asarray(P, float)
    d = np.linalg.norm(src_pos - true_xyz[None], axis=1)
    dle = d[np.argmax(P)] * 1000
    Pn = P / P.max()          # 先除最大值，平方時不會下溢
    w2 = Pn ** 2
    sd = np.sqrt((d ** 2 * w2).sum() / w2.sum()) * 1000
    sd_p = np.sqrt((d ** 2 * Pn).sum() / Pn.sum()) * 1000
    y = d <= radius
    auc = roc_auc_score(y, P) if 0 < y.sum() < len(y) else np.nan
    return dle, sd, sd_p, auc
