"""F1：論文 Fig 4 與 Fig 7 的源圖要用的源功率（GPU 部分）。畫圖在 manual_figs.py（fig_maps_s1、fig_maps_lmi）。

Fig 4（S1）：bankssts L（淺）與 entorhinal R（深），SNR 16 與 1。
  每個 ROI 選一個源點：DEMIST 在 SNR 1 與 16 的 DLE 平均，最接近這個 ROI 的中位數（代表性的一點，不挑最好的）。
  方法：MNE、eLORETA（同 s1_baselines.py）、DEMIST（最後存檔）。
Fig 7（Localize-MI）：sub-01 與 sub-05。
  每人選一個 session：DEMIST（fold A 第 10 個 epoch）的 DLE 最接近這個人的中位數。
  方法：dSPM、eLORETA（Colin27、200 點窗＝同 r1_baselines.py 的 colin 版）、DEMIST zero-shot、DEMIST 微調 10 輪。
輸出 results/f1_maps.npz（源功率與選點資訊）。
用法：f1_maps.py <pretrain.pt> <finetune_foldA_ep010.pt>
"""
import os
import sys

import mne
import numpy as np
import pandas as pd
import torch

from common import ASSETS, DATA, RES, eloreta_inverse, load_head, metrics, mne_inverse, source_power
from model_io import Geometry, build_model, colin62, infer_power

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lmi_lib as LM  # noqa: E402

pre, ft = sys.argv[1], sys.argv[2]
dev = "mps"
head = load_head()
pos = np.load(f"{ASSETS}/source_pos.npy").astype(float)
L = np.load(f"{ASSETS}/lf62.npy").astype(float)
W = np.load(f"{ASSETS}/eloreta_W62.npy").astype(float).transpose(2, 0, 1)
out = {}


def load(path):
    m = build_model().to(dev)
    m.load_state_dict(torch.load(path, map_location=dev)["model"])
    return m


# ---------- Fig 4：S1 ----------
name = os.path.basename(pre).replace(".pt", "")
d = pd.read_csv(f"{RES}/s1_demist_{name}.csv")
X = np.load(f"{DATA}/sim_test_S1.npy", mmap_mode="r")
meta = np.load(f"{DATA}/sim_test_S1_meta.npy")
m = load(pre)
g = colin62().to(dev)
for roi_name in ("bankssts L", "entorhinal R"):
    r = head["roi_names"].index(roi_name) + 1 if roi_name in head["roi_names"] else None
    assert r is not None and (meta[:, 0] == r).any(), f"找不到 ROI {roi_name}"
    s = d[(d.roi == r) & d.snr.isin([1.0, 16.0])].groupby("rep").dle.mean()
    rep = int((s - s.median()).abs().idxmin())
    for snr in (16.0, 1.0):
        i = int(np.where((meta[:, 0] == r) & (meta[:, 1] == rep) & (meta[:, 3] == snr))[0][0])
        v, x = int(meta[i, 2]), np.asarray(X[i], float)
        nv = x.var() / (1 + snr)                                   # 同 s1_baselines.py
        P = {"MNE": source_power(mne_inverse(L, noise_var=nv) @ x, len(pos)),
             "eLORETA": source_power(eloreta_inverse(L, W) @ x, len(pos)),
             "DEMIST": infer_power(m, X[i:i + 1], g, dev)[0]}
        ref = d[(d.roi == r) & (d.rep == rep) & (d.snr == snr)].iloc[0]
        assert abs(metrics(P["DEMIST"], pos, pos[v])[0] - ref.dle) < 0.5, "DEMIST 重算跟 s1_demist 對不上"
        for k, p in P.items():
            out[f"s1|{roi_name}|{snr:g}|{k}"] = p
        out[f"s1|{roi_name}|{snr:g}|vertex"] = np.array(v)
        print(roi_name, snr, "源點", v, {k: round(metrics(p, pos, pos[v])[0], 1) for k, p in P.items()}, flush=True)

# ---------- Fig 7：Localize-MI ----------
r2 = pd.read_csv(f"{RES}/r2_demist_lmi.csv")
ftA = r2[(r2.model == "DEMIST_ft_ep10") & r2.fold.str.startswith("A")]
mft = load(ft)
src = head["cortex"][0]
for sub in ("sub-01", "sub-05"):
    z = np.load(os.path.join(DATA, "lmi", f"{sub}.npz"))
    t = ftA[ftA["sub"] == sub]
    run = t.iloc[int((t.dle - t.dle.median()).abs().values.argmin())].run
    k = list(z["runs"]).index(run)
    x = np.load(os.path.join(DATA, "lmi", f"{sub}_{run}.npy"))
    G = Geometry(z["lf"], z["W"], z["sensor"], src, 2).to(dev)
    P = {"DEMIST_zeroshot": infer_power(m, x, G, dev, bs=16).mean(0),
         "DEMIST_ft10": infer_power(mft, x, G, dev, bs=16).mean(0)}
    # 基線：同 r1_baselines.py 的 colin、w200
    fwd = mne.read_forward_solution(os.path.join(DATA, "lmi", f"{sub}-fwd.fif"), verbose=False)
    ch = LM.channel_table(sub, run)
    info = mne.create_info(list(z["names"]), 1000.0, "eeg")
    info.set_montage(mne.channels.make_dig_montage(dict(zip(z["names"], z["sensor"])), coord_frame="head"))
    info["bads"] = [c for c, s_ in zip(ch["name"], ch["status"]) if s_ == "bad"]
    evo = mne.EvokedArray(x.mean(0), info, tmin=-0.19, nave=len(x), verbose=False)
    evo.set_eeg_reference("average", projection=True, verbose=False)
    epo8 = LM.load_epochs(sub, run)
    epo8.set_eeg_reference("average", projection=True, verbose=False)
    epo8.apply_proj(verbose=False)
    cov = LM.covariance(sub, run, epo8)
    inv = mne.minimum_norm.make_inverse_operator(evo.info, fwd, cov, loose=1.0, depth=0.8, verbose=False)
    for method, lam in (("dSPM", 1 / 9), ("eLORETA", 0.05)):
        stc = mne.minimum_norm.apply_inverse(evo, inv, lambda2=lam, method=method, verbose=False)
        P[method] = (stc.data ** 2).sum(1)
    for key, p in P.items():
        out[f"lmi|{sub}|{key}"] = p
    out[f"lmi|{sub}|truth"] = z["truth"][k]
    out[f"lmi|{sub}|run"] = np.array(str(run))
    out[f"lmi|{sub}|label"] = np.array(str(z["labels"][k]))
    print(sub, run, z["labels"][k], {kk: round(metrics(p, src, z["truth"][k])[0], 1) for kk, p in P.items()}, flush=True)

np.savez(os.path.join(RES, "f1_maps.npz"), **out)
print("完成", flush=True)
