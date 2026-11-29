"""S2：雙源模擬（論文 §3.2、Fig 5）的 MNE、eLORETA、DEMIST。11-28 使用者要求加做。

測試集：a3_dual.py（5 種組合 × 100 對 × 7 個 SNR = 3,500 筆）。
指標：common.metrics_multi（距離取到最近的真源；SD 權重 P²；AUC 正例 = 離任一真源 20 mm 內）。
基線算法同 s1_baselines.py：eLORETA α 0.05 相對 trace；MNE λ² 1/9、depth 0.8（白雜訊；SNR 只改變整體大小，不影響指標）。
用法：
  s2_dual.py baselines            → results/s2_baselines.csv（只用 CPU，跟預訓練同時跑沒問題）
  s2_dual.py demist <ckpt.pt>     → results/s2_demist_<ckpt 名稱>.csv（用 MPS）
  可加 --n N：每種組合只跑前 N 對（試跑用）
"""
import argparse
import os

import numpy as np
import pandas as pd

from common import ASSETS, DATA, RES, eloreta_inverse, metrics_multi, mne_inverse, source_power

ap = argparse.ArgumentParser()
ap.add_argument("what", choices=["baselines", "demist"])
ap.add_argument("ckpt", nargs="?")
ap.add_argument("--n", type=int, default=None)
ap.add_argument("--dev", default="mps")
a = ap.parse_args()

pos = np.load(f"{ASSETS}/source_pos.npy").astype(float)
X = np.load(f"{DATA}/sim_test_D2.npy", mmap_mode="r")
meta = np.load(f"{DATA}/sim_test_D2_meta.npy")
keep = np.arange(len(meta)) if a.n is None else np.where(meta[:, 1] < a.n)[0]
cols = ["method", "topo", "pair", "v1", "v2", "snr", "dist_mm", "dle", "sd", "sd_p", "auc"]
sfx = "" if a.n is None else f"_n{a.n}"


def row(method, i, P):
    k, n, v1, v2, snr, dist = meta[i]
    return (method, int(k), int(n), int(v1), int(v2), snr, dist, *metrics_multi(P, pos, [pos[int(v1)], pos[int(v2)]]))


if a.what == "baselines":
    L = np.load(f"{ASSETS}/lf62.npy").astype(float)
    W = np.load(f"{ASSETS}/eloreta_W62.npy").astype(float).transpose(2, 0, 1)
    V = L.shape[1]
    ops = {"eLORETA": eloreta_inverse(L, W), "MNE": mne_inverse(L)}
    rows = [row(m, i, source_power(K @ np.asarray(X[i], float), V)) for i in keep for m, K in ops.items()]
    out = f"{RES}/s2_baselines{sfx}.csv"
else:
    import torch
    from model_io import build_model, colin62, infer_power
    m = build_model().to(a.dev)
    m.load_state_dict(torch.load(a.ckpt, map_location=a.dev)["model"])
    g = colin62().to(a.dev)
    P = infer_power(m, X[keep], g, a.dev)
    rows = [row("DEMIST", i, P[j]) for j, i in enumerate(keep)]
    out = f"{RES}/s2_demist_{os.path.basename(a.ckpt).replace('.pt', '')}{sfx}.csv"
df = pd.DataFrame(rows, columns=cols)
df.to_csv(out, index=False)
print(out)
print(df.groupby(["method", "topo"])[["sd", "auc"]].median().round(3).unstack(0))
