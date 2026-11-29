"""A2：Tsinghua SSVEP Benchmark（Wang 2016，35 人、64 通道、250 Hz、6 秒 × 40 目標 × 6 block）。

每 trial：250 → 100 Hz（resample_poly 2/5）→ 600 點 → 3 個 200 點窗；去掉 CB1、CB2（repo 同）；平均參考。
z-score 在讀取時做（每窗一個全域平均／標準差，同 repo）。
受試者層級切分：S1–S32 訓練，S33–S35 驗證（約 90/10）。
.7z 解到暫存資料夾，讀完就刪。
"""
import glob
import os
import shutil
import sys
import tempfile

import numpy as np
import py7zr
import scipy.io as sio
from scipy.signal import resample_poly

from common import DATA, TSINGHUA62, avg_ref

RAW = "/Volumes/Work/EEG_data/EEG_Tommy_shu/tsinghua_ssvep_benchmark/raw"


def channel_names():
    names = []
    for line in open(os.path.join(RAW, "64-channels.loc")):
        p = line.split()
        if len(p) >= 4:
            names.append(p[3].strip().rstrip("."))
    return names


def one(i):
    tmp = tempfile.mkdtemp(dir=DATA)
    try:
        with py7zr.SevenZipFile(os.path.join(RAW, f"S{i}.mat.7z")) as z:
            z.extractall(tmp)
        f = glob.glob(os.path.join(tmp, "**", "*.mat"), recursive=True)[0]
        d = sio.loadmat(f)["data"].astype(np.float32)  # (64, 1500, 40, 6)
    finally:
        shutil.rmtree(tmp)
    x = d.transpose(2, 3, 0, 1).reshape(-1, 64, 1500)  # (240, 64, 1500)
    x = np.delete(x, [59, 63], axis=1)                 # CB1、CB2
    x = resample_poly(x, 2, 5, axis=-1).astype(np.float32)  # (240, 62, 600)
    x = avg_ref(x)
    return x.reshape(240, 62, 3, 200).transpose(0, 2, 1, 3).reshape(-1, 62, 200)


if __name__ == "__main__":
    names = channel_names()
    kept = [n for k, n in enumerate(names) if k not in (59, 63)]
    print("CB 位置:", names[59], names[63])
    assert [n.upper() for n in kept] == [n.upper() for n in TSINGHUA62], list(zip(kept, TSINGHUA62))
    out = {"train": [], "val": []}
    for i in range(1, 36):
        out["train" if i <= 32 else "val"].append(one(i))
        print(i, end=" ", flush=True)
        sys.stdout.flush()
    for k, v in out.items():
        a = np.concatenate(v)
        np.save(f"{DATA}/ssvep_{k}.npy", a)
        print(k, a.shape)
