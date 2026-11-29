"""S1：DEMIST checkpoint 在單源模擬測試集（線性 SNR 主要、dB 次要）的 DLE、SD、AUC。

用法：s1_eval.py <ckpt.pt> [--tags "" _dB] [--sub N]（--sub 只跑每 ROI 前 N 個點，給訓練中途快速看）
"""
import argparse
import os

import numpy as np
import pandas as pd
import torch

from common import ASSETS, DATA, RES, metrics
from model_io import build_model, colin62, infer_power

ap = argparse.ArgumentParser()
ap.add_argument("ckpt")
ap.add_argument("--tags", nargs="*", default=["", "_dB"])
ap.add_argument("--sub", type=int, default=10)
a = ap.parse_args()
dev = "mps"
m = build_model().to(dev)
m.load_state_dict(torch.load(a.ckpt, map_location=dev)["model"])
g = colin62().to(dev)
pos = np.load(f"{ASSETS}/source_pos.npy").astype(float)
name = os.path.basename(a.ckpt).replace(".pt", "")
for tag in a.tags:
    X = np.load(f"{DATA}/sim_test_S1{tag}.npy", mmap_mode="r")
    meta = np.load(f"{DATA}/sim_test_S1{tag}_meta.npy")
    keep = np.where(meta[:, 1] < a.sub)[0]
    P = infer_power(m, X[keep], g, dev)
    rows = [("DEMIST", int(meta[i, 0]), int(meta[i, 1]), int(meta[i, 2]), meta[i, 3], *metrics(P[k], pos, pos[int(meta[i, 2])]))
            for k, i in enumerate(keep)]
    df = pd.DataFrame(rows, columns=["method", "roi", "rep", "vertex", "snr", "dle", "sd", "sd_p", "auc"])
    sfx = "" if a.sub == 10 else f"_sub{a.sub}"
    df.to_csv(f"{RES}/s1_demist_{name}{tag}{sfx}.csv", index=False)
    print(tag or "linear", name, df.groupby("snr")[["dle", "sd", "auc"]].median().round(2).to_string(), sep="\n", flush=True)
