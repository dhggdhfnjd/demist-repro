# 論文每一步的對照表

2026-11-28 寫。使用者要求：重現要跟論文的步驟一樣，每一步都對得上。

- 論文：Chuang & Chen 2027，《DEMIST》，Advanced Engineering Informatics 77:105412。頁碼是 PDF 的頁碼。
- 「作者程式」是作者公開的 repo（本機複本 `data/ext_code/demist_repo`，commit aa2092f）和它的 MODEL_CARD。
- 這份表照論文的順序排。每一步寫三件事：論文寫什麼、作者程式做什麼、我們做什麼。
- 論文和作者程式不一樣時，我們通常跟作者程式，因為論文的數字是那份程式跑出來的。例外寫在 C 節。
- 參數的細節在 README 第 7 節；論文和程式自己不一致的地方在 README 第 9 節。

| 記號 | 意思 |
|---|---|
| ✓ | 一樣 |
| ≈ | 有小差別，理由寫在表裡 |
| ✗ | 不一樣：做不到，或刻意不同（理由寫在表裡） |
| — | 我們沒做這一步（D 節列出要花多少） |

---

## A. 方法（論文第 2 節）

| # | 步驟 | 論文（節、頁） | 作者程式 | 我們 | 狀態 |
|---|---|---|---|---|---|
| A1 | 正問題、leadfield | §2.1.1 p2；§2.4.1 p6：Colin27＋BEM（FieldTrip），5,003 個源點 | leadfield 檔沒公開 | `a0_assets.py`：MNE-Python 3 層 BEM，用頭模型檔內的表面 | ≈ 軟體不同；跟頭模型內附 K 的相關中位 0.967 |
| A2 | eLORETA 權重 W | §2.1.3 p3：迭代到單一偶極零誤差 | 權重檔沒公開 | `common.eloreta_weights`：α 0.05 相對 trace，23 次收斂 | ≈ 自己算 |
| A3 | 模型架構 | §2.2 p3–4 | `eeg_sl/models` | 直接 import 作者的模型（`model_io.py`），設定同 `pretrain.yaml` | ✓ 15.25 M 參數 |
| A4 | 損失 | §2.3 p4：‖Φ − LŜ‖² + α·Tr(ŜᵀWŜ) | 均方誤差 + 0.1 × mean(JᵀWJ) | 用作者的程式算 | ✓；leadfield 單位不知道（README 第 8 節第 3 點） |
| A5 | 預訓練的真實 EEG | §2.4.1 p5：resting 546 session、BCI 35 人、epilepsy 8 人 | `pretrain.yaml` 只開 SSVEP；MODEL_CARD：發布的模型只用 SSVEP＋模擬 | Tsinghua SSVEP Benchmark 35 人 | ✗ resting、epilepsy 不公開；跟作者發布的設定一樣 |
| A6 | EEG 前處理 | §2.4.1 p6：100 Hz、2 秒窗、200 點 | 每窗一個全域 z-score；不濾波、不重新參考（MODEL_CARD） | `a2_ssvep.py`：250 → 100 Hz，每 trial 切 3 窗，z-score 同；**另做平均參考** | ≈ 平均參考是刻意的，見 C1 |
| A7 | 模擬訓練資料 | §2.4.1 p5–6：1–10 個源、6–20 Hz 正弦、64 通道、6,960 窗 | 單源、雙源、多源三個檔；實際是 10 Hz（MODEL_CARD 第 4 點）；62 通道 | `a1_simulate.py`：三種各 1/3、10 Hz、62 通道、6,960 窗 | ✓ 照作者實際跑的 |
| A8 | 訓練／驗證切分 | §2.4.1 p6：受試者層級 90/10 | — | S1–S32 訓練、S33–S35 驗證 | ✓ |
| A9 | 訓練設定 | §2.4.1 p6：AdamW、lr 1e-4、wd 0.01、batch 16 | HF Trainer：另有 bf16、梯度裁切 1.0、Xavier 初始化、bias 不 decay、種子 42 | `p_pretrain.py`：全部同 | ✓ |
| A10 | 訓練長度 | §2.4.1 p6：80 epoch；MODEL_CARD：圖用 step 467,568 | 同 | 80,000 步（約作者的 17 %） | ✗ 算力；見 C3 |
| A11 | 基線的超參數 | §2.4.1 p6：MNE、dSPM 用 MNE-Python 預設；eLORETA、LCMV 用 α 0.05 相對 trace | — | λ² 1/9、depth 0.8；eLORETA 0.05 | ✓；Colin27 版只能 loose 1（源空間沒有面的結構） |
| A12 | S1 測試集 | §2.4.2 p6：68 ROI，每 ROI 隨機 10 點，單位方向，高斯白雜訊，7 個 SNR，共 4,760 筆 | MODEL_CARD：SNR 16 有 676 筆 | `a1_simulate.py`：同；2 個 ROI 只有 8 點 → 4,732 筆；源點跨 SNR 固定 | ✓ |
| A13 | SNR 的定義 | §2.4.2 p6：0.2–16「dB」 | — | 線性功率比（主要）；dB 讀法（次要） | ≈ PLAN 修訂 1：論文的基線數字只對得上線性 |
| A14 | 雙源模擬 | §2.4.2 p6–7：深淺三層、距離三組、5 種組合 | — | `a3_dual.py`（11-28 加）：同樣的分層、分組、5 種組合；每種 100 對 × 7 個 SNR | ≈ 每組幾對論文沒寫；見 C10 |
| A15 | 指標 | Table 1 p6：DLE、SD（P 權重）、AUC | MODEL_CARD：峰值 = Σₜ\|j\|² 最大；SD 權重 P²；AUC 正例 = 真值 20 mm 內 | `common.metrics`：同作者；另存 P 權重的 SD | ✓ 照作者的評估程式 |
| A16 | 補充指標 | §2.4.2 p6：PR-AUC、top-1／5 %、F1-max（Table S2） | — | 沒做 | — 見 D |
| A17 | Localize-MI 資料 | §2.4.2 p7：7 人、256 通道、8 kHz | `load_bids` 讀公開的 epochs | 讀同一批檔 | ✓ |
| A18 | 真值 | §2.4.2 p7：兩個刺激接點的中點 | — | `r0_lmi_prep.py`：中點，換到 Colin27 | ✓ |
| A19 | 濾波、切 epoch、扣基線 | §2.4.2 p7：0.1 Hz 高通、notch、−300 到 +50 ms、基線 −300 到 −50 ms | 讀公開 epochs，不再處理 | 同 | ✓ 資料集作者已做；公開 epochs 只有 −250 到 +10 ms |
| A20 | 平均參考 | §2.4.2 p7：有 | DEMIST 的輸入沒有（MODEL_CARD、`load_bids`） | DEMIST 與基線都有 | ≈ 跟論文；見 C2 |
| A21 | 雜訊共變異 | §2.4.2 p7：−250 到 −50 ms、自動正則化、用來白化 | — | 同（只給基線用） | ✓ |
| A22 | DEMIST 輸入窗 | 沒寫 | 重取樣到 1000 Hz，取最後 200 點 | 同 → −190 到 +10 ms | ✓ |
| A23 | 管線 1：Colin27 | §2.4.2 p7：電極投到 Colin27；微調 10 epoch | `finetune.yaml`：surface、traditional、sub-01–04、batch 6、lr 5e-5、50 epoch | `r0`：9 參數對齊（自己實作）；`r2`：同設定，50 epoch 排程，第 10、50 個 epoch 各評估；另做 fold B | ✓（對齊程式沒公開）；見 C4 |
| A24 | 管線 2：資料集附的頭模型 | §2.4.2 p7：「MNI152 leadfield」、8,196 點，也餵給 DEMIST | 有 `use_personalized_leadfield`，但源點位置還是 5,003 點，跑不起來；MODEL_CARD 第 3 點：權重只適用 Colin27 5,003 點 | 基線有做（`r1 --fwd indiv`）；DEMIST 沒做 | ≈ 基線；— DEMIST；見 C5、D |
| A25 | LCMV 基線 | §2.4.1 p6：α 0.05；另試 20 種正則化 | — | `r1_baselines.py --lcmv`（11-28 加）：MNE-Python 預設，reg 0.05；另試 20 種 reg | ≈ 只改 reduce_rank；見 C9 |
| A26 | ConvDip、DeepSIF | §3.3 p9 | — | 沒做 | — 見 D |

