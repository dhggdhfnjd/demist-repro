"""D1（診斷，論文沒有這一步）：DEMIST 在 Localize-MI 失敗，是我們的流程錯，還是模型本身？

做法：自己造答案已知的輸入，走 r2 同一條路（WindowSet 的 z-score → infer_power → G[s] → metrics）。
源點 = 每個 session 刺激點最近的 Colin27 源點（法向）。同一份輸入也跑 eLORETA（同一組 lf、W、全部 256 通道）。
  A62  ：S1 式（10 Hz 正弦、100 Hz、白雜訊、SNR 1 與 4），62 通道 = S1 的條件（對照）。
  A256 ：同上，但投影到這個人的 256 通道 Localize-MI 幾何 → 測「換 montage」。
  B    ：真背景＋假脈衝。背景 = 真資料刺激前 −250 到 −51 ms（沒有脈衝）；
         最後 20 點加刺激點的源，時間波形與能量取這個 session 真脈衝（平均波形最後 20 點的第一個 SVD 成分）
         → 測「真背景裡的短脈衝」。
  B0   ：只有背景（沒有脈衝）→ DEMIST 的地圖是不是被背景主導。
  C    ：真資料（= r2 的 zero-shot 輸入）。
判讀：eLORETA 在 A256、B 找得到，而 DEMIST 找不到 → 不是幾何、通道順序或真值的錯。
模型：預訓練 zero-shot、fold A 第 10 epoch。輸出 results/d1_lmi_sanity.csv。
用法：d1_lmi_sanity.py <pretrain.pt> <finetune.pt> [--ntr 20]
"""
import argparse
import os
import pickle
import sys

import numpy as np
import pandas as pd
import torch

from a1_simulate import make
from common import ASSETS, DATA, RES, eloreta_inverse, load_head, metrics
from model_io import Geometry, build_model, colin62, infer_power

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lmi_lib as LM  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("pre")
ap.add_argument("ft")
ap.add_argument("--ntr", type=int, default=20)
ap.add_argument("--nsim", type=int, default=8)
a = ap.parse_args()
dev = "mps"
SUBS = LM.SUBS
src = load_head()["cortex"][0]
nn = np.load(f"{ASSETS}/normals.npy").astype(float)
L62 = np.load(f"{ASSETS}/lf62.npy").astype(float)
Ln62 = np.einsum("cvk,vk->cv", L62, nn)
W62 = np.load(f"{ASSETS}/eloreta_W62.npy").astype(float).transpose(2, 0, 1)
g62 = colin62().to(dev)
rng = np.random.default_rng(2026113001)


def zs(X):
    X = np.asarray(X, float)
    return (X - X.mean((1, 2), keepdims=True)) / X.std((1, 2), keepdims=True)


def elo_power(K, X):
    """每窗 sum_t sum_k |j|²，(N, V)。輸入先 z-score（同 DEMIST）。sum_t |K x_t|² = 每列 k·(x xᵀ)·k。"""
    return np.array([((K @ (x @ x.T)) * K).sum(1).reshape(-1, 3).sum(1) for x in zs(X)])


def elo_power_mean(K, X):
    """session 平均：先平均 x xᵀ 再算（跟逐窗算再平均相同，因為是線性的）。"""
    Xz = zs(X)
    C = np.einsum("nct,ndt->cd", Xz, Xz) / len(Xz)
    return ((K @ C) * K).sum(1).reshape(-1, 3).sum(1)


def models():
    for tag, path in (("DEMIST_zeroshot", a.pre), ("DEMIST_ftA_ep10", a.ft)):
        m = build_model().to(dev)
        m.load_state_dict(torch.load(path, map_location=dev)["model"])
        yield tag, m


