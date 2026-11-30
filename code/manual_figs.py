"""說明書（圖解版）用的數據圖。標準 matplotlib，直接從資料、結果檔、訓練紀錄算。

輸出 ../manual/figs/fig_*.png；統計圖另存畫圖用的 fig_*.csv。
用法：cd code && ../.venv/bin/python manual_figs.py
只用 CPU（約 1 分鐘），跟預訓練同時跑沒問題。
"""
import os
import re
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from common import (ASSETS, DATA, EXP, RES, TSINGHUA62, eloreta_inverse, metrics,  # noqa: E402
                    mne_inverse, source_power)

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "Heiti TC", "PingFang TC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["savefig.dpi"] = 200
OUT = os.path.join(EXP, "manual", "figs")
os.makedirs(OUT, exist_ok=True)
COL = {"MNE": "C0", "dSPM": "C1", "eLORETA": "C2", "DEMIST": "C3", "LCMV": "C4"}

L = np.load(f"{ASSETS}/lf62.npy").astype(float)                          # (62, 5003, 3)
W = np.load(f"{ASSETS}/eloreta_W62.npy").astype(float).transpose(2, 0, 1)
pos = np.load(f"{ASSETS}/source_pos.npy").astype(float)                  # (5003, 3) 公尺；x 前、y 左、z 上
sen = np.load(f"{ASSETS}/sensor62.npy").astype(float)                    # (62, 3)，TSINGHUA62 的順序
V = len(pos)
assert TSINGHUA62[int(np.argmax(sen[:, 2]))] in ("Cz", "FCz", "CPz", "C1", "C2"), "電極順序不對"
summary = []


def top(xyz):
    """從上面看、鼻子朝上：橫軸 = −y（右腦在右），縱軸 = x。單位 mm。"""
    return -xyz[:, 1] * 1000, xyz[:, 0] * 1000


def left(xyz):
    """從左邊看、鼻子朝左：橫軸 = −x，縱軸 = z。單位 mm。"""
    return -xyz[:, 0] * 1000, xyz[:, 2] * 1000


def draw_cortex(ax, view=top, light=False):
    dep = pos[:, 2] if view is top else pos[:, 1]
    o = np.argsort(dep)
    h, v = view(pos[o])
    lo, hi = (dep.min() - 2.5 * np.ptp(dep), dep.max() + np.ptp(dep)) if light else (dep.min() - np.ptp(dep), dep.max() + 0.3 * np.ptp(dep))
    ax.scatter(h, v, s=1.2, c=dep[o], cmap="Greys", vmin=lo, vmax=hi, lw=0, rasterized=True)
    ax.set_aspect("equal")
    ax.set_axis_off()


def fig_head():
    fig, axs = plt.subplots(1, 2, figsize=(8, 4))
    for ax, view, ttl in ((axs[0], top, "從上面看（鼻子朝上）"), (axs[1], left, "從左邊看（鼻子朝左）")):
        draw_cortex(ax, view)
        keep = np.ones(len(sen), bool) if view is top else sen[:, 1] > -0.01
        hs, vs = view(sen)
        ax.scatter(hs[keep], vs[keep], s=22, c="C3", edgecolors="k", lw=0.5, zorder=3)
        for name in ("Fpz", "Fz", "Cz", "Pz", "Oz", "T7", "T8", "C3"):
            k = TSINGHUA62.index(name)
            if keep[k]:
                ax.annotate(name, (hs[k], vs[k]), textcoords="offset points", xytext=(4, 4), fontsize=8)
        ax.set_title(ttl, fontsize=10)
    fig.suptitle("Colin27 頭模型：5,003 個源點（灰點）與 62 個電極（紅點）", fontsize=11)
    fig.tight_layout()
    fig.savefig(f"{OUT}/fig_head.png")
    plt.close(fig)


def fig_leadfield():
    smax = np.linalg.svd(L.transpose(1, 0, 2), compute_uv=False)[:, 0]   # 每個源點最強方向的增益
    loud, quiet = int(np.argmax(smax)), int(np.argmin(smax))
    near = lambda v: np.linalg.norm(sen - pos[v], axis=1).min() * 1000  # noqa: E731

    def pattern(v):
        U, S, _ = np.linalg.svd(L[:, v, :], full_matrices=False)
        return U[:, 0] * S[0]                                            # 正負 = 電位方向

    g_loud, g_quiet = pattern(loud), pattern(quiet)
    vmax = np.abs(g_loud).max()
    ratio = smax[quiet] / smax[loud]
    fig, axs = plt.subplots(1, 3, figsize=(10.5, 4))
    panels = ((loud, g_loud, vmax, f"增益最大的源點\n離最近電極 {near(loud):.0f} mm"),
              (quiet, g_quiet, vmax, f"增益最小的源點（同一色階）\n離最近電極 {near(quiet):.0f} mm，增益是左圖的 {ratio:.3f} 倍"),
              (quiet, g_quiet, np.abs(g_quiet).max(), f"同一個增益最小的源點\n色階放大 {1 / ratio:.0f} 倍"))
    for ax, (v, g, vm, ttl) in zip(axs, panels):
        draw_cortex(ax, top, light=True)
        hs, vs = top(sen)
        sc = ax.scatter(hs, vs, c=g, cmap="RdBu_r", vmin=-vm, vmax=vm, s=70, edgecolors="0.35", lw=0.5, zorder=3)
        h, vv = top(pos[[v]])
        ax.scatter(h, vv, marker="*", s=260, c="gold", edgecolors="k", lw=0.8, zorder=4)
        ax.set_title(ttl, fontsize=9)
    fig.colorbar(sc, ax=axs, shrink=0.6, label="電極收到的電位（任意單位）")
    fig.suptitle("leadfield 的一欄：一個源點（星號）放 1 單位電流，62 個電極各收到多少", fontsize=11)
    fig.savefig(f"{OUT}/fig_leadfield.png", bbox_inches="tight")
    plt.close(fig)
    summary.append(f"leadfield：最大增益源點 {loud}（離電極 {near(loud):.0f} mm），最小 {quiet}（{near(quiet):.0f} mm），比值 {ratio:.4f}")


