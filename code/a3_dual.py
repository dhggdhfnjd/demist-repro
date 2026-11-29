"""A3：雙源模擬測試集（論文 §2.4.2 p6–7、§3.2、Fig 5）。11-28 使用者要求加做。

照論文：
- 源點深度 = 源點到 62 個電極的最近距離。最遠 25 % = 深，最近 25 % = 淺，其餘 = 中。
- 兩源距離：近 < 20 mm、中 20–50 mm、遠 > 50 mm。
- 5 種組合（Fig 5A）：近淺、遠淺、遠跨深度（一淺一深）、近深、遠深。
- 7 個 SNR：0.2–16（線性功率比，同 S1，見 PLAN 修訂 1）。
論文沒寫、我們自己定的：
- 每種組合 100 對；源點跨 SNR 固定，雜訊每筆獨立（同 S1）→ 5 × 100 × 7 = 3,500 筆。
- 波形：兩個源都是 10 Hz 正弦、各自隨機相位、單位振幅、法向（同 S1 與訓練資料；作者實際用 10 Hz）。
- 「近」的兩點不能是同一點（距離 > 0）。
輸出 data/sim_test_D2.npy（3500, 62, 200）、data/sim_test_D2_meta.npy（topo, pair, v1, v2, snr, dist_mm）。
用法：cd code && ../.venv/bin/python a3_dual.py
"""
import numpy as np

from a1_simulate import SNRS, make
from common import ASSETS, DATA

TOPOS = ["近淺", "遠淺", "遠跨深度", "近深", "遠深"]   # 論文：proximate shallow, distant shallow, distant cross-depth, proximate deep, distant deep
N_PAIRS = 100


def depth_tiers(pos, sen):
    dmin = np.linalg.norm(pos[:, None] - sen[None], axis=2).min(1)
    q25, q75 = np.quantile(dmin, [0.25, 0.75])
    return dmin, np.where(dmin <= q25)[0], np.where(dmin >= q75)[0]


def pick_pairs(pos, shallow, deep, rng):
    spec = {"近淺": (shallow, shallow, 0.0, 0.020), "遠淺": (shallow, shallow, 0.050, np.inf),
            "遠跨深度": (shallow, deep, 0.050, np.inf), "近深": (deep, deep, 0.0, 0.020),
            "遠深": (deep, deep, 0.050, np.inf)}
    out = []
    for k, name in enumerate(TOPOS):
        a, b, lo, hi = spec[name]
        n = 0
        while n < N_PAIRS:
            v1 = rng.choice(a)
            d = np.linalg.norm(pos[b] - pos[v1], axis=1)
            ok = b[(d > lo) & (d < hi) & (b != v1)]
            if len(ok) == 0:
                continue
            v2 = rng.choice(ok)
            out.append((k, n, int(v1), int(v2), float(np.linalg.norm(pos[v1] - pos[v2]) * 1000)))
            n += 1
    return out


if __name__ == "__main__":
    pos = np.load(f"{ASSETS}/source_pos.npy").astype(float)
    sen = np.load(f"{ASSETS}/sensor62.npy").astype(float)
    L = np.load(f"{ASSETS}/lf62.npy").astype(float)
    nn = np.load(f"{ASSETS}/normals.npy").astype(float)
    Ln = np.einsum("cvk,vk->cv", L, nn)
    dmin, shallow, deep = depth_tiers(pos, sen)
    print(f"深度：淺 ≤ {np.quantile(dmin, 0.25) * 1000:.1f} mm（{len(shallow)} 點）、深 ≥ {np.quantile(dmin, 0.75) * 1000:.1f} mm（{len(deep)} 點）")
    rng = np.random.default_rng(2026112802)
    pairs = pick_pairs(pos, shallow, deep, rng)
    X, meta = [], []
    for k, n, v1, v2, dist in pairs:
        for snr in SNRS:
            X.append(make(Ln, [v1, v2], snr, rng))
            meta.append((k, n, v1, v2, snr, dist))
    np.save(f"{DATA}/sim_test_D2.npy", np.stack(X))
    np.save(f"{DATA}/sim_test_D2_meta.npy", np.array(meta))
    m = np.array(meta)
    for k, name in enumerate(TOPOS):
        d = m[m[:, 0] == k, 5]
        print(f"{name}：{N_PAIRS} 對，距離中位 {np.median(d):.1f} mm（{d.min():.1f}–{d.max():.1f}）")
    print("D2", len(X), "筆")
