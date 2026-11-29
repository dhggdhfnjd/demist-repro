"""R1 基線：MNE、dSPM、eLORETA 在 Localize-MI。兩種頭模型：

--fwd colin（預設，論文 Fig 6 的 FieldTrip／Colin27 管線）：
    Colin27 5003 點 leadfield、r0_lmi_prep.py 貼好的電極、同一個真值。
    源空間是 discrete（沒有皮質面結構），MNE 只允許自由方向 → loose = 1。
--fwd indiv（論文 §2.4.1 第二條「MNE-Python direct benchmarking」管線）：
    資料集作者附的個人 forward（derivatives/sourcemodelling/sub-XX/fwd，8,196 個皮質點、
    個人 MRI、自由方向）；MNE 預設 loose = 0.2（surface 源空間）。真值在個人 MRI 框。

兩者共同：
- 每個 session：平均參考、丟壞通道；evoked = trial 平均（1000 Hz、−190 到 +10 ms，同 DEMIST 的輸入窗）。
- 雜訊共變異：8 kHz、−250 到 −50 ms、method = 'auto'（論文同；用 eye_fiducials 的快取）。
- depth 0.8；MNE、dSPM λ² = 1/9（MNE-Python 預設）；eLORETA λ² = 0.05（論文）。
- 功率 P = 每源點 sum_t |j|²；指標見 common.metrics（SD 權重 = P²，同作者評估程式）。
--win w200（預設）：evoked = −190 到 +10 ms（1000 Hz，200 點），同 DEMIST 的輸入窗，P = 窗內 sum_t |j|²。
--win peak：照 Localize-MI 原論文（Mikulan 2020）與 eye_fiducials f2：8 kHz evoked 只取刺激假影峰值 ±2 ms，
    P = 這 4 ms 內 sum_t |j|²。用來檢查論文 Fig 6 的基線是不是這樣算的。
--lcmv（11-28 加，使用者要求加做論文 Fig 6 的 LCMV）：只在 w200。
    LCMV：MNE-Python make_lcmv 預設（reg 0.05 = 論文的 α 0.05、weight_norm unit-noise-gain-invariant、向量波束），
    只改 reduce_rank=True（預設 False 在 sub-03 奇異，見 lcmv_powers），
    資料共變異 = 這個 session 每個 trial 的 200 點窗（empirical），雜訊共變異同上（用來白化）。
    colin 另做 20 種 reg（10^-4 到 10^0 等比），對應論文「另外試 20 種正則化，確認沒有調得不好」→ r1_lcmv_sweep.csv。
用法：r1_baselines.py [--fwd colin|indiv] [--win w200|peak] [--lcmv] [--lmi data/lmi] [--out 檔名]
"""
import argparse
import os
import sys

import mne
import numpy as np
import pandas as pd

from common import DATA, RES, load_head, metrics

sys.path.insert(0, "/Users/lidahuang/Desktop/EEG_Tommy_shu/claude_experiments/eye_fiducials_20261104/code")
import lmi_lib as LM  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--fwd", default="colin", choices=["colin", "indiv"])
ap.add_argument("--lmi", default=os.path.join(DATA, "lmi"))
ap.add_argument("--win", default="w200", choices=["w200", "peak"])
ap.add_argument("--out", default=None)
ap.add_argument("--lcmv", action="store_true")
a = ap.parse_args()
assert not (a.lcmv and a.win != "w200"), "LCMV 只做 200 點窗"
out = a.out or ("r1_baselines" + ("" if a.fwd == "colin" else "_indiv") + ("" if a.win == "w200" else "_peak") + ".csv")
METHODS = (("MNE", 1 / 9), ("dSPM", 1 / 9), ("eLORETA", 0.05))
SWEEP = np.geomspace(1e-4, 1.0, 20)


def evoked_window(epo8, bads, return_epochs=False):
    """8 kHz epochs → 平均參考 → 1000 Hz → 最後 200 點（−190 到 +10 ms）的 trial 平均。"""
    e = epo8.copy()
    e.info["bads"] = bads
    e.set_eeg_reference("average", projection=True, verbose=False)
    e.apply_proj(verbose=False)
    e.resample(1000.0, verbose=False)
    x = e.get_data()[..., -200:]
    evo = mne.EvokedArray(x.mean(0), e.info, tmin=-0.19, nave=len(x), verbose=False)
    if return_epochs:
        return evo, mne.EpochsArray(x, e.info, tmin=-0.19, baseline=None, verbose=False)
    return evo


def lcmv_powers(epo, evo, fwd, cov, regs):
    """LCMV（MNE 預設，只改 reg）。資料共變異 = 每個 trial 的 200 點窗。回傳 {reg: 每源點 sum_t |j|²}。"""
    # reduce_rank=True：MNE 預設（False）在 sub-03 的部分源點，3×3 矩陣奇異，reg 0.05、0.5 都失敗（11-28 實測）；
    # 照 MNE 錯誤訊息的建議改 True，而且所有 session、所有 reg 都用 True，才一致。
    data_cov = mne.compute_covariance(epo, method="empirical", verbose=False)
    out = {}
    for reg in regs:
        try:
            f = mne.beamformer.make_lcmv(evo.info, fwd, data_cov, reg=reg, noise_cov=cov, reduce_rank=True, verbose=False)
        except ValueError as e:                  # 還是奇異：這個 session、這個 reg 記成失敗（NaN），不讓整批停掉
            print(f"  ⚠ LCMV reg {reg:g} 失敗：{str(e)[:60]}", flush=True)
            out[reg] = None
            continue
        d = mne.beamformer.apply_lcmv(evo, f, verbose=False).data
        out[reg] = (d ** 2).reshape(d.shape[0], -1).sum(1)
    return out


sweep_rows = []