def pick_s1_example(snr=4.0):
    """選 SNR 4 時 MNE、eLORETA 的 DLE 都接近中位數、而且從上面看得到的一筆。"""
    b = pd.read_csv(f"{RES}/s1_baselines.csv")
    s = b[b.snr == snr]
    med = s.groupby("method").dle.median()
    w = s.pivot_table(index=["roi", "rep", "vertex"], columns="method", values="dle").reset_index()
    w = w[pos[w.vertex.astype(int), 2] > np.percentile(pos[:, 2], 60)]
    w = w.assign(gap=(w.MNE - med.MNE).abs() + (w.eLORETA - med.eLORETA).abs()).sort_values("gap")
    return b, w.iloc[0], med


def fig_suspect(snr=4.0):
    b, r, med = pick_s1_example(snr)
    X = np.load(f"{DATA}/sim_test_S1.npy").astype(float)
    meta = np.load(f"{DATA}/sim_test_S1_meta.npy")
    i = int(np.where((meta[:, 0] == r.roi) & (meta[:, 1] == r.rep) & (meta[:, 3] == snr))[0][0])
    v, x = int(meta[i, 2]), X[i]
    nv = x.var() / (1 + snr)                                   # 同 s1_baselines.py
    P = {"MNE": source_power(mne_inverse(L, noise_var=nv) @ x, V),
         "eLORETA": source_power(eloreta_inverse(L, W) @ x, V)}
    rows = []
    for m, p in P.items():
        dle, sd, sd_p, auc = metrics(p, pos, pos[v])
        ref = b[(b.method == m) & (b.roi == r.roi) & (b.rep == r.rep) & (b.snr == snr)].iloc[0]
        assert abs(ref.dle - dle) < 1e-6 and abs(ref.sd - sd) < 1e-6, "跟 s1_baselines.csv 對不上"
        rows.append((m, dle, sd, sd_p, auc))
    pd.DataFrame(rows, columns=["method", "dle", "sd", "sd_p", "auc"]).assign(vertex=v, snr=snr).to_csv(
        f"{OUT}/fig_suspect.csv", index=False)
    fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.9))
    draw_cortex(axs[0], top)
    h, vv = top(pos[[v]])
    axs[0].scatter(h, vv, marker="*", s=300, c="gold", edgecolors="k", lw=0.8, zorder=4)
    axs[0].set_title(f"真正的源點\n（星號，源點 {v}）\n", fontsize=9.5)
    for ax, (m, dle, sd, sd_p, auc) in zip(axs[1:], rows):
        p = P[m] / P[m].max()
        o = np.argsort(p)
        hh, vv2 = top(pos[o])
        sc = ax.scatter(hh, vv2, c=p[o], cmap="YlOrRd", vmin=0, vmax=1, s=3, lw=0, rasterized=True)
        ax.scatter(h, vv, marker="*", s=300, c="gold", edgecolors="k", lw=0.8, zorder=4)
        ph, pv = top(pos[[int(np.argmax(p))]])
        ax.scatter(ph, pv, marker="x", s=90, c="k", lw=2, zorder=5)
        ax.set_aspect("equal")
        ax.set_axis_off()
        ax.set_title(f"{m}\nDLE {dle:.1f} mm、SD {sd:.1f} mm\nAUC {auc:.2f}", fontsize=9.5)
    fig.colorbar(sc, ax=axs, shrink=0.6, label="源功率 P（除以最大值）")
    fig.suptitle(f"同一筆單源模擬（SNR {snr:g}）：星號 = 真值，× = 估計的峰值", fontsize=11)
    fig.savefig(f"{OUT}/fig_suspect.png", bbox_inches="tight")
    plt.close(fig)
    summary.append(f"嫌疑圖：源點 {v}、SNR {snr:g}；" + "；".join(f"{m} DLE {d:.1f} SD {s:.1f} AUC {a:.2f}" for m, d, s, _, a in rows)
                   + f"（該 SNR 中位：MNE {med.MNE:.1f}、eLORETA {med.eLORETA:.1f}）")
    return r