---

## B. 結果（論文第 3 節）

| # | 論文的圖表 | 論文怎麼做 | 我們 | 狀態 |
|---|---|---|---|---|
| B1 | Fig 2B（p5、p8） | S1 的 DLE 中位與四分位距；配對 Wilcoxon，兩個方向分開，Holm 跨 7 個 SNR | `stats.py` 的 `s1()` | ✓ 做了。DEMIST 24.5–29.0 mm（論文 8–10）；標準 3 成立，1、2、4 不成立 |
| B2 | Fig 3（p7） | 每個 ROI 合併 7 個 SNR；單尾兩方向，各自 Holm 跨 68 個 ROI；照深度排序 | `stats.py` 的 `s1_roi()`（11-28 加） | ✓ 做了。DEMIST 贏 0、eLORETA 贏 48、沒差別 20（論文 29／18／21） |
| B3 | Fig 4（p8） | bankssts L（淺）與 entorhinal R（深），SNR 16 與 1 的源圖 | `f1_maps.py`＋`manual_figs.fig_maps_s1`（11-30）；每個 ROI 選 DEMIST 誤差最接近中位數的一點 | ✓ 做了 |
| B4 | Fig 5（p9） | 雙源：SD、AUC，平均 ± 95 % 信賴區間；單尾兩方向、Holm 跨 7 個 SNR；數 35 格裡誰顯著較好 | `s2_dual.py`＋`stats.py` 的 `s2()`（11-28 加） | ✓ 做了。SD 對 eLORETA 贏 27 格（論文 28）；AUC 對 eLORETA 贏 7、輸 26（論文 15／17） |
| B5 | Table S3、Fig S2 | 波形相關、PLV | 沒做 | — |
| B6 | Fig 6（p10） | Localize-MI 的 DLE、SD、AUC；配對 Wilcoxon，Holm 跨「5 個」基線 | `stats.py` 的 `real()`：標準 5–7 用 3 個基線（PLAN 事先定的）；另報加上 LCMV、Holm 跨 4 個；主要比「同輸入」基線，另比「論文式」基線 | ≈ 做了。DEMIST 90.5 mm、AUC 0.44（論文約 21、0.98）；標準 5–7 不成立；見 C6 |
| B7 | Fig S4（p11 正文） | zero-shot | `r2` 的第一段 | ✓ 做了。80.9 mm，比 MNE、eLORETA 差；標準 8 成立 |
| B8 | Fig 7（p10） | sub-01、sub-05 的源圖 | `f1_maps.py`＋`manual_figs.fig_maps_lmi`（11-30）；每人選 DEMIST 誤差最接近中位數的 session | ✓ 做了 |
| B9 | Table 2（p11） | 消融：換掉位置嵌入、拿掉 leadfield 流 | 沒做 | — 每個變體要重新預訓練約 2 天 |
| B10 | Table S1 | 參數量、訓練與推論時間 | 15.25 M；時間自己量 | ✓ |

