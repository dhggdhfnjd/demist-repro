"""R0 準備：Localize-MI → Colin27 框。

每人：數位化電極（head 框）→ 軸換成 Colin 原生框（x 前、y 左）→ ICP 貼到 Colin27 頭皮 → 投影到頭皮。
ICP 預設 'traditional'（9 參數，各軸縮放，同 FieldTrip cfg.warp，repo finetune.yaml 的設定）；
--warp globalrescale 是舊版（7 參數等比），輸出放 data/lmi_globalrescale。
刺激接點中點：surface RAS →（逆 trans）head → 同一個轉換 → Colin27。這是 DLE 的真值。
每人一組 256 通道 BEM leadfield（平均參考）+ eLORETA W。
EEG：8 kHz、−250 到 +10 ms；平均參考（排除壞通道）→ 1000 Hz → 最後 200 點（−190 到 +10 ms，同 repo 的取法）。
壞通道照 repo 留在 DEMIST 的輸入；基線方法丟掉壞通道。
輸出 data/lmi/{sub}.npz、{sub}_{run}.npy、{sub}-fwd.fif。
"""
import os
import sys

import mne
import numpy as np
from mne.transforms import apply_trans, invert_transform

from common import DATA, RES, bem_solution, eloreta_weights, forward, load_head

sys.path.insert(0, "/Users/lidahuang/Desktop/EEG_Tommy_shu/claude_experiments/eye_fiducials_20261104/code")
import lmi_lib as LM  # noqa: E402

import argparse  # noqa: E402
_ap = argparse.ArgumentParser()
_ap.add_argument("--warp", default="traditional", choices=["traditional", "globalrescale"])
_ap.add_argument("--out", default=None)
_A, _ = _ap.parse_known_args()
OUT = _A.out or os.path.join(DATA, "lmi" if _A.warp == "traditional" else "lmi_globalrescale")


def umeyama(a, b):
    """相似轉換 s R a + t ≈ b。"""
    ca, cb = a.mean(0), b.mean(0)
    A, B = a - ca, b - cb
    u, d, vt = np.linalg.svd(B.T @ A / len(a))
    S = np.diag([1, 1, np.sign(np.linalg.det(u @ vt))])
    R = u @ S @ vt
    s = np.trace(np.diag(d) @ S) / (A ** 2).sum(1).mean()
    return s, R, cb - s * R @ ca


def dense(rr, tris, n=2):
    pts = [rr]
    for k in range(1, n + 1):
        for w in ((k, 0), (0, k)):
            a = w[0] / (n + 1); b = w[1] / (n + 1)
            pts.append((1 - a - b) * rr[tris[:, 0]] + a * rr[tris[:, 1]] + b * rr[tris[:, 2]])
    pts.append(rr[tris].mean(1))
    return np.concatenate(pts)


