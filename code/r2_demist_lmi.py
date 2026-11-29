"""R0／R1：DEMIST 在 Localize-MI（zero-shot 與微調）。

zero-shot：預訓練模型直接用（論文 Fig S4）。
微調（修訂 2：照 repo scripts/finetune.py + configs/finetune.yaml 的 HF Trainer 行為）：
  - AdamW lr 5e-5（betas 0.9/0.999、eps 1e-8）、weight decay 0（finetune.py 沒設 → HF 預設 0）。
  - 學習率線性遞減到 0、沒有 warmup（HF 預設 lr_scheduler_type = "linear"）。
  - batch 6、bf16、梯度裁切 1.0、種子 42。每個 trial 一筆（−190 到 +10 ms、1000 Hz、200 點、全域 z-score）。
  - 一批跨受試者洗牌（HF RandomSampler 對 ConcatDataset），見 model_io.collate_mixed。
  - epoch：finetune.yaml 是 50（作者說讀自實際那次的 training_args.bin），論文正文寫 10。
    做法：照 50 epoch 的學習率排程跑，在第 10 與第 50 個 epoch 各評估一次 → 兩種讀法都有。
  fold A（論文設定）：用 sub-01–04 微調，7 人都評估。
  fold B（補充）：用 sub-05–07 微調，評估 sub-01–04 → 跟 A 合起來，每人都有沒看過的分數。
評估：每個 session，每個 trial 的源功率 sum_t|j|² 平均 → DLE、SD（P² 權重）、SD_P、AUC。
用法：r2_demist_lmi.py <pretrain_ckpt.pt> [--epochs 50] [--eval_at 10 50] [--folds A B]
"""
import argparse
import math
import os
import time

import numpy as np
import pandas as pd
import torch

from common import DATA, EXP, RES, load_head, metrics
from model_io import Geometry, build_model, collate_mixed, infer_power

ap = argparse.ArgumentParser()
ap.add_argument("ckpt")
ap.add_argument("--epochs", type=int, default=50)
ap.add_argument("--eval_at", type=int, nargs="*", default=[10, 50])
ap.add_argument("--bs", type=int, default=6)
ap.add_argument("--folds", nargs="*", default=["A", "B"])
ap.add_argument("--lmi", default=os.path.join(DATA, "lmi"))
ap.add_argument("--out", default="r2_demist_lmi.csv")
a = ap.parse_args()
dev = "mps"
SUBS = [f"sub-{i:02d}" for i in range(1, 8)]
FOLDS = {"A": (SUBS[:4], SUBS), "B": (SUBS[4:], SUBS[:4])}
src = load_head()["cortex"][0]
Z = {s: np.load(os.path.join(a.lmi, f"{s}.npz")) for s in SUBS}
G = {s: Geometry(Z[s]["lf"], Z[s]["W"], Z[s]["sensor"], src, 2).to(dev) for s in SUBS}
EEG = {(s, r): np.load(os.path.join(a.lmi, f"{s}_{r}.npy")) for s in SUBS for r in Z[s]["runs"]}
log = open(os.path.join(EXP, "logs", "r2_demist_lmi.log"), "a")
cols = ["sub", "run", "label", "mA", "model", "fold", "dle", "sd", "sd_p", "auc", "floor"]
rows = []


def save():
    pd.DataFrame(rows, columns=cols).to_csv(os.path.join(RES, a.out), index=False)


def load_pre():
    m = build_model().to(dev)
    m.load_state_dict(torch.load(a.ckpt, map_location=dev)["model"])
    return m


def evaluate(m, subs, tag, fold):
    for s in subs:
        for k, r in enumerate(Z[s]["runs"]):
            P = infer_power(m, EEG[(s, r)], G[s], dev, bs=16).mean(0)
            rows.append((s, r, Z[s]["labels"][k], Z[s]["mA"][k], tag, fold, *metrics(P, src, Z[s]["truth"][k]), Z[s]["floor"][k]))
        print(tag, fold, s, flush=True, file=log)
    save()


def window(s, r, i):
    x = torch.as_tensor(np.asarray(EEG[(s, r)][i]), dtype=torch.float32)
    return (x - x.mean()) / x.std().clamp(min=1e-6), G[s]


def finetune(fold):
    train_subs, eval_subs = FOLDS[fold]
    torch.manual_seed(42)
    m = load_pre()
    opt = torch.optim.AdamW(m.parameters(), lr=5e-5, betas=(0.9, 0.999), eps=1e-8, weight_decay=0.0)
    items = [(s, r, i) for s in train_subs for r in Z[s]["runs"] for i in range(len(EEG[(s, r)]))]
    spe = math.ceil(len(items) / a.bs)  # HF：drop_last = False
    total = a.epochs * spe
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda st: max(0.0, (total - st) / total))  # get_linear_schedule_with_warmup(0, total)
    rng = np.random.default_rng(42)
    print(f"finetune fold {fold}：{len(items)} trial、每 epoch {spe} 步、共 {total} 步", file=log, flush=True)
    for ep in range(1, a.epochs + 1):
        m.train(); t0 = time.time(); ls = []
        perm = rng.permutation(len(items))
        for j in range(0, len(items), a.bs):
            b = collate_mixed([window(*items[q]) for q in perm[j:j + a.bs]])
            with torch.autocast(dev, dtype=torch.bfloat16):
                loss = m(**b).loss
            opt.zero_grad(set_to_none=True); loss.backward()
            torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); opt.step(); sched.step(); ls.append(loss.item())
        print(f"finetune fold {fold} ep {ep} loss {np.mean(ls):.4f} lr {sched.get_last_lr()[0]:.2e} {(time.time() - t0) / 60:.1f} 分", file=log, flush=True)
        if ep in a.eval_at:
            torch.save(dict(model=m.state_dict(), epoch=ep), os.path.join(EXP, "ckpt", f"finetune_fold{fold}_ep{ep:03d}.pt"))
            evaluate(m, eval_subs, f"DEMIST_ft_ep{ep}", f"{fold}_{'sub01-04' if fold == 'A' else 'sub05-07'}")
    return m


if __name__ == "__main__":
    evaluate(load_pre(), SUBS, "DEMIST_zeroshot", "none")
    for f in a.folds:
        finetune(f)
    print("完成", file=log, flush=True)
