"""Localize-MI 讀檔與共用計算。標準見 PREREG_feasibility.md。

座標框：electrodes.tsv 和基準點是 head 框（公尺）；trans 把 head 轉到 FreeSurfer surface RAS；
刺激接點用 space-surface 的 electrodes.tsv（公尺）。
"""
import glob
import json
import os
import re

os.environ.setdefault("OMP_NUM_THREADS", "1")
import base64
import xml.etree.ElementTree as ET
import zlib

import h5py
import mne
import numpy as np
import pandas as pd
from mne.transforms import Transform, apply_trans, invert_transform

ROOT = "/Volumes/Work/EEG_data/EEG_Tommy_shu/localize_mi/derivatives"
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
CACHE = os.path.join(HERE, "..", "data_cache", "lmi")
os.makedirs(CACHE, exist_ok=True)
SUBS = [f"sub-{i:02d}" for i in range(1, 8)]
TASK = "seegstim"
SIGMA = (0.3, 0.006, 0.3)
METHODS = ("dSPM", "MNE", "eLORETA")
LAMBDA2, LOOSE, DEPTH = 1.0 / 9.0, 0.2, 0.8
mne.set_log_level("ERROR")


def eeg_dir(sub):
    return os.path.join(ROOT, "epochs", sub, "eeg")


def runs(sub):
    fs = sorted(glob.glob(os.path.join(eeg_dir(sub), f"{sub}_task-{TASK}_run-*_epochs.npy")))
    return [re.search(r"run-\d+", f).group(0) for f in fs]


def all_run_ids(sub):
    """由 epochs.json 列出 session，下載中也能用。"""
    fs = sorted(glob.glob(os.path.join(eeg_dir(sub), f"{sub}_task-{TASK}_run-*_epochs.json")))
    return [re.search(r"run-\d+", f).group(0) for f in fs]


def electrodes(sub):
    e = pd.read_csv(os.path.join(eeg_dir(sub), f"{sub}_task-{TASK}_electrodes.tsv"), sep="\t")
    return e["name"].tolist(), np.array(e[["x", "y", "z"]].values, float, order="C")


def fiducials(sub):
    j = json.load(open(os.path.join(eeg_dir(sub), f"{sub}_task-{TASK}_coordsystem.json")))["AnatomicalLandmarkCoordinates"]
    return {k: np.array(v, float) for k, v in j.items()}


def trans(sub):
    with h5py.File(os.path.join(ROOT, "sourcemodelling", sub, "xfm", f"{sub}_from-head_to-surface.h5"), "r") as f:
        return Transform("head", "mri", f["trans"][()])


def _gifti_array(da):
    dtype = {"NIFTI_TYPE_FLOAT32": "f4", "NIFTI_TYPE_INT32": "i4", "NIFTI_TYPE_FLOAT64": "f8", "NIFTI_TYPE_UINT8": "u1"}[da.get("DataType")]
    end = "<" if da.get("Endian", "LittleEndian") in ("LittleEndian", "LSB") else ">"
    shape = [int(da.get(f"Dim{i}")) for i in range(int(da.get("Dimensionality")))]
    txt = da.find("Data").text
    enc = da.get("Encoding")
    if enc == "GZipBase64Binary":
        raw = zlib.decompress(base64.b64decode(txt))
    elif enc == "Base64Binary":
        raw = base64.b64decode(txt)
    elif enc == "ASCII":
        return np.array(txt.split(), dtype=end + dtype).reshape(shape)
    else:
        raise ValueError(enc)
    order = "F" if "ColumnMajor" in da.get("ArrayIndexingOrder", "") else "C"
    return np.frombuffer(raw, dtype=end + dtype).reshape(shape, order=order)


def surface(sub, name):
    """讀 GIFTI 表面。回傳 (rr, tris)，rr 單位 mm（surface RAS）。"""
    root = ET.parse(os.path.join(ROOT, "sourcemodelling", sub, "anat", f"{sub}_{name}.surf.gii")).getroot()
    out = {}
    for da in root.iter("DataArray"):
        out[da.get("Intent")] = _gifti_array(da)
    return out["NIFTI_INTENT_POINTSET"].astype(float), out["NIFTI_INTENT_TRIANGLE"].astype(int)


def fwd_path(sub):
    return os.path.join(ROOT, "sourcemodelling", sub, "fwd", f"{sub}_fwd.fif")


def session_label(sub, run):
    t = pd.read_csv(os.path.join(eeg_dir(sub), f"{sub}_task-{TASK}_{run}_epochs.tsv"), sep="\t")
    return t["trial_type"].unique().tolist()[0]


def stim_site(sub, run):
    """回傳 (中點, 兩接點, 半球索引, mA)。座標在 surface RAS，單位公尺。半球索引 0 = 左。"""
    label = session_label(sub, run)
    ch = label.split()[0]
    a, b = ch.split("-")
    first = a
    second = "".join(c for c in a if not c.isdigit()) + b
    t = pd.read_csv(os.path.join(ROOT, "epochs", sub, "ieeg", f"{sub}_task-{TASK}_space-surface_electrodes.tsv"), sep="\t").set_index("name")
    p = t.loc[[first, second], ["x", "y", "z"]].values.astype(float)
    return p.mean(0), p, (0 if "'" in ch else 1), float(label.split()[-1].replace("mA", ""))


def channel_table(sub, run):
    return pd.read_csv(os.path.join(eeg_dir(sub), f"{sub}_task-{TASK}_{run}_channels.tsv"), sep="\t")


