"""統計與圖：判定 PLAN.md 標準 1–8。

S1：每個 SNR 配對 Wilcoxon（同一筆模擬，每個 SNR 676 筆），兩個單尾方向分開做 Holm（跨 7 個 SNR），同論文。
R：單位 = session；配對 Wilcoxon 雙尾，Holm 跨 3 個基線。另報 7 人平均的配對檢定（n = 7）當穩健性。
   主要 = fold A 微調第 10 個 epoch（論文正文）；另報第 50 個 epoch（finetune.yaml）。
SD 欄 = P² 權重（作者評估程式）；SD_P 欄 = P 權重（論文 Table 1 字面）。
用法：stats.py <s1_demist.csv> [r2_demist_lmi.csv]
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import wilcoxon  # noqa: E402
from statsmodels.stats.multitest import multipletests  # noqa: E402

from common import RES  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "Heiti TC", "PingFang TC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

out = []


def holm(p):
    return multipletests(p, method="holm")[1]


def s1(demist_csv, base_csv, tag):
    d = pd.concat([pd.read_csv(base_csv), pd.read_csv(demist_csv)])
    w = d.pivot_table(index=["roi", "rep", "snr"], columns="method", values="dle").dropna()
    snrs = sorted(w.index.get_level_values("snr").unique())
    med = d.groupby(["method", "snr"]).dle.median().unstack(0)
    out.append(f"\n## S1 {tag}：DLE 中位（mm）\n" + med.round(1).to_markdown())
    res = {}
    for base in ("eLORETA", "MNE"):
        p_lo, p_hi = [], []
        for s in snrs:
            x = w.xs(s, level="snr")
            p_lo.append(wilcoxon(x["DEMIST"], x[base], alternative="less").pvalue)
            p_hi.append(wilcoxon(x["DEMIST"], x[base], alternative="greater").pvalue)
        res[base] = (holm(p_lo), holm(p_hi))
        out.append(f"\nDEMIST vs {base}（Holm）：DEMIST 較低 p = " + ", ".join(f"{s:g}:{p:.2g}" for s, p in zip(snrs, res[base][0]))
                   + "；DEMIST 較高 p = " + ", ".join(f"{s:g}:{p:.2g}" for s, p in zip(snrs, res[base][1])))
    dm = med["DEMIST"]
    c1 = bool(((dm >= 3) & (dm <= 15)).all() and (dm.max() - dm.min()) <= 5)
    c2 = all(res["eLORETA"][0][i] < 0.05 for i, s in enumerate(snrs) if s <= 4)
    c3 = all(res["eLORETA"][1][i] < 0.05 for i, s in enumerate(snrs) if s >= 8)
    c4 = all(p < 0.05 for p in res["MNE"][0])
    out.append(f"\n標準 1（中位 8–10 ± 5 mm 且持平 ≤ 5 mm 範圍）：{'成立' if c1 else '不成立'}（{dm.min():.1f}–{dm.max():.1f} mm）"
               f"\n標準 2（≤ 4 時 DEMIST < eLORETA）：{'成立' if c2 else '不成立'}"
               f"\n標準 3（8、16 時 eLORETA < DEMIST）：{'成立' if c3 else '不成立'}"
               f"\n標準 4（每個 SNR DEMIST < MNE）：{'成立' if c4 else '不成立'}")
    fig, ax = plt.subplots(figsize=(6, 4))
    for mth in ("MNE", "eLORETA", "DEMIST"):
        g = d[d.method == mth].groupby("snr").dle
        q = g.quantile([0.25, 0.5, 0.75]).unstack()
        ax.plot(q.index, q[0.5], "o-", label=mth)
        ax.fill_between(q.index, q[0.25], q[0.75], alpha=0.2)
    ax.set_xscale("log"); ax.set_xticks(snrs); ax.set_xticklabels([f"{s:g}" for s in snrs])
    ax.set_xlabel("SNR（線性功率比）" if tag == "linear" else "SNR (dB)"); ax.set_ylabel("DLE (mm)")
    ax.set_title(f"單源模擬 DLE 中位數與四分位距（{tag}）"); ax.legend()
    fig.tight_layout(); fig.savefig(f"{RES}/fig_s1_{tag}.png", dpi=150); plt.close(fig)


def s1_roi(demist_csv, base_csv):
    """論文 Fig 3（§3.1）：每個 ROI 把 7 個 SNR 合併（10 點 × 7 = 70 對；2 個 ROI 是 8 × 7），DEMIST vs eLORETA，
    單尾配對 Wilcoxon 兩個方向，各自 Holm（跨 68 個 ROI）。論文：DEMIST 勝 29、eLORETA 勝 18、無差 21。
    深度 = 這個 ROI 抽到的源點到最近電極的距離，取最小（論文 Fig 3 的定義：minimum distance from each ROI's
    sampled sources to the nearest scalp electrode）；另存每個源點各自最近距離的平均（depth_mean_mm）。
    11-28 加：使用者要求論文每一步都對得上；這一步只用 S1 已有的資料，不用多跑模型。"""
    from common import ASSETS, load_head
    d = pd.concat([pd.read_csv(base_csv), pd.read_csv(demist_csv)])
    w = d.pivot_table(index=["roi", "rep", "snr"], columns="method", values="dle").dropna(subset=["DEMIST", "eLORETA"])
    pos = np.load(f"{ASSETS}/source_pos.npy").astype(float)
    sen = np.load(f"{ASSETS}/sensor62.npy").astype(float)
    vert = d.drop_duplicates(["roi", "rep"]).set_index(["roi", "rep"]).vertex
    head = load_head()
    names = head["roi_names"]
    rows = []
    for r, x in w.groupby(level="roi"):
        vs = vert.loc[r].values.astype(int)
        dmin = np.linalg.norm(pos[vs][:, None] - sen[None], axis=2).min(1) * 1000   # 每個源點到最近電極
        ps = []
        for alt in ("less", "greater"):          # less：DEMIST 較低（較好）；greater：eLORETA 較低
            try:
                ps.append(wilcoxon(x["DEMIST"], x["eLORETA"], alternative=alt).pvalue)
            except ValueError:                   # 差全部是 0
                ps.append(1.0)
        nm = names[int(r) - 1] if len(names) == 68 else str(r)
        rows.append((int(r), nm, len(x), dmin.min(), dmin.mean(), x["DEMIST"].mean(), x["eLORETA"].mean(), *ps))
    t = pd.DataFrame(rows, columns=["roi", "name", "n_pairs", "depth_mm", "depth_mean_mm", "dle_demist", "dle_eloreta",
                                    "p_demist_better", "p_eloreta_better"])
    t["p_demist_better_holm"] = holm(t.p_demist_better)
    t["p_eloreta_better_holm"] = holm(t.p_eloreta_better)
    t["winner"] = np.where(t.p_demist_better_holm < 0.05, "DEMIST", np.where(t.p_eloreta_better_holm < 0.05, "eLORETA", "無差"))
    t = t.sort_values("depth_mm").reset_index(drop=True)
    t.to_csv(f"{RES}/s1_roi.csv", index=False)
    c = t.winner.value_counts()
    md = t.groupby("winner").depth_mm.median()
    out.append(f"\n## S1 各 ROI（論文 Fig 3）：DEMIST 顯著較好 {c.get('DEMIST', 0)} 個、eLORETA 顯著較好 {c.get('eLORETA', 0)} 個、"
               f"無差 {c.get('無差', 0)} 個（論文 29／18／21）\n深度中位（mm）：" + "、".join(f"{k} {v:.1f}" for k, v in md.items())
               + f"\n每個 ROI 的配對數：{t.n_pairs.min()}–{t.n_pairs.max()}；細節 results/s1_roi.csv")
    fig, ax = plt.subplots(figsize=(6.2, 11))
    y = np.arange(len(t))[::-1]                  # 淺的在上、深的在下（同論文）
    for m, col, key in (("eLORETA", "C2", "dle_eloreta"), ("DEMIST", "C3", "dle_demist")):
        win = t.winner.eq(m).values
        ax.scatter(t[key][win], y[win], color=col, s=28, label=f"{m}（顯著較好）")
        ax.scatter(t[key][~win], y[~win], facecolors="none", edgecolors=col, alpha=0.5, s=24, label=f"{m}（沒有顯著較好）")
    ax.set_yticks(y)
    ax.set_yticklabels([f"{n}（{dd:.0f}）" for n, dd in zip(t.name, t.depth_mm)], fontsize=6)
    ax.set_xlabel("DLE 平均（mm，7 個 SNR 合併）")
    ax.set_title(f"各 ROI 的 DLE（由淺到深；括號是深度 mm）\nDEMIST 勝 {c.get('DEMIST', 0)}、eLORETA 勝 {c.get('eLORETA', 0)}、"
                 f"無差 {c.get('無差', 0)}（論文 29／18／21）", fontsize=9.5)
    ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.05), ncol=2)
    fig.tight_layout(); fig.savefig(f"{RES}/fig_s1_roi.png", dpi=150, bbox_inches="tight"); plt.close(fig)


TOPOS = ["近淺", "遠淺", "遠跨深度", "近深", "遠深"]   # 同 a3_dual.py


def s2(demist_csv, base_csv):
    """論文 Fig 5（§3.2）：雙源 5 種組合 × 7 個 SNR = 35 格。每格配對（100 對）單尾 Wilcoxon 兩個方向，
    每個組合內跨 7 個 SNR 做 Holm（兩個方向各自校正）。數「DEMIST 顯著較好」與「基線顯著較好」的格數。
    論文：SD：DEMIST 比 eLORETA 低 28/35、比 MNE 低 33/35；AUC：DEMIST 比 MNE 高 33/35、
    eLORETA 比 DEMIST 高 17/35、DEMIST 比 eLORETA 高 15/35、平手 3。11-28 加。"""
    d = pd.concat([pd.read_csv(base_csv), pd.read_csv(demist_csv)])
    rows = []
    for met, better in (("sd", "less"), ("auc", "greater")):         # SD 小比較好；AUC 大比較好
        worse = "greater" if better == "less" else "less"
        w = d.pivot_table(index=["topo", "pair", "snr"], columns="method", values=met).dropna()
        for base in ("MNE", "eLORETA"):
            for k in range(len(TOPOS)):
                x = w.xs(k, level="topo")
                snrs = sorted(x.index.get_level_values("snr").unique())
                pd_, pb_ = [], []
                for s in snrs:
                    y = x.xs(s, level="snr")
                    pd_.append(wilcoxon(y["DEMIST"], y[base], alternative=better).pvalue)
                    pb_.append(wilcoxon(y["DEMIST"], y[base], alternative=worse).pvalue)
                for s, p1, p2, h1, h2 in zip(snrs, pd_, pb_, holm(pd_), holm(pb_)):
                    rows.append((met, base, TOPOS[k], s, p1, p2, h1, h2))
    t = pd.DataFrame(rows, columns=["metric", "baseline", "topo", "snr", "p_demist_better", "p_base_better",
                                    "p_demist_better_holm", "p_base_better_holm"])
    t["winner"] = np.where(t.p_demist_better_holm < 0.05, "DEMIST", np.where(t.p_base_better_holm < 0.05, "基線", "無差"))
    t.to_csv(f"{RES}/s2_tests.csv", index=False)
    cnt = t.groupby(["metric", "baseline"]).winner.value_counts().unstack(fill_value=0)
    paper = {("sd", "eLORETA"): "28／?／?", ("sd", "MNE"): "33／?／?", ("auc", "MNE"): "33／?／?", ("auc", "eLORETA"): "15／17／3"}
    lines = [f"{m.upper()} vs {b}：DEMIST 較好 {r.get('DEMIST', 0)}、{b} 較好 {r.get('基線', 0)}、無差 {r.get('無差', 0)}"
             f"（論文 DEMIST／基線／無差 = {paper[(m, b)]}）" for (m, b), r in cnt.iterrows()]
    med = d.groupby(["method", "topo"])[["sd", "auc"]].median().unstack(0).round(3)
    med.index = [TOPOS[int(i)] for i in med.index]
    out.append("\n## 雙源（論文 Fig 5）：35 格（5 種組合 × 7 個 SNR）中顯著較好的格數\n" + "\n".join(lines)
               + "\n\n各組合的中位（7 個 SNR 合併）\n" + med.to_markdown())
    fig, axs = plt.subplots(2, len(TOPOS), figsize=(15, 6), sharey="row")
    for j, name in enumerate(TOPOS):
        for i, met in enumerate(("sd", "auc")):
            ax = axs[i, j]
            for mth, col in (("MNE", "C0"), ("eLORETA", "C2"), ("DEMIST", "C3")):
                g = d[(d.method == mth) & (d.topo == j)].groupby("snr")[met]
                mu, se = g.mean(), g.std() / np.sqrt(g.count())
                ax.plot(mu.index, mu, "o-", color=col, ms=3, label=mth)
                ax.fill_between(mu.index, mu - 1.96 * se, mu + 1.96 * se, color=col, alpha=0.2)
            ax.set_xscale("log"); ax.minorticks_off()
            ax.set_xticks(sorted(d.snr.unique())); ax.set_xticklabels([f"{s:g}" for s in sorted(d.snr.unique())], fontsize=7)
            if i == 0:
                ax.set_title(name, fontsize=10)
            if j == 0:
                ax.set_ylabel({"sd": "SD (mm)", "auc": "AUC"}[met])
            if i == 1:
                ax.set_xlabel("SNR（線性）")
    axs[0, 0].legend(fontsize=7)
    fig.suptitle("雙源模擬（同論文 Fig 5）：平均 ± 95 % 信賴區間，每點 100 對", fontsize=11)
    fig.tight_layout(); fig.savefig(f"{RES}/fig_s2.png", dpi=150); plt.close(fig)


def real(r2_csv, ep_main=10, ep_alt=50):
    """主要：fold A 微調 ep_main（論文正文 10）後評估 7 人。另報 ep_alt（finetune.yaml 50）與沒看過的人。"""
    b = pd.read_csv(f"{RES}/r1_baselines.csv")
    d = pd.read_csv(r2_csv)
    d["method"] = d["model"] + np.where(d["fold"].eq("none"), "", "_" + d["fold"].str[0])
    ft = d[d.method == f"DEMIST_ft_ep{ep_main}_A"].assign(method="DEMIST")
    alt = d[d.method == f"DEMIST_ft_ep{ep_alt}_A"].assign(method=f"DEMIST_ep{ep_alt}")
    zs = d[d.method == "DEMIST_zeroshot"].assign(method="DEMIST_zeroshot")
    # 沒看過的：fold A 的 sub-05–07 + fold B 的 sub-01–04（同一個 epoch）
    ho = pd.concat([d[(d.method == f"DEMIST_ft_ep{ep_main}_A") & d["sub"].isin(["sub-05", "sub-06", "sub-07"])],
                    d[d.method == f"DEMIST_ft_ep{ep_main}_B"]]).assign(method="DEMIST_heldout")
    allm = pd.concat([b, ft, alt, zs, ho])
    out.append("\n## Localize-MI：每 session 中位（mm／AUC；SD 權重 P²，SD_P 權重 P）\n"
               + allm.groupby("method")[["dle", "sd", "sd_p", "auc"]].median().round(3).to_markdown())
    out.append(f"\n真值到最近 Colin27 源點的距離（DLE 下限）：中位 {b.groupby(['sub', 'run']).floor.first().median():.1f} mm")
    key = ["sub", "run"]

    def compare(tab, dems, title, bases=("MNE", "dSPM", "eLORETA")):
        """DEMIST 各版本 vs 基線，配對 Wilcoxon 雙尾、Holm 跨這幾個基線；另報 7 人平均（n = 7）。"""
        res = {}
        for dem in dems:
            if not (tab.method == dem).any():
                continue
            lines = []
            for met in ("dle", "sd", "auc"):
                ps, ps1, meds, base_names = [], [], [], list(bases)
                for bn in base_names:
                    m = tab[tab.method == dem].merge(tab[tab.method == bn], on=key, suffixes=("_d", "_b"))
                    m = m.dropna(subset=[f"{met}_d", f"{met}_b"])   # LCMV 可能有失敗的 session（NaN）
                    ps.append(wilcoxon(m[f"{met}_d"], m[f"{met}_b"]).pvalue)
                    sm = m.groupby("sub")[[f"{met}_d", f"{met}_b"]].mean()
                    ps1.append(wilcoxon(sm[f"{met}_d"], sm[f"{met}_b"]).pvalue)
                    meds.append((m[f"{met}_d"] - m[f"{met}_b"]).median())
                ph, ph1 = holm(ps), holm(ps1)
                lines.append(f"{met}: " + "；".join(f"vs {bn} 差中位 {md:+.3g}，session p {p:.2g}，7 人 p {p1:.2g}"
                                                    for bn, md, p, p1 in zip(base_names, meds, ph, ph1)))
                res[(dem, met)] = (meds, ph)
            out.append(f"\n### {title}：{dem}（配對 Wilcoxon 雙尾、Holm）\n" + "\n".join(lines))
        return res

    # 主要（判定標準 5–8）：同一種輸入 = Colin27、200 點窗、同一組電極、同一個真值
    verdict = compare(allm, ("DEMIST", f"DEMIST_ep{ep_alt}", "DEMIST_heldout", "DEMIST_zeroshot"), "同輸入基線")
    # 加 LCMV（11-28 使用者要求；論文 Fig 6 有 LCMV）：Holm 跨 4 個基線，比較接近論文「跨所有基線」校正。
    # 標準 5–7 仍照 PLAN.md 用 3 個基線判定（事先定好的）。
    if (allm.method == "LCMV").any():
        compare(allm, ("DEMIST", f"DEMIST_ep{ep_alt}"), "同輸入基線＋LCMV（Holm 跨 4 個）",
                bases=("MNE", "dSPM", "eLORETA", "LCMV"))
        sw = f"{RES}/r1_lcmv_sweep.csv"
        if os.path.exists(sw):
            s = pd.read_csv(sw).groupby("reg")[["dle", "sd", "auc"]].median()
            out.append("\n### LCMV 20 種 reg 的 session 中位（論文：多試 20 種正則化，確認 LCMV 沒有調得不好）\n"
                       + s.round(3).to_markdown()
                       + f"\n20 種裡最好的 DLE 中位 {s.dle.min():.1f} mm（reg {s.dle.idxmin():.2g}）；"
                         f"主要用的 reg 0.05：{allm[allm.method == 'LCMV'].dle.median():.1f} mm")
    # 次要：論文式基線 = 資料集附的個人 forward（論文的 DLE 數字最接近這種），兩種時間窗
    for fn, title in (("r1_baselines_indiv.csv", "論文式基線（個人頭模型、200 點窗）"),
                      ("r1_baselines_indiv_peak.csv", "論文式基線（個人頭模型、峰值 ±2 ms）")):
        try:
            pb = pd.read_csv(f"{RES}/{fn}")
        except FileNotFoundError:
            continue
        out.append(f"\n## 次要：{title} 每 session 中位\n"
                   + pb.groupby("method")[["dle", "sd", "sd_p", "auc"]].median().round(3).to_markdown()
                   + f"\n個人頭模型的 DLE 下限：中位 {pb.groupby(key).floor.first().median():.1f} mm")
        compare(pd.concat([pb, ft, alt]), ("DEMIST", f"DEMIST_ep{ep_alt}"), title)
        if (pb.method == "LCMV").any():
            compare(pd.concat([pb, ft, alt]), ("DEMIST",), title + "＋LCMV（Holm 跨 4 個）",
                    bases=("MNE", "dSPM", "eLORETA", "LCMV"))
    md = allm[allm.method == "DEMIST"].dle.median()
    meds, ph = verdict[("DEMIST", "dle")]
    c5 = 16 <= md <= 26 and all(p >= 0.05 for p in ph)
    meds, ph = verdict[("DEMIST", "sd")]
    c6 = all(m < 0 and p < 0.05 for m, p in zip(meds, ph))
    meds, ph = verdict[("DEMIST", "auc")]
    c7 = all(m > 0 and p < 0.05 for m, p in zip(meds, ph))
    zsm = allm[allm.method == "DEMIST_zeroshot"].dle.median()
    c8 = zsm > allm[allm.method == "MNE"].dle.median() and zsm > allm[allm.method == "eLORETA"].dle.median()
    out.append(f"\n標準 5（DLE 中位 21 ± 5 且跟基線無顯著差）：{'成立' if c5 else '不成立'}（{md:.1f} mm）"
               f"\n標準 6（SD 顯著低於三個基線）：{'成立' if c6 else '不成立'}"
               f"\n標準 7（AUC 顯著高於三個基線）：{'成立' if c7 else '不成立'}"
               f"\n標準 8（zero-shot DLE 比 MNE、eLORETA 差）：{'成立' if c8 else '不成立'}（{zsm:.1f} mm）")
    fig, axs = plt.subplots(1, 3, figsize=(12, 4))
    order = [o for o in ["MNE", "dSPM", "eLORETA", "LCMV", "DEMIST_zeroshot", "DEMIST", f"DEMIST_ep{ep_alt}", "DEMIST_heldout"]
             if (allm.method == o).any()]
    for ax, met in zip(axs, ("dle", "sd", "auc")):
        ax.boxplot([allm[allm.method == o][met].dropna() for o in order])
        ax.set_xticks(range(1, len(order) + 1)); ax.set_xticklabels(order, rotation=35, ha="right", fontsize=8)
        ax.set_title({"dle": "DLE (mm)", "sd": "SD (mm)", "auc": "AUC"}[met])
    fig.suptitle("Localize-MI（每點一個 session，n = 61）")
    fig.tight_layout(); fig.savefig(f"{RES}/fig_lmi.png", dpi=150); plt.close(fig)


def variants():
    """STEPS.md 的 C2（zero-shot 輸入要不要平均參考）與 C7（session 源功率三種算法）。11-28 加。"""
    b = pd.read_csv(f"{RES}/r1_baselines.csv")
    f2, f3 = f"{RES}/r2_demist_lmi_noref.csv", f"{RES}/r3_variants.csv"
    if os.path.exists(f2) and os.path.exists(f"{RES}/r2_demist_lmi.csv"):
        zr = pd.read_csv(f"{RES}/r2_demist_lmi.csv")
        zn = pd.read_csv(f2)
        m = zr[zr.model == "DEMIST_zeroshot"].merge(zn[zn.model == "DEMIST_zeroshot"], on=["sub", "run"], suffixes=("_ref", "_noref"))
        lines = [f"{met}：平均參考 {m[f'{met}_ref'].median():.3g}、不重新參考 {m[f'{met}_noref'].median():.3g}"
                 f"（配對 Wilcoxon p {wilcoxon(m[f'{met}_ref'], m[f'{met}_noref']).pvalue:.2g}，n = {len(m)}）" for met in ("dle", "sd", "auc")]
        out.append("\n## 對照 C2：zero-shot 的輸入要不要平均參考（論文有、作者程式沒有）\n" + "\n".join(lines))
    if os.path.exists(f3):
        v = pd.read_csv(f3)
        v["method"] = v["model"] + np.where(v["fold"].eq("none"), "", "_" + v["fold"].str[0])
        out.append("\n## 對照 C7：session 源功率的三種算法（每 session 中位）\n"
                   + v.groupby(["method", "agg"])[["dle", "sd", "auc"]].median().round(3).to_markdown())
        lines = []
        for agg in ("trialpow", "meanJ", "evoked"):
            x = v[(v.method == "DEMIST_ft_ep10_A") & (v.agg == agg)]
            if x.empty:
                continue
            for met in ("dle", "sd", "auc"):
                ps, ds = [], []
                for bn in ("MNE", "dSPM", "eLORETA"):
                    mm = x.merge(b[b.method == bn], on=["sub", "run"], suffixes=("_d", "_b"))
                    ps.append(wilcoxon(mm[f"{met}_d"], mm[f"{met}_b"]).pvalue)
                    ds.append((mm[f"{met}_d"] - mm[f"{met}_b"]).median())
                lines.append(f"{agg} {met}：" + "；".join(f"vs {bn} 差中位 {dd:+.3g}，p {p:.2g}"
                                                         for bn, dd, p in zip(("MNE", "dSPM", "eLORETA"), ds, holm(ps))))
        if lines:
            out.append("\n### 微調 10 epoch（fold A）在三種算法下 vs 同輸入基線（配對 Wilcoxon 雙尾、Holm 跨 3 個）\n" + "\n".join(lines))


if __name__ == "__main__":
    s1(sys.argv[1], f"{RES}/s1_baselines.csv", "linear")
    s1_roi(sys.argv[1], f"{RES}/s1_baselines.csv")
    s2_csv = sys.argv[1].replace("s1_demist_", "s2_demist_")
    if s2_csv != sys.argv[1] and os.path.exists(s2_csv):
        s2(s2_csv, f"{RES}/s2_baselines.csv")
    dB = sys.argv[1].replace(".csv", "_dB.csv")
    try:
        s1(dB, f"{RES}/s1_baselines_dB.csv", "dB")
    except FileNotFoundError:
        pass
    if len(sys.argv) > 2:
        real(sys.argv[2])
        variants()
    txt = "\n".join(out)
    print(txt)
    open(f"{RES}/stats_summary.md", "w").write(txt + "\n")