def fig_snr(r):
    X = np.load(f"{DATA}/sim_test_S1.npy").astype(float)
    meta = np.load(f"{DATA}/sim_test_S1_meta.npy")
    sel = {s: int(np.where((meta[:, 0] == r.roi) & (meta[:, 1] == r.rep) & (meta[:, 3] == s))[0][0]) for s in (0.2, 1.0, 16.0)}
    ch = int(np.argmax(X[sel[16.0]].var(1)))
    t = np.arange(200) / 100.0
    fig, axs = plt.subplots(3, 1, figsize=(7, 4.6), sharex=True, sharey=True)
    for ax, (s, i) in zip(axs, sel.items()):
        ax.plot(t, X[i, ch], color="0.25", lw=0.9)
        ax.set_title(f"SNR {s:g}：訊號功率是雜訊功率的 {s:g} 倍", fontsize=9.5, loc="left")
        ax.set_yticks([])
    axs[-1].set_xlabel("時間（秒）")
    fig.suptitle(f"同一個源點、同一個電極（{TSINGHUA62[ch]}）、三種 SNR：訊號一樣大，雜訊不同", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(f"{OUT}/fig_snr.png")
    plt.close(fig)


def fig_s1():
    b = pd.read_csv(f"{RES}/s1_baselines.csv")
    q = b.groupby(["method", "snr"]).dle.quantile([0.25, 0.5, 0.75]).unstack()
    q.columns = ["q25", "median", "q75"]
    q.reset_index().to_csv(f"{OUT}/fig_s1_baselines.csv", index=False)
    n = b[b.method == "MNE"].groupby("snr").size().iloc[0]
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    for m in ("MNE", "eLORETA"):
        d = q.loc[m]
        ax.plot(d.index, d["median"], "o-", color=COL[m], label=f"{m}（中位數；色帶 = 四分位距）")
        ax.fill_between(d.index, d.q25, d.q75, color=COL[m], alpha=0.18)
        for s, y in d["median"].items():
            ax.annotate(f"{y:.1f}", (s, y), textcoords="offset points", xytext=(0, 6), ha="center", fontsize=7.5, color=COL[m])
    snrs = sorted(b.snr.unique())
    ax.set_xscale("log")
    ax.set_xticks(snrs)
    ax.set_xticklabels([f"{s:g}" for s in snrs])
    ax.minorticks_off()
    ax.set_xlabel("SNR（訊號功率 ÷ 雜訊功率）")
    ax.set_ylabel("DLE（mm）")
    ax.set_title(f"單源模擬 S1：基線方法的定位誤差（每個 SNR {n} 筆）", fontsize=10.5)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(f"{OUT}/fig_s1_baselines.png")
    plt.close(fig)
    summary.append("S1 DLE 中位：" + "；".join(f"{m} " + "/".join(f"{y:.1f}" for y in q.loc[m]["median"]) for m in ("MNE", "eLORETA")))


CFG = [("Colin27\n7 參數\n200 點窗", "r1_baselines_globalrescale.csv"),
       ("Colin27\n7 參數\n峰值窗", "r1_baselines_globalrescale_peak.csv"),
       ("Colin27\n9 參數\n200 點窗", "r1_baselines.csv"),
       ("Colin27\n9 參數\n峰值窗", "r1_baselines_peak.csv"),
       ("個人頭模型\n\n200 點窗", "r1_baselines_indiv.csv"),
       ("個人頭模型\n\n峰值窗", "r1_baselines_indiv_peak.csv")]
PAPER = {"MNE": 27, "dSPM": 19, "eLORETA": 25}   # 論文 Fig 6 讀圖的約略值（README 10.2）


def fig_lmi():
    rows = []
    for lab, fn in CFG:
        d = pd.read_csv(f"{RES}/{fn}")
        fl = d.groupby(["sub", "run"]).floor.first().median()
        for m in ("MNE", "dSPM", "eLORETA"):
            x = d[d.method == m]
            rows.append((lab.replace("\n", " "), fn, m, x.dle.median(), x.sd.median(), x.auc.median(), fl, len(x)))
    t = pd.DataFrame(rows, columns=["config", "file", "method", "dle", "sd", "auc", "floor", "n_session"])
    t.to_csv(f"{OUT}/fig_lmi_baselines.csv", index=False)
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 4.4), gridspec_kw=dict(width_ratios=[3.2, 1.3]))
    xs = np.arange(len(CFG))
    for k, m in enumerate(("MNE", "dSPM", "eLORETA")):
        y = t[t.method == m].dle.values
        bars = a.bar(xs + (k - 1) * 0.27, y, 0.27, color=COL[m], label=m)
        a.bar_label(bars, fmt="%.1f", fontsize=6.5, padding=1)
        a.axhline(PAPER[m], color=COL[m], ls="--", lw=1, label=f"論文 {m} ≈ {PAPER[m]}")
    a.set_xticks(xs)
    a.set_xticklabels([c for c, _ in CFG], fontsize=8)
    a.set_ylabel("DLE 中位數（mm）")
    a.set_title(f"Localize-MI 基線：頭模型 × 時間窗（每格 {t.n_session.iloc[0]} 個 session 的中位數）", fontsize=10)
    a.legend(fontsize=7, ncol=2, loc="upper right")
    a.set_ylim(0, 48)
    # 下限只看頭模型與對齊（同一組真值、同一組源點），跟時間窗無關
    fl = t.groupby("file").floor.first()
    for a_, b_ in (("r1_baselines_globalrescale.csv", "r1_baselines_globalrescale_peak.csv"),
                   ("r1_baselines.csv", "r1_baselines_peak.csv"), ("r1_baselines_indiv.csv", "r1_baselines_indiv_peak.csv")):
        assert abs(fl[a_] - fl[b_]) < 1e-9, "兩種時間窗的下限應該一樣"
    fl3 = {"Colin27\n7 參數": fl["r1_baselines_globalrescale.csv"], "Colin27\n9 參數": fl["r1_baselines.csv"],
           "個人\n頭模型": fl["r1_baselines_indiv.csv"]}
    bars = b.bar(np.arange(3), list(fl3.values()), color="0.6", width=0.6)
    b.bar_label(bars, fmt="%.1f", fontsize=8)
    b.set_xticks(np.arange(3))
    b.set_xticklabels(list(fl3), fontsize=8)
    b.set_ylabel("mm")
    b.set_title("DLE 下限：真值到最近源點\n（session 中位數；跟時間窗無關）", fontsize=10)
    fig.tight_layout()
    fig.savefig(f"{OUT}/fig_lmi_baselines.png")
    plt.close(fig)
    for lab, fn in CFG:
        x = t[t.file == fn]
        summary.append(f"{lab.replace(chr(10), ' ')}：DLE " + "/".join(f"{v:.1f}" for v in x.dle) + "；SD " + "/".join(f"{v:.1f}" for v in x.sd)
                       + "；AUC " + "/".join(f"{v:.2f}" for v in x.auc) + f"；下限 {x.floor.iloc[0]:.1f}")


def fig_training():
    ps = re.compile(r"^step (\d+) ep (\d+) loss ([\d.]+) ([\d.]+)s/step 牆鐘 ([\d.]+) 分 (\d\d-\d\d \d\d:\d\d)(?: ⚠ (\d+))?")
    pe = re.compile(r"^EPOCH (\d+) step (\d+) train ([\d.]+) val_ssvep ([\d.]+) val_sim ([\d.]+) 運算累計 ([\d.]+)h (\d\d-\d\d \d\d:\d\d)")
    st, ep = [], []
    for line in open(f"{EXP}/logs/pretrain.log", encoding="utf-8"):
        if m := ps.match(line):
            st.append((int(m[1]), int(m[2]), float(m[3]), float(m[4]), float(m[5]), m[6], int(m[7] or 0)))
        elif m := pe.match(line):
            ep.append((int(m[1]), int(m[2]), float(m[3]), float(m[4]), float(m[5]), float(m[6]), m[7]))
    t = pd.DataFrame(st, columns=["step", "epoch", "loss", "s_per_step", "wall_min", "time", "slow_steps"])
    e = pd.DataFrame(ep, columns=["epoch", "step", "train", "val_ssvep", "val_sim", "active_h", "time"])
    t.to_csv(f"{OUT}/fig_training_steps.csv", index=False)
    e.to_csv(f"{OUT}/fig_training_epochs.csv", index=False)
    clock = [datetime.strptime("2026-" + s, "%Y-%m-%d %H:%M") for s in t.time]
    now = int(t.step.max())
    fig, (a, b) = plt.subplots(2, 1, figsize=(7.2, 6.4))
    a.plot(t.step, t.loss, color="0.55", lw=1, label="訓練 loss（每 100 步平均）")
    a.plot(e.step, e.val_ssvep, "o-", color="C0", ms=4, label="驗證 loss：SSVEP（每個 epoch）")
    a.plot(e.step, e.val_sim, "s-", color="C1", ms=4, label="驗證 loss：模擬（每個 epoch）")
    a.axvspan(now, 80000, color="0.93", label="還沒跑")
    a.axvline(now, color="C3", ls="--", lw=1)
    a.set_xlim(0, 80000)
    a.set_xlabel("step")
    a.set_ylabel("loss")
    a.set_title(f"預訓練 v2：已跑 {now:,} / 80,000 步（{now / 800:.0f} %），截至 {t.time.iloc[-1]}", fontsize=10)
    a.legend(fontsize=7.5)
    ok = t.slow_steps == 0
    b.scatter([c for c, k in zip(clock, ok) if k], t.wall_min[ok], s=10, color="C0", label="正常")
    b.scatter([c for c, k in zip(clock, ok) if not k], t.wall_min[~ok], s=14, color="C3", label="有一步超過 30 秒（Mac 睡著）")
    b.axhline(t.wall_min[ok].median(), color="C0", ls=":", lw=1)
    b.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d\n%H:%M"))
    b.set_ylabel("每 100 步花的分鐘")
    b.set_title(f"每 100 步的牆鐘時間：醒著時中位 {t.wall_min[ok].median():.1f} 分鐘", fontsize=10)
    b.legend(fontsize=7.5)
    fig.tight_layout()
    fig.savefig(f"{OUT}/fig_training.png")
    plt.close(fig)
    last = t.iloc[-1]
    summary.append(f"訓練：step {now}，{last.time}，最近 {last.s_per_step} 秒/步；epoch 數 {len(e)}；"
                   + "；".join(f"ep{r.epoch} val_ssvep {r.val_ssvep} val_sim {r.val_sim}" for r in e.itertuples()))


