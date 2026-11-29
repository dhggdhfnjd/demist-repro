"""A1：模擬 EEG（62 通道、100 Hz、200 點）。

訓練／驗證：單源、雙源、多源（3–10）各 1/3；10 Hz 正弦、隨機相位、單位振幅、法向；
SNR 0.2–16（線性功率比）均勻；白雜訊；平均參考。
測試（S1，Fig 2B）：68 ROI × 每 ROI 10 個源點（2 個 ROI 只有 8 點 → 全取）× 7 個 SNR = 4,732 筆；
源點跨 SNR 固定，雜訊每筆獨立。只重做測試集：a1_simulate.py --test_only。
SNR（主要，2026-11-27 修訂）：線性功率比 = 訊號變異 / 雜訊變異，數值 0.2–16（論文標成 dB）。
次要：SNR_dB = 10·log10(訊號變異 / 雜訊變異)。見 PLAN.md 修訂 1。
"""
import numpy as np

from common import ASSETS, DATA, avg_ref, load_head

FS, T, FREQ = 100.0, 200, 10.0
SNRS = [0.2, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0]


def make(Ln, verts, snr, rng, mode="linear"):
    t = np.arange(T) / FS
    s = np.sin(2 * np.pi * FREQ * t[None] + rng.uniform(0, 2 * np.pi, (len(verts), 1)))
    x = Ln[:, verts] @ s
    p = x.var()
    n = rng.standard_normal(x.shape)
    n = avg_ref(n)
    ratio = snr if mode == "linear" else 10 ** (snr / 10)
    n *= np.sqrt(p / ratio / n.var())
    return (x + n).astype(np.float32)


def train_set(Ln, n, rng):
    V = Ln.shape[1]
    X, meta = np.zeros((n, Ln.shape[0], T), np.float32), []
    for i in range(n):
        kind = i % 3
        k = 1 if kind == 0 else 2 if kind == 1 else rng.integers(3, 11)
        verts = rng.choice(V, k, replace=False)
        snr = rng.uniform(0.2, 16.0)
        X[i] = make(Ln, verts, snr, rng)
        meta.append((k, snr))
    return X, np.array(meta)


if __name__ == "__main__":
    import sys
    head = load_head()
    L = np.load(f"{ASSETS}/lf62.npy").astype(float)
    nn = np.load(f"{ASSETS}/normals.npy").astype(float)
    Ln = np.einsum("cvk,vk->cv", L, nn)

    if "--test_only" not in sys.argv:  # 預訓練正在讀 sim_train.npy 時，只重做測試集
        rng = np.random.default_rng(20261127)
        Xtr, mtr = train_set(Ln, 6960, rng)
        Xva, mva = train_set(Ln, 300, rng)
        np.save(f"{DATA}/sim_train.npy", Xtr)
        np.save(f"{DATA}/sim_val.npy", Xva)
        print("train", Xtr.shape, "val", Xva.shape)

    # S1 測試集（不同種子）
    rng = np.random.default_rng(777)
    roi = head["roi"]
    rois = [r for r in np.unique(roi) if r != 0]
    assert len(rois) == 68, len(rois)
    picks = []
    for r in rois:
        # 不重複抽；有 2 個 ROI 只有 8 點 → 全取。每個 SNR 共 66×10 + 2×8 = 676 筆，
        # 跟作者 MODEL_CARD 的「676 trials @ SNR 16」一致（2026-11-27 修訂 2；原本可重複抽成 680 筆）。
        pool = np.where(roi == r)[0]
        picks += [(r, j, v) for j, v in enumerate(rng.choice(pool, min(10, len(pool)), replace=False))]
    for mode, tag in (("linear", ""), ("dB", "_dB")):
        rows, X = [], []
        for r, j, v in picks:
            for snr in SNRS:
                X.append(make(Ln, [v], snr, rng, mode))
                rows.append((r, j, v, snr))
        np.save(f"{DATA}/sim_test_S1{tag}.npy", np.stack(X))
        np.save(f"{DATA}/sim_test_S1{tag}_meta.npy", np.array(rows))
    print("S1", len(X), "筆（每個 SNR", len(picks), "筆）")