rows = []
if a.fwd == "colin":
    pos = load_head()["cortex"][0]
    for sub in LM.SUBS:
        z = np.load(os.path.join(a.lmi, f"{sub}.npz"))
        fwd = mne.read_forward_solution(os.path.join(a.lmi, f"{sub}-fwd.fif"), verbose=False)
        for k, run in enumerate(z["runs"]):
            x = np.load(os.path.join(a.lmi, f"{sub}_{run}.npy"))
            ch = LM.channel_table(sub, run)
            bads = [c for c, s in zip(ch["name"], ch["status"]) if s == "bad"]
            if a.win == "w200":
                info = mne.create_info(list(z["names"]), 1000.0, "eeg")
                data, tmin, nave = x.mean(0), -0.19, len(x)
            else:
                e8, _, nave = LM.prepared(sub, str(run))  # 8 kHz、平均參考、±2 ms
                assert e8.ch_names == list(z["names"])
                info = mne.create_info(list(z["names"]), 8000.0, "eeg")
                data, tmin = e8.data, e8.tmin
            info.set_montage(mne.channels.make_dig_montage(dict(zip(z["names"], z["sensor"])), coord_frame="head"))
            info["bads"] = bads
            evo = mne.EvokedArray(data, info, tmin=tmin, nave=nave, verbose=False)
            evo.set_eeg_reference("average", projection=True, verbose=False)
            epo8 = LM.load_epochs(sub, str(run))
            epo8.set_eeg_reference("average", projection=True, verbose=False)
            epo8.apply_proj(verbose=False)
            cov = LM.covariance(sub, str(run), epo8)
            inv = mne.minimum_norm.make_inverse_operator(evo.info, fwd, cov, loose=1.0, depth=0.8, verbose=False)
            for method, lam in METHODS:
                stc = mne.minimum_norm.apply_inverse(evo, inv, lambda2=lam, method=method, verbose=False)
                P = (stc.data ** 2).sum(1)
                rows.append((sub, run, z["labels"][k], z["mA"][k], method, *metrics(P, pos, z["truth"][k]), z["floor"][k]))
            if a.lcmv:
                epo = mne.EpochsArray(x, info, tmin=-0.19, baseline=None, verbose=False)
                epo.set_eeg_reference("average", projection=True, verbose=False)
                Ps = lcmv_powers(epo, evo, fwd, cov, [0.05, *SWEEP])
                rows.append((sub, run, z["labels"][k], z["mA"][k], "LCMV",
                             *(metrics(Ps[0.05], pos, z["truth"][k]) if Ps[0.05] is not None else [np.nan] * 4), z["floor"][k]))
                sweep_rows += [(sub, run, reg, *(metrics(Ps[reg], pos, z["truth"][k]) if Ps[reg] is not None else [np.nan] * 4))
                               for reg in SWEEP]
        print(sub, flush=True)
else:
    for sub in LM.SUBS:
        fwd = mne.read_forward_solution(LM.fwd_path(sub), verbose=False)
        src = fwd["src"]
        assert src[0]["coord_frame"] == 4  # read_forward_solution 把源點放在 head 框
        # head 框 → 個人 MRI 框（surface RAS，公尺），跟真值同一個框；做法同 eye_fiducials 的 peak_errors
        pos = mne.transforms.apply_trans(LM.trans(sub), np.concatenate([s["rr"][s["vertno"]] for s in src]))
        for run in LM.runs(sub):
            ch = LM.channel_table(sub, run)
            bads = [c for c, s in zip(ch["name"], ch["status"]) if s == "bad"]
            epo8 = LM.load_epochs(sub, run)
            if a.win == "w200":
                evo, epo_w = evoked_window(epo8, bads, return_epochs=True)
            else:
                evo = LM.prepared(sub, run)[0]
            e8 = epo8.copy()
            e8.set_eeg_reference("average", projection=True, verbose=False)
            e8.apply_proj(verbose=False)
            cov = LM.covariance(sub, run, e8)
            inv = mne.minimum_norm.make_inverse_operator(evo.info, fwd, cov, loose="auto", depth=0.8, verbose=False)
            mid, _, _, ma = LM.stim_site(sub, run)  # 個人 MRI 框（surface RAS，公尺）
            floor = np.linalg.norm(pos - mid, axis=1).min() * 1e3
            for method, lam in METHODS:
                stc = mne.minimum_norm.apply_inverse(evo, inv, lambda2=lam, method=method, verbose=False)
                P = (stc.data ** 2).sum(1)
                rows.append((sub, run, LM.session_label(sub, run), ma, method, *metrics(P, pos, mid), floor))
            if a.lcmv:
                P = lcmv_powers(epo_w, evo, fwd, cov, [0.05])[0.05]
                rows.append((sub, run, LM.session_label(sub, run), ma, "LCMV",
                             *(metrics(P, pos, mid) if P is not None else [np.nan] * 4), floor))
        print(sub, flush=True)

df = pd.DataFrame(rows, columns=["sub", "run", "label", "mA", "method", "dle", "sd", "sd_p", "auc", "floor"])
df.to_csv(os.path.join(RES, out), index=False)
if sweep_rows:
    sw = pd.DataFrame(sweep_rows, columns=["sub", "run", "reg", "dle", "sd", "sd_p", "auc"])
    sw.to_csv(os.path.join(RES, "r1_lcmv_sweep.csv"), index=False)
    print("LCMV 20 種 reg 的 session 中位：\n", sw.groupby("reg")[["dle", "sd", "auc"]].median().round(3))
print(out, a.fwd, a.win)
print(df.groupby("method")[["dle", "sd", "sd_p", "auc"]].median().round(3))
print("floor 中位", round(df.groupby(["sub", "run"]).floor.first().median(), 1), "mm")