---

## C. 我們做了選擇的地方

論文沒寫清楚，或論文和作者程式不一樣。每一點寫：選了什麼、為什麼、怎麼檢查影響。

**C1 預訓練資料的參考。**
- 作者不重新參考。我們做平均參考，leadfield 也是平均參考。
- 理由：Φ = LJ 要成立，EEG 和 leadfield 的參考要一樣。作者的 leadfield 參考方式不明。
- 要改成跟作者一樣，得重新預訓練。已經跑的約 10 小時會作廢。

**C2 Localize-MI 的 DEMIST 輸入的參考。**
- 論文說有平均參考，作者程式沒有。我們跟論文。
- 檢查：加跑一次「不重新參考」的 zero-shot。
- 結果（11-30）：DLE 77.3 mm（平均參考 80.9，p 0.18）、AUC 0.33（0.30，p 0.81）。參考方式不影響結論。

**C3 預訓練長度。**
- 80,000 步，約作者的 17 %。
- 檢查：每 5 個 epoch 的存檔都跑一次 S1，畫學習曲線，看 DLE 到最後還有沒有在下降。
- 結果（11-30）：48.4 mm（9,375 步）→ 25.6 mm（80,000 步），還在降，但越來越慢（最後 24,000 步少 1.9 mm）。
  同時 SD 變大（44 → 59 mm）、AUC 變低（0.96 → 0.90）。