rows = []
K62 = eloreta_inverse(L62, W62)
data = {}
CACHE = os.path.join(DATA, "d1_cache.pkl")          # 準備好的輸入（讀 8 kHz epoch 約 8 分鐘）；重跑時直接用
cached = pickle.load(open(CACHE, "rb")) if os.path.exists(CACHE) else {}
for s in SUBS:
    Z = np.load(os.path.join(DATA, "lmi", f"{s}.npz"))
    lf = Z["lf"].astype(float)
    Ln = np.einsum("cvk,vk->cv", lf, nn)
    K = eloreta_inverse(lf, Z["W"].astype(float).transpose(2, 0, 1))
    G = Geometry(Z["lf"], Z["W"], Z["sensor"], src, 2).to(dev)
    for k, r in enumerate(Z["runs"]):
        p = Z["truth"][k]
        v = int(np.argmin(np.linalg.norm(src - p, axis=1)))
        real = np.load(os.path.join(DATA, "lmi", f"{s}_{r}.npy"))
        if (s, r) in cached:
            data[(s, r)] = dict(G=G, K=K, C=real, **cached[(s, r)])
            continue
        epo = LM.load_epochs(s, r)
        epo.set_eeg_reference("average", projection=True, verbose=False)
        epo.apply_proj(verbose=False)
        epo.resample(1000.0, verbose=False)
        full = epo.get_data().astype(np.float32)
        assert np.allclose(full[..., -200:], real, atol=1e-9), "重算的真資料窗跟 r0 存的不一樣"
        bg = full[..., :200]
        seg = real.mean(0)[:, -20:]
        U, S, Vt = np.linalg.svd(seg, full_matrices=False)
        w = np.zeros(200)
        w[-20:] = Vt[0]
        gpat = Ln[:, v] / np.linalg.norm(Ln[:, v])
        pulse = S[0] * gpat[:, None] * w[None]
        pick = rng.permutation(len(bg))[: a.ntr]
        A62 = {snr: np.stack([make(Ln62, [v], snr, rng) for _ in range(a.nsim)]) for snr in (1.0, 4.0)}
        A256 = {snr: np.stack([make(Ln, [v], snr, rng) for _ in range(a.nsim)]) for snr in (1.0, 4.0)}
        data[(s, r)] = dict(G=G, K=K, v=v, p=p, A62=A62, A256=A256, B=(bg[pick] + pulse[None]).astype(np.float32),
                            B0=bg[pick].astype(np.float32), C=real)
        cached[(s, r)] = {k: data[(s, r)][k] for k in ("v", "p", "A62", "A256", "B", "B0")}
    print(s, "資料好了", flush=True)
pickle.dump(cached, open(CACHE, "wb"))

for (s, r), d in data.items():
    for cond in ("A62", "A256"):
        for snr, X in d[cond].items():
            P = elo_power(K62 if cond == "A62" else d["K"], X)
            for P1 in P:
                rows.append((cond, "eLORETA", s, r, snr, *metrics(P1, src, src[d["v"]])))
    for cond in ("B", "B0", "C"):
        P = elo_power_mean(d["K"], d[cond])
        rows.append((cond, "eLORETA", s, r, np.nan, *metrics(P, src, d["p"])))
print("eLORETA 完成", flush=True)

maps = {}
for tag, m in models():
    for (s, r), d in data.items():
        for cond in ("A62", "A256"):
            for snr, X in d[cond].items():
                P = infer_power(m, X, g62 if cond == "A62" else d["G"], dev, bs=16)
                for P1 in P:
                    rows.append((cond, tag, s, r, snr, *metrics(P1, src, src[d["v"]])))
        for cond in ("B", "B0", "C"):
            P = infer_power(m, d[cond], d["G"], dev, bs=16).mean(0)
            maps[(tag, s, r, cond)] = P
            rows.append((cond, tag, s, r, np.nan, *metrics(P, src, d["p"])))
        print(tag, s, r, flush=True)
    del m
    torch.mps.empty_cache()

df = pd.DataFrame(rows, columns=["cond", "model", "sub", "run", "snr", "dle", "sd", "sd_p", "auc"])
cor = []
for (tag, s, r, cond), P in maps.items():
    if cond == "C":
        for c2 in ("B", "B0"):
            cor.append((tag, s, r, c2, np.corrcoef(np.log(P), np.log(maps[(tag, s, r, c2)]))[0, 1]))
cor = pd.DataFrame(cor, columns=["model", "sub", "run", "vs", "r_logpower"])
df.to_csv(os.path.join(RES, "d1_lmi_sanity.csv"), index=False)
np.savez(os.path.join(RES, "d1_lmi_maps.npz"), **{"|".join(k): v for k, v in maps.items()})   # 每 session 的源功率（看峰值落在哪）
cor.to_csv(os.path.join(RES, "d1_lmi_sanity_mapcorr.csv"), index=False)
print(df.groupby(["cond", "snr", "model"], dropna=False)[["dle", "sd", "auc"]].median().round(3).to_string())
print(cor.groupby(["model", "vs"])["r_logpower"].median().round(3).to_string())
print("完成", flush=True)
