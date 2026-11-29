"""A0：Colin27 5003 點 BEM leadfield（62 通道）+ eLORETA 權重；用頭模型內附的 K 檢查。

輸出 data/assets/：lf62.npy (C,V,3)、eloreta_W62.npy (3,3,V)、normals.npy、
sensor62.npy、source_pos.npy；results/a0_check.txt。
"""
import time

import numpy as np

from common import ASSETS, RES, TSINGHUA62, bem_solution, eloreta_weights, forward, load_head

t0 = time.time()
head = load_head()
bem = bem_solution(head)
idx = [head["labels"].index(c) for c in TSINGHUA62]
pos62 = head["chan"][idx]
L, nn = forward(head, bem, TSINGHUA62, pos62)
print("leadfield", L.shape, f"{time.time() - t0:.0f}s")

# 檢查：法向投影 vs 頭模型內附 K（同 62 通道，平均參考）
Ln = np.einsum("cvk,vk->cv", L, nn)
K = head["K"][idx]
K = K - K.mean(0, keepdims=True)
r = np.array([np.corrcoef(Ln[:, v], K[:, v])[0, 1] for v in range(L.shape[1])])
amp = np.linalg.norm(Ln, axis=0) / np.linalg.norm(K, axis=0)
lines = [
    f"62ch leadfield vs head-model K（法向、平均參考）",
    f"逐源點相關：中位 {np.median(r):.3f}，5 % {np.percentile(r, 5):.3f}，最低 {r.min():.3f}",
    f"|r| 中位 {np.median(np.abs(r)):.3f}（符號反＝法向定義不同）；r<0 比例 {np.mean(r < 0):.3f}",
    f"振幅比（ours/K）中位 {np.median(amp):.3g}，IQR {np.percentile(amp, 25):.3g}–{np.percentile(amp, 75):.3g}",
]

t1 = time.time()
W, nit, ch = eloreta_weights(L)
lines.append(f"eLORETA：{nit} 次迭代，最後相對變化 {ch:.2e}，{time.time() - t1:.0f}s")
print("\n".join(lines))

np.save(f"{ASSETS}/lf62.npy", L.astype(np.float32))
np.save(f"{ASSETS}/eloreta_W62.npy", W.transpose(1, 2, 0).astype(np.float32))  # (3,3,V)，同 repo
np.save(f"{ASSETS}/normals.npy", nn.astype(np.float32))
np.save(f"{ASSETS}/sensor62.npy", pos62.astype(np.float32))
np.save(f"{ASSETS}/source_pos.npy", head["cortex"][0].astype(np.float32))
open(f"{RES}/a0_check.txt", "w").write("\n".join(lines) + "\n")
