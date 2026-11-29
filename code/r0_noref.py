"""R0 對照版：Localize-MI 的 DEMIST 輸入「不重新參考」（STEPS.md C2；11-28 加）。

作者程式（`load_bids` → `.resample(1000)` → 最後 200 點）與 MODEL_CARD 都不重新參考；論文說有平均參考。
主要分析跟論文（`r0_lmi_prep.py` 有平均參考）。這裡做作者程式的版本，只用來跑 zero-shot 對照。
跟 r0_lmi_prep.py 只差一步：沒有 set_eeg_reference。leadfield、電極、真值都用同一份（data/lmi/{sub}.npz 的連結）。
輸出 data/lmi_noref/{sub}_{run}.npy 與 {sub}.npz（連結）。
用法：cd code && ../.venv/bin/python r0_noref.py
"""
import os
import sys

import numpy as np

from common import DATA

sys.path.insert(0, "/Users/lidahuang/Desktop/EEG_Tommy_shu/claude_experiments/eye_fiducials_20261104/code")
import lmi_lib as LM  # noqa: E402

SRC, OUT = os.path.join(DATA, "lmi"), os.path.join(DATA, "lmi_noref")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for sub in LM.SUBS:
        z = np.load(os.path.join(SRC, f"{sub}.npz"))
        link = os.path.join(OUT, f"{sub}.npz")
        if not os.path.exists(link):
            os.symlink(os.path.join(SRC, f"{sub}.npz"), link)
        for run in z["runs"]:
            epo = LM.load_epochs(sub, str(run))
            epo.resample(1000.0, verbose=False)
            x = epo.get_data()[..., -200:].astype(np.float32)
            ref = np.load(os.path.join(SRC, f"{sub}_{run}.npy"), mmap_mode="r")
            assert x.shape == ref.shape, (sub, run, x.shape, ref.shape)
            np.save(os.path.join(OUT, f"{sub}_{run}.npy"), x)
        cm = np.abs(x.mean(1)).mean() / np.abs(x).mean()
        print(f"{sub}：{len(z['runs'])} session；最後一個 session 的通道平均／通道絕對值 = {cm:.2f}（平均參考版約 0）", flush=True)