**C4 微調的 epoch 數。**
- 論文寫 10。`finetune.yaml` 寫 50，作者說這是從那次實際的 `training_args.bin` 讀回來的。
- 我們照 50 epoch 的學習率排程跑，在第 10 和第 50 個 epoch 各評估一次。
- 還有第三種讀法：另外跑一次「排程只有 10 epoch」的微調，學習率在第 10 個 epoch 降到 0。
  這種讀法跟 `finetune.yaml` 衝突，所以沒做。

**C5 管線 2 的頭模型。**
- 論文叫它「MNI152 leadfield」。資料集的檔案其實是個人 MRI 做的：源空間的受試者名稱是 s1，每人有自己的 anat 資料夾。
- 我們叫它「個人頭模型」。論文 Fig 6 的基線數字跟這組最接近（README 第 10.2 節）。

**C6 Fig 6 的多重比較校正。**
- 論文寫「Holm 跨 5 個基線」，但列了 6 個（MNE、eLORETA、dSPM、LCMV、ConvDip、DeepSIF）。
- 判定標準 5–7 照 PLAN.md 事先定的，用 3 個基線（MNE、dSPM、eLORETA）。
- 另外報加上 LCMV、Holm 跨 4 個的結果，比較接近論文的做法。

**C7 Localize-MI 的評估單位。**
- 論文沒寫。作者的推論程式每個 run 存一份源估計。
- 我們：每個 session，把每個 trial 的源功率平均，再算指標。
- 檢查：結果出來後，用存好的微調模型另外算兩種讀法（不用重新微調）：
  1. 先把 trial 平均成一個窗，再送進 DEMIST（基線就是這樣做）。
  2. 先把每個 trial 的源活動平均，再算功率。
- 結果（11-30）：第 2 種最好，但還是 55–78 mm，遠比基線差。算法不影響結論。

**C8 Fig 3 的深度。**
- 照字面：ROI 抽到的源點到最近電極的距離，取最小值。
- 另存每個源點各自最近距離的平均（`depth_mean_mm`）。

**C9 LCMV 的設定。**
- 論文：α 0.05，另試 20 種正則化。我們：MNE-Python `make_lcmv` 預設（reg 0.05、unit-noise-gain-invariant、向量波束）。
- 只改一個地方：`reduce_rank=True`。預設在 sub-03 的部分源點，3×3 矩陣奇異，reg 0.05、0.5 都失敗。
  這是 MNE 錯誤訊息建議的做法。為了一致，所有 session、所有 reg 都用 True。