# ---------- DEMIST 結果（預訓練與評估跑完才有；檔案不在就跳過） ----------
PAPER_S1 = (8, 10)        # 論文 Fig 2B：DEMIST 各 SNR 的 DLE 中位約 8–10 mm（PLAN 標準 1）
PAPER_LMI = {"dle": 21, "auc": 0.98}   # 論文 Fig 6：DEMIST DLE 約 21 mm、AUC 約 0.98（PLAN 標準 5、7）


def final_name():
    import glob
    f = [p for p in glob.glob(f"{RES}/s1_demist_ep*_step80000.csv")]
    return os.path.basename(f[0])[len("s1_demist_"):-4] if f else None


def fig_s1_demist(name=None):
    """S1：DEMIST（最後存檔）與 MNE、eLORETA 的 DLE 與 AUC，各 SNR 的中位數與四分位距。"""
    name = name or final_name()
    b = pd.read_csv(f"{RES}/s1_baselines.csv")
    d = pd.read_csv(f"{RES}/s1_demist_{name}.csv")
    a = pd.concat([b[b.method.isin(["MNE", "eLORETA"])], d])
    q = a.groupby(["method", "snr"])[["dle", "auc"]].quantile([0.25, 0.5, 0.75]).unstack()
    q.columns = [f"{m}_q{int(p * 100)}" for m, p in q.columns]
    q.reset_index().to_csv(f"{OUT}/fig_s1_demist.csv", index=False)
    snrs = sorted(a.snr.unique())
    fig, (x1, x2) = plt.subplots(1, 2, figsize=(10.4, 3.9), gridspec_kw=dict(width_ratios=[1.5, 1]))
    x1.axhspan(*PAPER_S1, color=COL["DEMIST"], alpha=0.12, label=f"論文 DEMIST（{PAPER_S1[0]}–{PAPER_S1[1]} mm）")
    for m in ("MNE", "eLORETA", "DEMIST"):
        r = q.loc[m]
        for ax, met in ((x1, "dle"), (x2, "auc")):
            ax.plot(r.index, r[f"{met}_q50"], "o-", color=COL[m], ms=4, lw=2 if m == "DEMIST" else 1.2, label=m)
            ax.fill_between(r.index, r[f"{met}_q25"], r[f"{met}_q75"], color=COL[m], alpha=0.15)
        if m == "DEMIST":
            for s, y in r["dle_q50"].items():
                x1.annotate(f"{y:.1f}", (s, y), textcoords="offset points", xytext=(0, 6), ha="center", fontsize=7.5, color=COL[m])
    for ax in (x1, x2):
        ax.set_xscale("log")
        ax.set_xticks(snrs)
        ax.set_xticklabels([f"{s:g}" for s in snrs])
        ax.minorticks_off()
        ax.set_xlabel("SNR（訊號功率 ÷ 雜訊功率）")
    x1.set_ylabel("DLE（mm）")
    x1.set_title(f"定位誤差 DLE（每個 SNR {len(d) // len(snrs)} 筆；線 = 中位數，色帶 = 四分位距）", fontsize=9.5)
    x1.legend(fontsize=7.5)
    x2.set_ylabel("AUC")
    x2.set_title("AUC（越接近 1 越好）", fontsize=9.5)
    fig.suptitle(f"單源模擬 S1：DEMIST（預訓練 {int(re.search(r'_step(\d+)', name)[1]):,} 步）vs 基線", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(f"{OUT}/fig_s1_demist.png")
    plt.close(fig)
    summary.append("S1 DEMIST DLE 中位：" + "/".join(f"{y:.1f}" for y in q.loc["DEMIST"]["dle_q50"])
                   + "；AUC 中位：" + "/".join(f"{y:.2f}" for y in q.loc["DEMIST"]["auc_q50"]))


def fig_learning_curve():
    """學習曲線：每 5 epoch 的存檔在 S1 子集（每 ROI 前 2 點）的 DLE；基線在同一個子集。"""
    import glob
    rows = []
    for f in glob.glob(f"{RES}/s1_demist_ep*_step*_sub2.csv"):
        mt = re.search(r"s1_demist_ep(\d+)_step(\d+)_sub2\.csv$", f)
        d = pd.read_csv(f)
        rows.append((int(mt[2]), int(mt[1]), d.dle.median(), d.dle.quantile(0.25), d.dle.quantile(0.75), d.auc.median(), len(d)))
    t = pd.DataFrame(rows, columns=["step", "epoch", "dle_med", "dle_q25", "dle_q75", "auc_med", "n"]).sort_values("step")
    b = pd.read_csv(f"{RES}/s1_baselines.csv")
    b2 = b[b.rep < 2]                                   # 同一個子集
    bm = b2.groupby("method").dle.median()
    t.to_csv(f"{OUT}/fig_learning_curve.csv", index=False)
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    ax.axhspan(*PAPER_S1, color=COL["DEMIST"], alpha=0.12, label=f"論文 DEMIST（{PAPER_S1[0]}–{PAPER_S1[1]} mm，467,568 步）")
    for m in ("MNE", "eLORETA"):
        ax.axhline(bm[m], color=COL[m], ls="--", lw=1, label=f"{m}（同一子集）{bm[m]:.1f} mm")
    ax.fill_between(t.step, t.dle_q25, t.dle_q75, color=COL["DEMIST"], alpha=0.15)
    ax.plot(t.step, t.dle_med, "o-", color=COL["DEMIST"], lw=2, label="DEMIST（中位數；色帶 = 四分位距）")
    for r in t.itertuples():
        ax.annotate(f"{r.dle_med:.1f}", (r.step, r.dle_med), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=7.5, color=COL["DEMIST"])
    ax.set_xlim(0, 84000)
    ax.set_ylim(0, None)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_xlabel("預訓練步數（作者約 467,568 步，在這張圖右邊很遠的地方）")
    ax.set_ylabel("DLE（mm，7 個 SNR 合併）")
    ax.set_title(f"學習曲線：每 5 個 epoch 的存檔在 S1 子集（每 ROI 前 2 點，{int(t.n.iloc[0])} 筆）", fontsize=10)
    ax.legend(fontsize=7.5, loc="upper right")
    fig.tight_layout()
    fig.savefig(f"{OUT}/fig_learning_curve.png")
    plt.close(fig)
    summary.append("學習曲線 DLE 中位：" + "；".join(f"{r.step} 步 {r.dle_med:.1f}" for r in t.itertuples())
                   + f"；基線同子集 MNE {bm['MNE']:.1f}、eLORETA {bm['eLORETA']:.1f}")


LMI_GROUPS = [("MNE", "MNE"), ("dSPM", "dSPM"), ("eLORETA", "eLORETA"), ("LCMV", "LCMV"), ("zeroshot", "DEMIST\n沒微調"),
              ("ft10", "DEMIST\n微調 10 輪"), ("ft50", "DEMIST\n微調 50 輪"), ("heldout", "DEMIST\n沒看過的人\n（10 輪）")]


def lmi_table(r2_csv=None):
    """每個 session 一列：基線（Colin27、9 參數、200 點窗＝跟 DEMIST 同輸入）＋ DEMIST 各版本。"""
    b = pd.read_csv(f"{RES}/r1_baselines.csv")
    d = pd.read_csv(r2_csv or f"{RES}/r2_demist_lmi.csv")
    fa, fb = d.fold.str[0].eq("A"), d.fold.str[0].eq("B")
    parts = [b.assign(group=b.method),
             d[d.model.eq("DEMIST_zeroshot")].assign(group="zeroshot"),
             d[d.model.eq("DEMIST_ft_ep10") & fa].assign(group="ft10"),
             d[d.model.eq("DEMIST_ft_ep50") & fa].assign(group="ft50"),
             d[(d.model.eq("DEMIST_ft_ep10") & fa & d["sub"].isin(["sub-05", "sub-06", "sub-07"]))
               | (d.model.eq("DEMIST_ft_ep10") & fb)].assign(group="heldout")]
    return pd.concat(parts)[["sub", "run", "group", "dle", "sd", "auc", "floor"]]


def fig_lmi_demist(r2_csv=None):
    t = lmi_table(r2_csv)
    groups = [(g, lab) for g, lab in LMI_GROUPS if (t.group == g).any()]
    med = t.groupby("group")[["dle", "sd", "auc"]].median().loc[[g for g, _ in groups]]
    med.assign(n=t.groupby("group").size()).to_csv(f"{OUT}/fig_lmi_demist.csv")
    fig, axs = plt.subplots(1, 3, figsize=(12, 4.3))
    rng = np.random.default_rng(0)
    for ax, met, title in zip(axs, ("dle", "sd", "auc"), ("DLE（mm，越小越好）", "SD（mm，越小越好）", "AUC（越大越好）")):
        for k, (g, _) in enumerate(groups):
            y = t[t.group == g][met].values
            c = COL.get(g, COL["DEMIST"])
            ax.scatter(k + rng.uniform(-0.18, 0.18, len(y)), y, s=7, color=c, alpha=0.45, lw=0)
            ax.hlines(np.median(y), k - 0.3, k + 0.3, color=c if g in COL else "k", lw=2.2)
            ax.annotate(f"{np.median(y):.2f}" if met == "auc" else f"{np.median(y):.1f}", (k + 0.32, np.median(y)),
                        fontsize=7.5, va="center")
        if met in PAPER_LMI:
            ax.axhline(PAPER_LMI[met], color=COL["DEMIST"], ls="--", lw=1, label=f"論文 DEMIST ≈ {PAPER_LMI[met]}")
            ax.legend(fontsize=7.5, loc="upper left" if met == "dle" else "lower left")
        if met == "dle":
            fl = t.groupby(["sub", "run"]).floor.first().median()
            ax.axhline(fl, color="0.5", ls=":", lw=1)
            ax.annotate(f"下限 {fl:.1f}", (len(groups) - 0.5, fl), fontsize=7, color="0.4", va="bottom", ha="right")
        ax.set_xticks(range(len(groups)))
        ax.set_xlim(-0.6, len(groups) - 0.05)      # 右邊留位置給中位數的數字
        ax.set_xticklabels([lab for _, lab in groups], fontsize=7.5)
        ax.set_title(title, fontsize=10)
    n = int(t[t.group == "MNE"].shape[0])
    fig.suptitle(f"Localize-MI：每點是一個 session（共 {n} 個），橫線是中位數；基線用跟 DEMIST 一樣的輸入（Colin27、200 點窗）", fontsize=10)
    fig.tight_layout()
    fig.savefig(f"{OUT}/fig_lmi_demist.png")
    plt.close(fig)
    summary.append("Localize-MI 中位（DLE/SD/AUC）：" + "；".join(f"{g} {r.dle:.1f}/{r.sd:.1f}/{r.auc:.3f}" for g, r in med.iterrows()))


def fig_memory():
    """訓練程式的記憶體（footprint）：run_guard.sh 約每 10 分鐘記一筆；每個 pid 是一個行程，換 pid = 看守重啟。"""
    t = pd.read_csv(f"{EXP}/logs/footprint.csv").dropna()
    t = t[t.footprint_gb > 0]
    leak = 0.0025                      # GB／步：11-28 15:24→15:27 量到約 2.5 MB／步（README 第 3 節）
    s0, f0 = t.step.iloc[0], t.footprint_gb.iloc[0]
    ram, disk_free = 51.5, 67
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    xs = np.array([s0, 80000])
    ax.plot(xs, f0 + (xs - s0) * leak, "--", color="0.55", lw=1.2, label="不重啟的推算（每步 +2.5 MB）")
    ax.axhline(ram, color="C1", lw=1, ls=":", label=f"記憶體 {ram} GB")
    ax.axhline(ram + disk_free, color="C3", lw=1, ls=":", label=f"記憶體＋磁碟剩餘 ≈ {ram + disk_free:.0f} GB")
    pids = list(dict.fromkeys(t.pid))
    for k, p in enumerate(pids):
        x = t[t.pid == p]
        ax.plot(x.step, x.footprint_gb, "o-", ms=3, lw=1.6, color="C0", label="實測（每段是一個行程）" if k == 0 else None)
    ax.set_xlim(0, 84000)
    ax.set_ylim(0, None)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_xlabel("預訓練步數")
    ax.set_ylabel("footprint（GB）")
    ax.set_title(f"訓練程式佔的記憶體：看守重啟 {len(pids) - 1} 次（{len(t)} 筆紀錄）", fontsize=10)
    ax.legend(fontsize=7.5, loc="upper left")
    fig.tight_layout()
    fig.savefig(f"{OUT}/fig_memory.png")
    plt.close(fig)
    summary.append(f"記憶體：{len(t)} 筆，{len(pids)} 個行程，最高 {t.footprint_gb.max():.0f} GB（重啟後的最高 "
                   f"{t[t.pid != pids[0]].footprint_gb.max() if len(pids) > 1 else float('nan'):.0f} GB）")


def right(xyz):
    """從右邊看、鼻子朝右：橫軸 = x，縱軸 = z。單位 mm。"""
    return xyz[:, 0] * 1000, xyz[:, 2] * 1000


def bottom(xyz):
    """從下面看、鼻子朝上：橫軸 = y（從下面看，左腦在右），縱軸 = x。單位 mm。"""
    return xyz[:, 1] * 1000, xyz[:, 0] * 1000


def draw_map(ax, p, view, truth, title, src=None, note=None):
    """源功率地圖：每個源點一點，顏色 = P ÷ 最大值；P 大的畫在上面。星號 = 真值，× = 峰值。note 寫在圖下方。"""
    src = pos if src is None else src
    p = np.asarray(p, float) / np.max(p)
    o = np.argsort(p)
    h, v = view(src[o])
    sc = ax.scatter(h, v, c=p[o], cmap="YlOrRd", vmin=0, vmax=1, s=2.5, lw=0, rasterized=True)
    th, tv = view(np.atleast_2d(truth))
    ax.scatter(th, tv, marker="*", s=260, c="gold", edgecolors="k", lw=0.8, zorder=4)
    ph, pv = view(src[[int(np.argmax(p))]])
    ax.scatter(ph, pv, marker="x", s=80, c="k", lw=2, zorder=5)
    ax.set_aspect("equal")
    ax.set_axis_off()
    if title:
        ax.set_title(title, fontsize=10, fontweight="bold")
    if note:
        ax.text(0.5, -0.01, note, transform=ax.transAxes, ha="center", va="top", fontsize=8.2)
    return sc


def fig_maps_s1():
    """論文 Fig 4：淺（bankssts L）與深（entorhinal R）的單源，SNR 16 與 1。源功率由 f1_maps.py 算。"""
    z = np.load(f"{RES}/f1_maps.npz")
    rows = [("bankssts L", 16, left, "從左邊看"), ("bankssts L", 1, left, "從左邊看"),
            ("entorhinal R", 16, bottom, "從下面看"), ("entorhinal R", 1, bottom, "從下面看")]
    fig, axs = plt.subplots(4, 3, figsize=(9.6, 10.8))
    out = []
    for i, (roi, snr, view, vname) in enumerate(rows):
        v = int(z[f"s1|{roi}|{snr}|vertex"])
        for j, m in enumerate(("MNE", "eLORETA", "DEMIST")):
            p = z[f"s1|{roi}|{snr}|{m}"]
            dle, sd, _, auc = metrics(p, pos, pos[v])
            out.append((roi, snr, m, v, dle, sd, auc))
            sc = draw_map(axs[i, j], p, view, pos[v], m if i == 0 else None,
                          note=f"DLE {dle:.1f} mm、SD {sd:.1f} mm\nAUC {auc:.2f}")
        axs[i, 0].text(-0.08, 0.5, f"{roi}\nSNR {snr}\n（{vname}）", transform=axs[i, 0].transAxes, ha="right", va="center", fontsize=9)
    pd.DataFrame(out, columns=["roi", "snr", "method", "vertex", "dle", "sd", "auc"]).to_csv(f"{OUT}/fig_maps_s1.csv", index=False)
    fig.subplots_adjust(top=0.93, bottom=0.04, hspace=0.22, wspace=0.04)
    fig.colorbar(sc, ax=axs, shrink=0.35, label="源功率 P（除以最大值）")
    fig.suptitle("單源模擬的源圖（同論文 Fig 4）：星號 = 真值，× = 估計的峰值\n每個 ROI 選 DEMIST 誤差最接近該 ROI 中位數的一點", fontsize=10.5)
    fig.savefig(f"{OUT}/fig_maps_s1.png", bbox_inches="tight")
    plt.close(fig)
    summary.append("Fig 4 源圖：" + "；".join(f"{r} SNR {s} {m} DLE {d:.1f}" for r, s, m, _, d, _, _ in out))


def fig_maps_lmi():
    """論文 Fig 7：sub-01、sub-05 各一個 session（DEMIST 微調 10 輪的 DLE 最接近這個人的中位數）。"""
    z = np.load(f"{RES}/f1_maps.npz")
    src = pos
    cols = [("dSPM", "dSPM"), ("eLORETA", "eLORETA"), ("DEMIST_zeroshot", "DEMIST 沒微調"), ("DEMIST_ft10", "DEMIST 微調 10 輪")]
    fig, axs = plt.subplots(2, 4, figsize=(12, 6.4))
    out = []
    for i, sub in enumerate(("sub-01", "sub-05")):
        truth = z[f"lmi|{sub}|truth"]
        for j, (k, lab) in enumerate(cols):
            p = z[f"lmi|{sub}|{k}"]
            dle, sd, _, auc = metrics(p, src, truth)
            out.append((sub, str(z[f"lmi|{sub}|run"]), k, dle, sd, auc))
            sc = draw_map(axs[i, j], p, top, truth, lab if i == 0 else None, src,
                          note=f"DLE {dle:.1f} mm、SD {sd:.1f} mm\nAUC {auc:.2f}")
        axs[i, 0].text(-0.08, 0.5, f"{sub}\n{z[f'lmi|{sub}|run']}\n{z[f'lmi|{sub}|label']}", transform=axs[i, 0].transAxes,
                       ha="right", va="center", fontsize=9)
    pd.DataFrame(out, columns=["sub", "run", "method", "dle", "sd", "auc"]).to_csv(f"{OUT}/fig_maps_lmi.csv", index=False)
    fig.subplots_adjust(top=0.86, bottom=0.08, hspace=0.3, wspace=0.04)
    fig.colorbar(sc, ax=axs, shrink=0.5, label="源功率 P（除以最大值）")
    fig.suptitle("Localize-MI 的源圖（同論文 Fig 7，從上面看）：星號 = 刺激點，× = 估計的峰值\n"
                 "基線用跟 DEMIST 一樣的輸入（Colin27、200 點窗）；每人選 DEMIST 誤差最接近這個人中位數的 session", fontsize=10)
    fig.savefig(f"{OUT}/fig_maps_lmi.png", bbox_inches="tight")
    plt.close(fig)
    summary.append("Fig 7 源圖：" + "；".join(f"{s} {r} {m} DLE {d:.1f} AUC {a:.2f}" for s, r, m, d, _, a in out))


D1_LAB = {"eLORETA": "eLORETA（同一組 leadfield、W）", "DEMIST_zeroshot": "DEMIST 沒微調", "DEMIST_ftA_ep10": "DEMIST 微調 10 輪（fold A）"}
D1_COL = {"eLORETA": COL["eLORETA"], "DEMIST_zeroshot": "#f4a3a3", "DEMIST_ftA_ep10": COL["DEMIST"]}


def fig_d1():
    """診斷 D1：答案已知的輸入走 Localize-MI 同一條流程。左 = 模擬式正弦（逐窗）；右 = 真背景＋假脈衝、只有背景、真資料（逐 session）。"""
    t = pd.read_csv(f"{RES}/d1_lmi_sanity.csv")
    models = [m for m in D1_LAB if (t.model == m).any()]
    left_g = [("A62", 1.0, "62 通道\nSNR 1"), ("A62", 4.0, "62 通道\nSNR 4"), ("A256", 1.0, "256 通道\nSNR 1"), ("A256", 4.0, "256 通道\nSNR 4")]
    right_g = [("B", "真背景\n＋假脈衝"), ("B0", "只有真背景\n（沒有脈衝）"), ("C", "真資料")]
    med = t.groupby(["cond", "snr", "model"], dropna=False)[["dle", "auc"]].median().reset_index()
    med.to_csv(f"{OUT}/fig_d1.csv", index=False)
    fig, axs = plt.subplots(2, 2, figsize=(11, 6.6), gridspec_kw=dict(width_ratios=[4, 3]))
    w = 0.8 / len(models)
    for row, met, ylab in ((0, "dle", "DLE 中位（mm）"), (1, "auc", "AUC 中位")):
        for col, groups in ((0, left_g), (1, right_g)):
            ax = axs[row, col]
            for k, mdl in enumerate(models):
                ys = []
                for g in groups:
                    q = t[(t.cond == g[0]) & (t.model == mdl)]
                    if len(g) == 3:
                        q = q[q.snr == g[1]]
                    ys.append(q[met].median())
                xs = np.arange(len(groups)) + (k - (len(models) - 1) / 2) * w
                ax.bar(xs, ys, w * 0.92, color=D1_COL[mdl], label=D1_LAB[mdl])
                for x_, y_ in zip(xs, ys):
                    ax.annotate(f"{y_:.2f}" if met == "auc" else f"{y_:.0f}", (x_, y_), textcoords="offset points", xytext=(0, 2),
                                ha="center", fontsize=6.8)
            ax.set_xticks(range(len(groups)))
            ax.set_xticklabels([g[-1] for g in groups], fontsize=8)
            ax.set_ylabel(ylab)
            if met == "auc":
                ax.axhline(0.5, color="0.5", ls=":", lw=1)
                ax.set_ylim(0, 1.05)
            else:
                ax.set_ylim(0, ax.get_ylim()[1] * 1.3)
        axs[0, 0].set_title("A：S1 式模擬（10 Hz 正弦、白雜訊），源點 = 刺激點；每窗算", fontsize=9.5)
        axs[0, 1].set_title("B：Localize-MI 的時間結構（−190 到 +10 ms）；每 session 算", fontsize=9.5)
    axs[0, 0].legend(fontsize=7.5, loc="upper right", ncol=1)
    fig.suptitle("診斷 D1：自己造答案已知的輸入，走 DEMIST 在 Localize-MI 的同一條流程（虛線 = AUC 0.5，亂猜）", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(f"{OUT}/fig_d1.png")
    plt.close(fig)
    summary.append("D1：" + "；".join(f"{r.cond} {'' if np.isnan(r.snr) else r.snr} {r.model} DLE {r.dle:.1f} AUC {r.auc:.2f}"
                                      for r in med.itertuples()))


def fig_d1b():
    """診斷 D1b：eLORETA 的四條評估路徑（真資料、真背景＋假脈衝），對照 DEMIST 先平均。"""
    b = pd.read_csv(f"{RES}/d1b_paths.csv")
    r3 = pd.read_csv(f"{RES}/r3_variants.csv")
    r1 = pd.read_csv(f"{RES}/r1_baselines.csv")
    rows = []
    for cond, lab in (("C", "真資料"), ("B", "真背景＋假脈衝")):
        for path, plab in (("P1", "eLORETA\n每 trial 算功率"), ("P2", "eLORETA\n先平均"), ("P3", "eLORETA\n先平均＋\n丟壞通道")):
            q = b[(b.cond == cond) & (b.model == "eLORETA") & (b.path == path)]
            rows.append((lab, plab, COL["eLORETA"], q.dle.median(), q.auc.median()))
        if cond == "C":
            q = r1[r1.method == "eLORETA"]
            rows.append((lab, "eLORETA\n＋白化\n（= r1）", COL["eLORETA"], q.dle.median(), q.auc.median()))
            for mdl, plab, c in (("DEMIST_zeroshot", "DEMIST 先平均\n沒微調", "#f4a3a3"), ("DEMIST_ft_ep10", "DEMIST 先平均\n微調 10 輪", COL["DEMIST"])):
                q = r3[(r3.model == mdl) & (r3["agg"] == "evoked") & r3.fold.astype(str).str.startswith(("A", "n"))]
                rows.append((lab, plab, c, q.dle.median(), q.auc.median()))
        else:
            for mdl, plab, c in (("DEMIST_zeroshot", "DEMIST 先平均\n沒微調", "#f4a3a3"), ("DEMIST_ftA_ep10", "DEMIST 先平均\n微調 10 輪", COL["DEMIST"])):
                q = b[(b.cond == "B") & (b.model == mdl)]
                rows.append((lab, plab, c, q.dle.median(), q.auc.median()))
    t = pd.DataFrame(rows, columns=["cond", "path", "color", "dle", "auc"])
    t.drop(columns="color").to_csv(f"{OUT}/fig_d1b.csv", index=False)
    fig, axs = plt.subplots(2, 2, figsize=(11.5, 6.4), gridspec_kw=dict(width_ratios=[6, 5]))
    for col, cond in enumerate(("真資料", "真背景＋假脈衝")):
        q = t[t.cond == cond].reset_index(drop=True)
        for row, met, ylab in ((0, "dle", "DLE 中位（mm）"), (1, "auc", "AUC 中位")):
            ax = axs[row, col]
            ax.bar(range(len(q)), q[met], color=q.color, width=0.7)
            for k, y in enumerate(q[met]):
                ax.annotate(f"{y:.2f}" if met == "auc" else f"{y:.0f}", (k, y), textcoords="offset points", xytext=(0, 2), ha="center", fontsize=7.5)
            ax.set_xticks(range(len(q)))
            ax.set_xticklabels(q.path, fontsize=7.3)
            ax.set_ylabel(ylab)
            if met == "auc":
                ax.axhline(0.5, color="0.5", ls=":", lw=1)
                ax.set_ylim(0, 1.08)
            else:
                ax.set_ylim(0, 105)
        axs[0, col].set_title(f"{cond}（{'61 場' if cond == '真資料' else '61 場，每場 20 個 trial'}）", fontsize=10)
    fig.suptitle("診斷 D1b：基線成功靠「先平均 trial」；先平均之後，DEMIST 還是找不到刺激點（虛線 = AUC 0.5）", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(f"{OUT}/fig_d1b.png")
    plt.close(fig)
    summary.append("D1b：" + "；".join(f"{r.cond} {r.path.replace(chr(10), '')} DLE {r.dle:.1f} AUC {r.auc:.2f}" for r in t.itertuples()))


def fig_d2():
    """診斷 D2：DEMIST 訓練目標的最佳解（公式解）在 S1 的 DLE，三種 leadfield 單位讀法；對照 DEMIST 與標準 eLORETA。"""
    o = pd.read_csv(f"{RES}/d2_optimum_s1.csv")
    b = pd.read_csv(f"{RES}/s1_baselines.csv")
    d = pd.read_csv(f"{RES}/s1_demist_{final_name()}.csv")
    med = o.groupby(["lam", "snr"]).dle.median().unstack(0)
    med["DEMIST（80,000 步）"] = d.groupby("snr").dle.median()
    med["eLORETA（標準）"] = b[b.method == "eLORETA"].groupby("snr").dle.median()
    med.to_csv(f"{OUT}/fig_d2.csv")
    sty = {"我們": ("C3", "--", "o", "訓練目標的最佳解：我們的單位（λ = 0.0012）"),
           "FieldTrip mm（×53）": ("C9", "--", "s", "最佳解：FieldTrip mm 讀法（λ 大 53 倍）"),
           "SI（≈0）": ("0.5", "--", "^", "最佳解：SI 讀法（λ ≈ 0）"),
           "DEMIST（80,000 步）": ("C3", "-", "o", "DEMIST 實際（80,000 步）"),
           "eLORETA（標準）": (COL["eLORETA"], "-", "o", "eLORETA（標準，λ = 0.05）")}
    fig, ax = plt.subplots(figsize=(9.6, 4.0))
    ax.axhspan(*PAPER_S1, color=COL["DEMIST"], alpha=0.12, label=f"論文 DEMIST（{PAPER_S1[0]}–{PAPER_S1[1]} mm）")
    for k, (c, ls, mk, lab) in sty.items():
        ax.plot(med.index, med[k], ls=ls, marker=mk, color=c, ms=4, lw=2 if k.startswith("DEMIST") else 1.3, label=lab)
    ax.set_xscale("log")
    ax.set_xticks(med.index)
    ax.set_xticklabels([f"{s:g}" for s in med.index])
    ax.minorticks_off()
    ax.set_xlabel("SNR（訊號功率 ÷ 雜訊功率）")
    ax.set_ylabel("DLE 中位（mm）")
    ax.set_ylim(-3, 118)
    ax.set_title("診斷 D2：DEMIST 的訓練目標「解到最好」時，在 S1 定位得多準（4,732 筆）", fontsize=10)
    ax.legend(fontsize=7.6, loc="upper left", bbox_to_anchor=(1.01, 1.0))
    fig.tight_layout()
    fig.savefig(f"{OUT}/fig_d2.png")
    plt.close(fig)
    summary.append("D2 S1 DLE 中位：\n" + med.round(1).to_string())


def copy_stats_figs():
    """stats.py 畫的 Fig 3、Fig 5 原樣放進說明書。"""
    import shutil
    for f in ("fig_s1_roi.png", "fig_s2.png"):
        if os.path.exists(f"{RES}/{f}"):
            shutil.copy(f"{RES}/{f}", f"{OUT}/{f}")


if __name__ == "__main__":
    fig_head()
    fig_leadfield()
    r = fig_suspect()
    fig_snr(r)
    fig_s1()
    fig_lmi()
    fig_training()
    if os.path.exists(f"{EXP}/logs/footprint.csv"):
        fig_memory()
    if final_name():
        fig_s1_demist()
        fig_learning_curve()
    if os.path.exists(f"{RES}/r2_demist_lmi.csv"):
        fig_lmi_demist()
    if os.path.exists(f"{RES}/f1_maps.npz"):
        fig_maps_s1()
        fig_maps_lmi()
    if os.path.exists(f"{RES}/d1_lmi_sanity.csv"):
        fig_d1()
    if os.path.exists(f"{RES}/d1b_paths.csv"):
        fig_d1b()
    if os.path.exists(f"{RES}/d2_optimum_s1.csv"):
        fig_d2()
    copy_stats_figs()
    print("\n".join(summary))
    print("輸出：", OUT)
