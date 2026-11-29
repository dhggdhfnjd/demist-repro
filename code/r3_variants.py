"""R3：Localize-MI 評估單位的對照（STEPS.md C7；11-28 加）。不重新微調，用 r2 存好的模型。

論文沒寫一個 session 的源功率怎麼算。三種讀法：
  trialpow：每個 trial 算 sum_t|j|²，再平均（r2 的主要做法；這裡重算一次，順便核對 r2）。
  meanJ：每個 trial 的源活動 J 先平均，再算 sum_t|J̄|²。
  evoked：先把 trial 平均成一個窗（基線就是這樣做），z-score 後送進 DEMIST。
模型：zero-shot（預訓練最後存檔，7 人）；fold A 第 10、50 個 epoch（7 人）；fold B 第 10、50 個 epoch（sub-01–04）。
用法：r3_variants.py <pretrain_ckpt.pt> [--lmi data/lmi] [--dev mps]  → results/r3_variants.csv
"""
import argparse
import os

import numpy as np
import pandas as pd
import torch

from common import DATA, EXP, RES, load_head, metrics
from model_io import Geometry, WindowSet, build_model, collate, to

ap = argparse.ArgumentParser()
ap.add_argument("ckpt")
ap.add_argument("--lmi", default=os.path.join(DATA, "lmi"))
ap.add_argument("--dev", default="mps")
ap.add_argument("--out", default="r3_variants.csv")
a = ap.parse_args()
SUBS = [f"sub-{i:02d}" for i in range(1, 8)]
src = load_head()["cortex"][0]
Z = {s: np.load(os.path.join(a.lmi, f"{s}.npz")) for s in SUBS}
G = {s: Geometry(Z[s]["lf"], Z[s]["W"], Z[s]["sensor"], src, 2).to(a.dev) for s in SUBS}


@torch.no_grad()
def powers(model, X, g, bs=16):
    """回傳 (trialpow, meanJ)：每個 trial 的功率平均；J 平均後的功率。"""
    model.eval()
    ds = WindowSet(X, g)
    psum = jsum = None
    for s in range(0, len(ds), bs):
        b = to(collate([ds[i] for i in range(s, min(s + bs, len(ds)))]), a.dev)
        b.pop("labels")
        with torch.autocast(a.dev, dtype=torch.bfloat16):
            h = model(**b).hidden_states.float()          # (B, 3, V, T)
        p, j = (h ** 2).sum((1, 3)).sum(0), h.sum(0)
        psum = p if psum is None else psum + p
        jsum = j if jsum is None else jsum + j
    n = len(ds)
    return (psum / n).cpu().numpy(), ((jsum / n) ** 2).sum((0, 2)).cpu().numpy()


models = [("DEMIST_zeroshot", "none", a.ckpt, SUBS)]
for f, subs, fold in (("A", SUBS, "A_sub01-04"), ("B", SUBS[:4], "B_sub05-07")):
    for ep in (10, 50):
        p = os.path.join(EXP, "ckpt", f"finetune_fold{f}_ep{ep:03d}.pt")
        if os.path.exists(p):
            models.append((f"DEMIST_ft_ep{ep}", fold, p, subs))
rows = []
for tag, fold, path, subs in models:
    m = build_model().to(a.dev)
    m.load_state_dict(torch.load(path, map_location=a.dev)["model"])
    for s in subs:
        for k, r in enumerate(Z[s]["runs"]):
            X = np.load(os.path.join(a.lmi, f"{s}_{r}.npy"))
            tp, mj = powers(m, X, G[s])
            ev = powers(m, X.mean(0, keepdims=True), G[s])[0]
            for agg, P in (("trialpow", tp), ("meanJ", mj), ("evoked", ev)):
                rows.append((s, r, Z[s]["labels"][k], Z[s]["mA"][k], tag, fold, agg,
                             *metrics(P, src, Z[s]["truth"][k]), Z[s]["floor"][k]))
    print(tag, fold, "完成", flush=True)
    pd.DataFrame(rows, columns=["sub", "run", "label", "mA", "model", "fold", "agg", "dle", "sd", "sd_p", "auc", "floor"]
                 ).to_csv(os.path.join(RES, a.out), index=False)
df = pd.read_csv(os.path.join(RES, a.out))
print(df.groupby(["model", "fold", "agg"])[["dle", "sd", "auc"]].median().round(3))