- 資料共變異：每個 trial 的 200 點窗（empirical）；雜訊共變異同其他基線。
- 還是有 1 個 session（sub-03 run-06）在 reg 0.05 失敗，兩種頭模型都一樣。記成缺值；比較時這個 session 不算。
- 結果（reg 0.05，60 個 session 的中位）：Colin27 DLE 30.7、SD 78.3、AUC 0.89；個人頭模型 DLE 26.5、SD 69.7、AUC 0.89。
  論文約 39、68、0.92。
- 20 種 reg（10⁻⁴ 到 1，等比）：DLE 中位都在 30.4–31.4 mm，所以 LCMV 沒有調得不好（同論文的結論）。
- 只做 200 點窗（峰值 ±2 ms 的窗太短，算不出資料共變異）。

**C10 雙源模擬的設定。**
- 論文正文沒寫：每種組合幾對、SD 和 AUC 在兩個源時怎麼算。
- 我們：每種組合 100 對，源點跨 SNR 固定。
- 距離取「到最近的真源」：SD 權重 P²；AUC 的正例是離任一真源 20 mm 內的源點。
- 波形同 S1：10 Hz 正弦，兩個源各自隨機相位。
- 深淺分層：源點到 62 個電極的最近距離，淺 ≤ 22.9 mm、深 ≥ 44.0 mm（各 1,251 點）。

---

## D. 沒做的論文步驟

11-28 使用者決定：加做雙源模擬（Fig 5）和 LCMV 基線（Fig 6）；預訓練維持平均參考。下面是還沒做的。

| 步驟 | 要花多少 | 備註 |
|---|---|---|
| ConvDip、DeepSIF（Fig 6） | 數小時到 1 天 | ConvDip 要用 esinet 從頭訓練 5 萬筆；DeepSIF 要下載作者的權重 |
| DEMIST 用資料集的頭模型（管線 2） | 運算約 12 小時，還要處理座標框 | 論文沒有這條管線的 DEMIST 數字；作者程式這條路跑不起來 |
| 補充指標 PR-AUC、top-k、F1-max（Table S2） | 約 30 分鐘 | 我們沒有論文的補充表可以比 |
| 消融（Table 2） | 每個變體約 2 天 | Mac 上做不到 |

---

## E. 我們加的診斷（論文沒有）

11-30 加。DEMIST 在 Localize-MI 的誤差 90 mm、AUC 0.44，比亂猜還低。寫結論前，先分清楚是流程錯、評估算法、還是模型本身。
結果與解讀在 RESULTS.md 第 9、10 節。

| # | 問題 | 做法 | 結果 |
|---|---|---|---|
| E1（D1） | 我們的流程有沒有錯？ | `d1_lmi_sanity.py`：答案已知的輸入（S1 式模擬、真背景＋假脈衝、只有背景、真資料）走 r2 同一條路；同一份輸入也跑 eLORETA | 流程沒錯：256 通道幾何的 S1 式模擬，DEMIST 27 mm（62 通道 29–31 mm）。這個評估算法讓 eLORETA 也失敗（86 mm）；DEMIST 的地圖跟著背景走（相關 0.98） |
| E2（D1b） | 基線在 r1 成功，差在哪一步？ | `d1b_paths.py`：eLORETA 四條路徑；DEMIST 先平均 trial | 先平均 trial 最重要（86 → 44 mm），丟壞通道再到 36 mm。先平均之後，假脈衝 eLORETA 找得到（AUC 0.93–0.96），DEMIST 找不到（0.31–0.55） |
| E3（D2） | DEMIST 的訓練目標「解到最好」會怎樣？ | `d2_objective_optimum.py`：loss 的公式解，三種 leadfield 單位讀法；DEMIST 的 loss 對最佳解的 loss | 我們的單位：S1 低 SNR 82–110 mm，真資料 88 mm。DEMIST 的 loss 高約 12 倍（S1）。FieldTrip mm 讀法：S1 接近 eLORETA |
| E4（F1） | 論文 Fig 4、Fig 7 的源圖 | `f1_maps.py` 算源功率，`manual_figs.py` 畫 | 見說明書第 11 章 |

