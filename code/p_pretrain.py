"""P：預訓練（SSVEP 訓練集 + 模擬訓練集），自寫迴圈，超參數照 configs/pretrain.yaml 與 scripts/train.py。

AdamW lr 1e-4（betas 0.9/0.999、eps 1e-8）、wd 0.01、固定學習率（constant_with_warmup、warmup 0）、
batch 16、bf16 autocast、梯度裁切 1.0、種子 42 —— 都是 HF Trainer 在 repo 設定下的行為。
v2（2026-11-27 修訂 2）補上 repo 的兩個細節：
  1. 初始化：scripts/train.py 的 model_init 對所有 dim > 1 的參數做 Xavier uniform。
  2. weight decay：HF Trainer 不對名字含 "bias" 的參數做 decay（get_decay_parameter_names）。
v1（沒有這兩項）的 checkpoint 留在 ckpt/pretrain_v1/、紀錄在 logs/pretrain_v1.log。
預算用步數（--max_steps，預設 80,000 步 ≈ 每步 2.1 秒時 47 小時的運算）。
  為什麼不用牆鐘時間：11-27 23:32 螢幕闔上，Mac 進入睡眠，牆鐘照走、訓練幾乎沒動（紀錄在 logs/pretrain_v2_sleep.log）。
  每 100 步記一行：最近 100 步每步秒數的中位、這 100 步花的牆鐘分鐘、時間戳；單步超過 30 秒就標 ⚠（多半是睡眠）。
  「運算」時數只累加每步最多 30 秒，睡眠不算。
每個 epoch 存 latest.pt，每 5 epoch 另存模型。中斷後重跑同一個指令就會續跑。
11-28 起由 run_guard.sh 看守：MPS 有記憶體洩漏（每步約 2.5 MB），看守在 epoch 存檔後停掉、續跑，放掉洩漏的記憶體。
"""
import argparse
import os
import time

import numpy as np
import torch
from torch.utils.data import ConcatDataset, DataLoader

from common import DATA, EXP
from model_io import WindowSet, build_model, colin62, collate

ap = argparse.ArgumentParser()
ap.add_argument("--max_steps", type=int, default=80000)
ap.add_argument("--max_epochs", type=int, default=80)
ap.add_argument("--out", default=os.path.join(EXP, "ckpt", "pretrain"))
ap.add_argument("--bs", type=int, default=16)
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
log = open(os.path.join(EXP, "logs", "pretrain.log"), "a")
dev = "mps"
torch.manual_seed(42)  # HF TrainingArguments 預設 seed
np.random.seed(42)

g = colin62().to(dev)
tr = ConcatDataset([WindowSet(np.load(f"{DATA}/ssvep_train.npy", mmap_mode="r"), g),
                    WindowSet(np.load(f"{DATA}/sim_train.npy", mmap_mode="r"), g)])
rng = np.random.default_rng(1)
va_ssvep = np.load(f"{DATA}/ssvep_val.npy", mmap_mode="r")
va = {"ssvep": WindowSet(va_ssvep[np.sort(rng.choice(len(va_ssvep), 256, replace=False))], g),
      "sim": WindowSet(np.load(f"{DATA}/sim_val.npy")[:256], g)}
dl = DataLoader(tr, batch_size=args.bs, shuffle=True, collate_fn=collate, drop_last=True, num_workers=0)

model = build_model()
for p in model.parameters():  # 同 repo scripts/train.py 的 model_init
    if p.dim() > 1:
        torch.nn.init.xavier_uniform_(p)
model = model.to(dev)
from transformers.pytorch_utils import ALL_LAYERNORM_LAYERS  # noqa: E402
from transformers.trainer_pt_utils import get_parameter_names  # noqa: E402
decay = {n for n in get_parameter_names(model, ALL_LAYERNORM_LAYERS) if "bias" not in n}  # 同 Trainer.get_decay_parameter_names
groups = [{"params": [p for n, p in model.named_parameters() if n in decay], "weight_decay": 0.01},
          {"params": [p for n, p in model.named_parameters() if n not in decay], "weight_decay": 0.0}]
opt = torch.optim.AdamW(groups, lr=1e-4, betas=(0.9, 0.999), eps=1e-8)
print(f"參數：decay {sum(p.numel() for p in groups[0]['params']):,}、不 decay {sum(p.numel() for p in groups[1]['params']):,}", file=log, flush=True)
step, epoch = 0, 0
latest = os.path.join(args.out, "latest.pt")
if os.path.exists(latest):
    ck = torch.load(latest, map_location=dev)
    model.load_state_dict(ck["model"]); opt.load_state_dict(ck["opt"])
    step, epoch = ck["step"], ck["epoch"]
    print(f"續跑：step {step}、epoch {epoch}", file=log, flush=True)
    # 續跑時換種子，不然每次續跑都重複第 0 個 epoch 的資料順序（11-28 加；run_guard.sh 會定期續跑，見該檔說明）
    torch.manual_seed(42 + epoch)
    np.random.seed(42 + epoch)
active = ck.get("active", ck["step"] * 2.1) if os.path.exists(latest) else 0.0  # 舊 checkpoint 沒有 active → 用 2.1 秒／步估


def val_loss():
    model.eval()
    out = {}
    with torch.no_grad():
        for k, ds in va.items():
            ls = []
            for s in range(0, len(ds), 32):
                b = collate([ds[i] for i in range(s, min(s + 32, len(ds)))])
                with torch.autocast(dev, dtype=torch.bfloat16):
                    ls.append(model(**b).loss.float().item())
            out[k] = float(np.mean(ls))
    model.train()
    return out


print(f"開始：訓練 {len(tr)} 窗，每 epoch {len(dl)} 步，預算 {args.max_steps} 步（現在 step {step}）"
      f" {time.strftime('%m-%d %H:%M')}", file=log, flush=True)
done = step >= args.max_steps
while epoch < args.max_epochs and not done:
    model.train()
    run, win, t_last = [], [], time.time()
    for b in dl:
        with torch.autocast(dev, dtype=torch.bfloat16):
            loss = model(**b).loss
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        step += 1
        run.append(loss.item())
        now = time.time()
        win.append(now - t_last)
        active += min(now - t_last, 30.0)  # 單步超過 30 秒多半是睡眠，不算運算時間
        t_last = now
        if step % 100 == 0:
            slow = sum(d > 30 for d in win)
            print(f"step {step} ep {epoch} loss {np.mean(run[-100:]):.4f} {np.median(win):.2f}s/step"
                  f" 牆鐘 {sum(win) / 60:.1f} 分 {time.strftime('%m-%d %H:%M')}"
                  + (f" ⚠ {slow} 步超過 30 秒（Mac 睡眠？）" if slow else ""), file=log, flush=True)
            win = []
        if step >= args.max_steps:
            done = True
            break
    if not done:
        epoch += 1
    v = val_loss()
    print(f"EPOCH {epoch} step {step} train {np.mean(run):.4f} val_ssvep {v['ssvep']:.4f} val_sim {v['sim']:.4f}"
          f" 運算累計 {active / 3600:.1f}h {time.strftime('%m-%d %H:%M')}", file=log, flush=True)
    torch.save(dict(model=model.state_dict(), opt=opt.state_dict(), step=step, epoch=epoch, active=active), latest + ".tmp")
    os.replace(latest + ".tmp", latest)
    if epoch % 5 == 0 or done:
        torch.save(dict(model=model.state_dict(), step=step, epoch=epoch), os.path.join(args.out, f"ep{epoch:03d}_step{step}.pt"))
print("結束", file=log, flush=True)