def base_info(sub, pos=None):
    names, xyz = electrodes(sub)
    f = fiducials(sub)
    use = xyz if pos is None else pos
    mont = mne.channels.make_dig_montage(dict(zip(names, use)), nasion=f["NAS"], lpa=f["LPA"], rpa=f["RPA"], coord_frame="head")
    info = mne.create_info(names, sfreq=8000.0, ch_types="eeg")
    info.set_montage(mont, on_missing="raise")
    return info


def load_epochs(sub, run):
    data = np.load(os.path.join(eeg_dir(sub), f"{sub}_task-{TASK}_{run}_epochs.npy"), allow_pickle=False)
    ch = channel_table(sub, run)
    info = base_info(sub)
    if data.shape[1] != len(info["ch_names"]):
        raise ValueError(f"{sub} {run} 通道數 {data.shape} 和座標 {len(info['ch_names'])} 不一致")
    epo = mne.EpochsArray(data, info, tmin=-0.25, baseline=None, verbose=False)
    epo.info["bads"] = [c for c, s in zip(ch["name"], ch["status"]) if s == "bad"]
    return epo


def covariance(sub, run, epo):
    """照 Mikulan 2020：平均參考之後，用 −250 到 −50 ms、method='auto'。結果放快取。"""
    f = os.path.join(CACHE, f"{sub}_{run}-cov.fif")
    if os.path.exists(f):
        return mne.read_cov(f)
    cov = mne.compute_covariance(epo, method="auto", tmin=-0.25, tmax=-0.05, verbose=False)
    cov.save(f, overwrite=True, verbose=False)
    return cov


def prepared(sub, run):
    epo = load_epochs(sub, run)
    epo.set_eeg_reference("average", projection=True, verbose=False)
    epo.apply_proj(verbose=False)
    cov = covariance(sub, run, epo)
    evo = epo.average().crop(-0.002, 0.002)
    return evo, cov, len(epo)


def peak_errors(stc, src, tr, target, hemi):
    """回傳 (全腦最大點誤差, 刺激半球最大點誤差)，單位 mm。"""
    amp = np.abs(stc.data).max(1)
    n_l = len(stc.vertices[0])
    def coord(i):
        h = 0 if i < n_l else 1
        v = stc.vertices[h][i if h == 0 else i - n_l]
        return apply_trans(tr, src[h]["rr"][v])
    i_all = int(np.argmax(amp))
    if hemi == 0:
        i_h = int(np.argmax(amp[:n_l]))
    else:
        i_h = n_l + int(np.argmax(amp[n_l:]))
    return float(np.linalg.norm(coord(i_all) - target) * 1e3), float(np.linalg.norm(coord(i_h) - target) * 1e3)


def invert(evo, fwd, cov, method):
    inv = mne.minimum_norm.make_inverse_operator(evo.info, fwd, cov, loose=LOOSE, depth=DEPTH, verbose=False)
    return mne.minimum_norm.apply_inverse(evo, inv, lambda2=LAMBDA2, method=method, pick_ori=None, verbose=False), inv


def kabsch(a, b):
    """回傳 (R, t)，使 R a + t ≈ b。"""
    ca, cb = a.mean(0), b.mean(0)
    u, _, vt = np.linalg.svd((a - ca).T @ (b - cb))
    d = np.sign(np.linalg.det(vt.T @ u.T))
    R = vt.T @ np.diag([1, 1, d]) @ u.T
    return R, cb - R @ ca


def template_positions(sub, scale=False):
    """廠商 GSN-HydroCel-256 位置。用三個基準點對齊到這個人（scale=True 再加等比縮放）。回傳 head 框座標。"""
    names, _ = electrodes(sub)
    m = mne.channels.make_standard_montage("GSN-HydroCel-256").get_positions()
    src = np.array([m["nasion"], m["lpa"], m["rpa"]])
    f = fiducials(sub)
    dst = np.array([f["NAS"], f["LPA"], f["RPA"]])
    table = {k.lower(): v for k, v in m["ch_pos"].items()}
    pts = np.array([table[n.lower()] for n in names])
    s = 1.0
    if scale:
        s = np.linalg.norm(dst - dst.mean(0), axis=1).sum() / np.linalg.norm(src - src.mean(0), axis=1).sum()
    R, t = kabsch(src * s, dst)
    return (R @ (pts * s).T).T + t


def head_scalp(sub):
    """回傳 head 框的頭皮面 dict（rr 公尺）。"""
    rr, tris = surface(sub, "outer_skin")
    tr = invert_transform(trans(sub))
    return {"rr": apply_trans(tr, rr / 1e3), "tris": tris}


def project_scalp(pts, scalp):
    """投影到最近的頭皮三角面。"""
    from mne.surface import _project_onto_surface

    return _project_onto_surface(np.array(pts, float, order="C"), dict(rr=np.array(scalp["rr"], float, order="C"), tris=np.array(scalp["tris"], int, order="C")), project_rrs=True)[-1]


def frame_from_fiducials(sub):
    """回傳把 head 框轉到共同框（兩耳中點原點、x 朝 RPA、y 朝 NAS）的函式。"""
    f = fiducials(sub)
    o = (f["LPA"] + f["RPA"]) / 2
    x = f["RPA"] - f["LPA"]
    x = x / np.linalg.norm(x)
    y = f["NAS"] - o
    y = y - (y @ x) * x
    y = y / np.linalg.norm(y)
    z = np.cross(x, y)
    B = np.stack([x, y, z])
    return lambda p: (B @ (p - o).T).T
