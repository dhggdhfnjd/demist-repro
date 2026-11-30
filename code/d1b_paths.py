"""D1b（診斷，接 D1）：基線在 r1 成功、在 DEMIST 的評估路徑失敗，差在哪一步？DEMIST 看到乾淨的平均脈衝找得到嗎？

eLORETA 四條路徑（真資料 C 與「真背景＋假脈衝」B 都跑；B 只有 D1 存的 20 個 trial）：
  P1 DEMIST 的路徑：每個 trial 先 z-score，trial 功率平均；256 通道全用（含壞通道）；不白化。（= D1）
  P2 先平均 trial（evoked）；256 通道全用；不白化。
  P3 先平均 trial；丟壞通道（其餘重新平均參考）；不白化。W 沿用 256 通道那組（近似）。
  P4 = r1 的做法（先平均、丟壞通道、用刺激前雜訊共變異白化、MNE 的 eLORETA）：數字直接看 r1_baselines.csv。
DEMIST（zero-shot、fold A 第 10 輪）：B、B0 的 evoked（平均成一個窗再送進模型；真資料的 evoked 在 C7 已經有）。
輸出 results/d1b_paths.csv。用法：d1b_paths.py <pretrain.pt> <finetune.pt>
"""
import os
import pickle
import sys

import numpy as np
import pandas as pd
import torch

from common import DATA, RES, eloreta_inverse, load_head, metrics
from model_io import Geometry, build_model, infer_power

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lmi_lib as LM  # noqa: E402

dev = "mps"
src = load_head()["cortex"][0]
cache = pickle.load(open(os.path.join(DATA, "d1_cache.pkl"), "rb"))
rows = []


def pw(K, X):
    """X (N,C,T)：sum_t |K x_t|² 對 trial 平均。"""
    C = np.einsum("nct,ndt->cd", X, X) / len(X)
    return ((K @ C) * K).sum(1).reshape(-1, 3).sum(1)


def zs(X):
    return (X - X.mean((1, 2), keepdims=True)) / X.std((1, 2), keepdims=True)


for sub in LM.SUBS:
    Z = np.load(os.path.join(DATA, "lmi", f"{sub}.npz"))
    lf = Z["lf"].astype(float)
    W = Z["W"].astype(float).transpose(2, 0, 1)
    K_all = eloreta_inverse(lf, W)
    for k, run in enumerate(Z["runs"]):
        d = cache[(sub, run)]
        real = np.load(os.path.join(DATA, "lmi", f"{sub}_{run}.npy")).astype(float)
        ch = LM.channel_table(sub, run)
        good = np.array([s_ != "bad" for s_ in ch["status"]])
        lg = lf[good] - lf[good].mean(0, keepdims=True)            # 丟壞通道後重新平均參考
        K_g = eloreta_inverse(lg, W)                               # W 沿用 256 通道那組（近似；重算每場要數十秒）
        for cond, X in (("C", real), ("B", d["B"].astype(float))):
            ev_g = X[:, good].mean(0)
            ev_g = ev_g - ev_g.mean(0, keepdims=True)
            P = {"P1": pw(K_all, zs(X)),
                 "P2": pw(K_all, X.mean(0, keepdims=True)),
                 "P3": pw(K_g, ev_g[None])}
            for path, p in P.items():
                rows.append((cond, "eLORETA", path, sub, run, *metrics(p, src, Z["truth"][k])))
    print(sub, flush=True)

for tag, path in (("DEMIST_zeroshot", sys.argv[1]), ("DEMIST_ftA_ep10", sys.argv[2])):
    m = build_model().to(dev)
    m.load_state_dict(torch.load(path, map_location=dev)["model"])
    for sub in LM.SUBS:
        Z = np.load(os.path.join(DATA, "lmi", f"{sub}.npz"))
        G = Geometry(Z["lf"], Z["W"], Z["sensor"], src, 2).to(dev)
        for k, run in enumerate(Z["runs"]):
            d = cache[(sub, run)]
            for cond in ("B", "B0"):
                P = infer_power(m, d[cond].mean(0, keepdims=True), G, dev)[0]
                rows.append((cond, tag, "evoked", sub, run, *metrics(P, src, Z["truth"][k])))
    print(tag, flush=True)

df = pd.DataFrame(rows, columns=["cond", "model", "path", "sub", "run", "dle", "sd", "sd_p", "auc"])
df.to_csv(os.path.join(RES, "d1b_paths.csv"), index=False)
print(df.groupby(["cond", "model", "path"])[["dle", "sd", "auc"]].median().round(3).to_string())
print("完成", flush=True)