def align(xyz_head, scalp, warp="traditional"):
    """把數位化電極貼到 Colin27 頭皮。

    第 1 段：等比 ICP（7 參數：旋轉、平移、一個縮放）＝ FieldTrip cfg.warp = 'globalrescale'。
    第 2 段（warp = 'traditional'，預設）：從第 1 段的解出發，再做 9 參數 ICP
      ＝ FieldTrip cfg.warp = 'traditional'：Q = R · diag(sx, sy, sz) · P + t
      （先沿受試者自己的前後、左右、上下軸縮放，再旋轉、平移；同 ft_warp_apply 的 T·R·S）。
    repo 的 finetune.yaml 用 use_elect_align_method: "traditional"（另一個選項是 "globalrescale"）。
    回傳 (貼好的電極, 轉換函數, 縮放, 殘差中位 mm)。
    """
    from scipy.optimize import least_squares
    from scipy.spatial import cKDTree
    from scipy.spatial.transform import Rotation
    P = np.c_[xyz_head[:, 1], -xyz_head[:, 0], xyz_head[:, 2]]  # MNE head → Colin 原生（x 前、y 左）
    cloud = dense(*scalp)
    tree = cKDTree(cloud)
    s, R, t = 1.0, np.eye(3), cloud.mean(0) - P.mean(0)
    for it in range(100):
        Q = s * P @ R.T + t
        d, j = tree.query(Q)
        keep = d < np.percentile(d, 90)  # 去掉最遠 10 %（臉頰／頸部）
        s, R, t = umeyama(P[keep], cloud[j[keep]])
    rv, sc = Rotation.from_matrix(R).as_rotvec(), np.full(3, s)

    def apply(x, rv, sc, t):
        return (x * sc) @ Rotation.from_rotvec(rv).as_matrix().T + t

    if warp == "traditional":
        prm = np.r_[rv, sc, t]
        for it in range(50):
            Q = apply(P, prm[:3], prm[3:6], prm[6:])
            d, j = tree.query(Q)
            keep = d < np.percentile(d, 90)
            tgt = cloud[j[keep]]
            new = least_squares(lambda q: (apply(P[keep], q[:3], q[3:6], q[6:]) - tgt).ravel(), prm).x
            if np.abs(new - prm).max() < 1e-7:
                prm = new
                break
            prm = new
        rv, sc, t = prm[:3], prm[3:6], prm[6:]
    Q = apply(P, rv, sc, t)
    d, _ = tree.query(Q)
    to_colin = lambda x: apply(np.c_[x[:, 1], -x[:, 0], x[:, 2]], rv, sc, t)  # noqa: E731
    return Q, to_colin, sc, float(np.median(d) * 1e3)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    head = load_head()
    bem = bem_solution(head)
    srcpos = head["cortex"][0]
    log = []
    for sub in LM.SUBS:
        names, xyz = LM.electrodes(sub)
        Q, to_colin, s, resid = align(xyz, head["scalp"], warp=_A.warp)
        Q = LM.project_scalp(Q, dict(rr=head["scalp"][0], tris=head["scalp"][1]))
        L, nn, fwd = forward(head, bem, names, Q, return_fwd=True)
        mne.write_forward_solution(os.path.join(OUT, f"{sub}-fwd.fif"), fwd, overwrite=True)
        W, nit, _ = eloreta_weights(L)
        inv_tr = invert_transform(LM.trans(sub))
        runs, truth, floor, mA, labels = [], [], [], [], []
        for run in LM.runs(sub):
            mid, _, _, ma = LM.stim_site(sub, run)
            p = to_colin(apply_trans(inv_tr, mid[None]))[0]
            epo = LM.load_epochs(sub, run)
            epo.set_eeg_reference("average", projection=True, verbose=False)
            epo.apply_proj(verbose=False)
            epo.resample(1000.0, verbose=False)
            x = epo.get_data()[..., -200:].astype(np.float32)
            np.save(os.path.join(OUT, f"{sub}_{run}.npy"), x)
            runs.append(run); truth.append(p); mA.append(ma); labels.append(LM.session_label(sub, run))
            floor.append(np.linalg.norm(srcpos - p, axis=1).min() * 1e3)
        np.savez(os.path.join(OUT, f"{sub}.npz"), lf=L.astype(np.float32), W=W.transpose(1, 2, 0).astype(np.float32),
                 sensor=Q.astype(np.float32), names=np.array(names), runs=np.array(runs), truth=np.array(truth),
                 mA=np.array(mA), labels=np.array(labels), floor=np.array(floor), scale=s, resid=resid)
        line = f"{sub}: {len(names)} ch，{_A.warp} 縮放 {np.round(s, 3).tolist()}，殘差中位 {resid:.1f} mm，{len(runs)} session，真值到最近源點中位 {np.median(floor):.1f} mm（最大 {np.max(floor):.1f}），eLORETA {nit} 次"
        print(line, flush=True); log.append(line)
    open(os.path.join(RES, "r0_prep.txt" if _A.warp == "traditional" else "r0_prep_globalrescale.txt"), "w").write("\n".join(log) + "\n")
