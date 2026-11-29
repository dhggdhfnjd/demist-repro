"""S1 基線：MNE、eLORETA 在單源模擬測試集。也給 DEMIST 用同一套指標（s1_eval.py）。"""
import numpy as np
import pandas as pd

from common import ASSETS, DATA, RES, eloreta_inverse, metrics, mne_inverse, source_power
from a1_simulate import SNRS

L = np.load(f"{ASSETS}/lf62.npy").astype(float)
W = np.load(f"{ASSETS}/eloreta_W62.npy").astype(float).transpose(2, 0, 1)
pos = np.load(f"{ASSETS}/source_pos.npy").astype(float)
import sys
TAG = sys.argv[1] if len(sys.argv) > 1 else ""  # "" = 線性（主要）、"_dB" = 次要
X = np.load(f"{DATA}/sim_test_S1{TAG}.npy").astype(float)
meta = np.load(f"{DATA}/sim_test_S1{TAG}_meta.npy")
V = L.shape[1]
ops = {"eLORETA": eloreta_inverse(L, W)}
rows = []
for i, (roi, j, v, snr) in enumerate(meta):
    v = int(v)
    x = X[i]
    # 雜訊變異由 SNR 反推（已知雜訊，同「標準」MNE 用真實雜訊共變異）
    ratio = snr if TAG == "" else 10 ** (snr / 10)
    nv = x.var() / (1 + ratio)
    for name, K in list(ops.items()) + [("MNE", None)]:
        if name == "MNE":
            K = mne_inverse(L, noise_var=nv)
        P = source_power(K @ x, V)
        rows.append((name, int(roi), int(j), v, snr, *metrics(P, pos, pos[v])))
df = pd.DataFrame(rows, columns=["method", "roi", "rep", "vertex", "snr", "dle", "sd", "sd_p", "auc"])
df.to_csv(f"{RES}/s1_baselines{TAG}.csv", index=False)
print(df.groupby(["method", "snr"])[["dle", "sd", "auc"]].median().round(2).unstack(0))
