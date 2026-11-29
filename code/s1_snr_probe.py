"""探索：論文 SNR 沒定義。試三種讀法，看哪種讓 MNE/eLORETA 曲線接近論文（MNE 22→94 mm；eLORETA ≤4 dB 約 20 mm）。"""
import numpy as np, pandas as pd
from common import ASSETS, RES, avg_ref, eloreta_inverse, load_head, metrics, mne_inverse, source_power
from a1_simulate import SNRS, FS, T, FREQ
L = np.load(f"{ASSETS}/lf62.npy").astype(float); nn = np.load(f"{ASSETS}/normals.npy").astype(float)
W = np.load(f"{ASSETS}/eloreta_W62.npy").astype(float).transpose(2, 0, 1); pos = np.load(f"{ASSETS}/source_pos.npy").astype(float)
Ln = np.einsum("cvk,vk->cv", L, nn); V = L.shape[1]; Ke = eloreta_inverse(L, W)
head = load_head(); rng = np.random.default_rng(5)
verts = [rng.choice(np.where(head["roi"] == r)[0]) for r in np.unique(head["roi"]) if r != 0]
t = np.arange(T) / FS
defs = {"power_dB": lambda s: 10 ** (s / 10), "amp_dB": lambda s: 10 ** (s / 20) ** 2, "power_linear": lambda s: s, "amp_linear": lambda s: s ** 2}
rows = []
for name, f in defs.items():
    for snr in SNRS:
        for v in verts:
            x = Ln[:, [v]] @ np.sin(2 * np.pi * FREQ * t[None] + rng.uniform(0, 6.28))
            n = avg_ref(rng.standard_normal(x.shape)); nv = x.var() / f(snr); n *= np.sqrt(nv / n.var()); y = x + n
            for m, K in (("eLORETA", Ke), ("MNE", mne_inverse(L, noise_var=nv))):
                rows.append((name, m, snr, metrics(source_power(K @ y, V), pos, pos[v])[0]))
df = pd.DataFrame(rows, columns=["def", "method", "snr", "dle"])
out = df.groupby(["def", "method", "snr"]).dle.median().unstack("snr").round(1)
print(out); out.to_csv(f"{RES}/s1_snr_probe.csv")
