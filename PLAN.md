# DEMIST 重現計畫（縮小版，2026-11-27）

論文：Chuang & Chen, *DEMIST*, Advanced Engineering Informatics 77 (2027) 105412。
程式：github.com/CCHENYUCHI/DEMIST-EEG-Source-Localization（commit aa2092f，2026-09-28）。
使用者選：在這台 M5 Pro 上做縮小版（約 2 天預訓練），三個下載都同意。

## 為什麼是縮小版

- 權重沒公開：GitHub release 清單是空的（2026-11-27 查）。
- 頭模型、62 通道 leadfield、eLORETA 權重、模擬資料都在 release 附件裡，也沒公開。我們自己重建。
- 論文的 resting-state 資料（546 session）不公開；model card 說發布的模型也沒用 resting 與 epilepsy。
- 一步 1.87 秒（B = 16、62 通道、MPS、bf16）。發布權重在 step 485,904；全部 80 epoch 在這台約 16 天。

## 做什麼

| 代號 | 對應論文 | 內容 |
|---|---|---|
| A0 | §2.4.1 | 重建 Colin27 5003 點 BEM leadfield（62 通道、自由方向）與 eLORETA 權重；用頭模型內附的 K（法向 leadfield）檢查 |
| A1 | §2.4.1 | Python 重寫模擬：1–10 個偶極、法向、正弦、白雜訊 |
| A2 | §2.4.1 | Tsinghua SSVEP Benchmark（35 人）→ 100 Hz、2 秒窗、每窗 z-score；受試者層級 90/10 |
| P  | §2.4.1 | 預訓練：SSVEP + 模擬，原 repo 的模型與損失，超參數照 pretrain.yaml；預算 48 小時（約 9 萬步，約等於發布權重的 10 個 epoch 步數） |
| S1 | Fig 2B、Table 2 第 1 列 | 單源模擬：68 ROI × 10 點（2 個 ROI 只有 8 點）× 7 個 SNR = 4,732 筆；DEMIST vs MNE vs eLORETA |
| R0 | Fig S4 | Localize-MI zero-shot |
| R1 | Fig 6 | Localize-MI 微調（50 epoch 排程；第 10 個 epoch = 論文正文，第 50 個 = finetune.yaml）後，DLE、SD、AUC vs MNE、dSPM、eLORETA |

不做：dual-source（Fig 5）、ablation（Table 2 其他列）、ConvDip、DeepSIF、LCMV。

## 事先定的「重現成功」標準

S1（模擬）
1. DEMIST 各 SNR 的 DLE 中位數在 8–10 mm ± 5 mm 內，而且隨 SNR 幾乎持平。
2. SNR ≤ 4 dB：DEMIST 的 DLE 顯著低於 eLORETA（配對 Wilcoxon，Holm 校正）。
3. SNR 8、16 dB：eLORETA 顯著低於 DEMIST。
4. 每個 SNR，DEMIST 都顯著低於 MNE。

R1（Localize-MI）
5. DEMIST 的 DLE 中位數在 21 ± 5 mm 內，而且跟 MNE、dSPM、eLORETA 沒有顯著差別。
6. DEMIST 的 SD 顯著低於 MNE、dSPM、eLORETA。
7. DEMIST 的 AUC 顯著高於 MNE、dSPM、eLORETA（論文中位約 0.98）。
8. Zero-shot（R0）的 DLE 比 MNE 和 eLORETA 差。

每一條分開判定：成立／不成立／無法判定。預訓練不足時，判讀寫「可能是訓練不足」，不寫「論文錯」。

## 一定會偏離論文的地方

| 項目 | 論文／repo | 我們 | 原因 |
|---|---|---|---|
| leadfield | FieldTrip/EEGLAB，Colin27 BEM | MNE-Python BEM，用頭模型內的 3 層表面，導電率 0.3/0.006/0.3 | 沒有 MATLAB；附件沒公開 |
| 座標框 | EEGLAB → fsaverage MRI 框 | 頭模型原生框（公尺） | 只當位置嵌入，訓練與測試一致即可 |
| 模擬頻率 | 論文 6–20 Hz；model card 說實際是 10 Hz | 10 Hz（照實際） | model card 說論文結果是 10 Hz 做的 |
| 模擬 SNR 定義 | 沒寫（標成 dB） | 線性功率比 = 訊號變異 / 雜訊變異，全通道（修訂 1）；dB 讀法當次要 | 線性讀法的基線最接近論文 |
| 預訓練長度 | 80 epoch（論文圖用 epoch 51） | 48 小時 | 算力 |
| Localize-MI 電極到 Colin27 | 「traditional」對齊（= FieldTrip cfg.warp，9 參數），程式沒公開 | 9 參數 ICP（旋轉、平移、各軸縮放）貼到 Colin27 頭皮再投影；刺激點用同一個轉換（修訂 2；原本 7 參數等比） | 程式沒公開，自己實作同一種轉換 |
| 微調 epoch | 論文 10；finetune.yaml 50（說是讀自實際那次） | 照 50 epoch 的線性學習率排程跑，第 10、50 個 epoch 各評估；主要報 10 | 兩種讀法都留（修訂 2） |
| 微調受試者 | sub-01–04 微調、7 人都評估 | 同樣做；另外報 sub-05–07（沒看過的人） | 論文設定讓 4/7 人的 EEG 在微調時看過 |
| 預訓練資料量 | 由 step 推算：每 epoch 約 14.7 萬窗（含 resting、epilepsy 各上限 6 萬） | SSVEP 23,040 + 模擬 6,960 = 3 萬窗 | resting、epilepsy 不公開 |
| 預訓練步數 | 論文圖用 step 467,568（epoch 51） | 80,000 步（約 17 %；修訂 2 第 9 點） | 算力 |
| 平均參考 | model card：預訓練輸入不重新參考；論文：Localize-MI 重新參考到平均 | 全部（SSVEP、模擬、Localize-MI）平均參考，leadfield 也平均參考 | 跟 leadfield 一致；repo 的 leadfield 參考方式不明 |
| leadfield 尺度 | FieldTrip 單位不明 | 所有 leadfield 除以同一個常數（62 通道那組 trace(LW⁻¹Lᵀ)/C = 1） | 單位決定正則化強弱，見修訂 2 第 6 點 |

## 已知的論文／程式不一致（照實記錄）

- 論文說 64 通道、三組真實資料；程式與 model card 是 62 通道，只有 SSVEP + 模擬。
- 論文說 BCI 資料引用 BETA（70 人），但寫 35 人；35 人、64 通道是 Tsinghua Benchmark（Wang 2016）。我們用 Benchmark。
- finetune.yaml 用 surface 源空間，inference.yaml 用 volume。
- Localize-MI 輸入是 1000 Hz 的最後 200 點。公開的 epochs 只有 −250 到 +10 ms（8 kHz、2,081 點），
  所以實際是 −190 到 +10 ms（舊版這裡寫成 −150 到 +50 ms，錯了，2026-11-27 更正）。論文寫的 −300 到 +50 ms 是資料集作者原始的切法。預訓練是 100 Hz。
- MODEL_CARD 說發布模型只用 SSVEP + 模擬；但它的 step 數（epoch 53 = step 485,904，每 epoch 9,168 步 × 16 = 14.7 萬窗）
  只有把 resting、epilepsy 各 6 萬窗也算進去才對得上。論文的模型很可能用了四組資料。
- SD：論文 Table 1 寫權重 = 功率 P；MODEL_CARD 說評估程式用 P²。論文的數字由評估程式產生 → 我們主要用 P²。
- S1 測試集：論文寫 4,760 筆；MODEL_CARD 的 SNR 16 是 676 筆（2 個 ROI 只有 8 點）→ 每個 SNR 676 筆、共 4,732 筆。

## 修訂 1（2026-11-27，DEMIST 還沒訓練、只看過基線）

論文沒定義 SNR。原定 10·log10(訊號變異／雜訊變異)。這個定義下，MNE 在 0.2 dB 只有 25 mm，論文是 94 mm。
試了四種讀法（results/s1_snr_probe.csv）。「線性功率比」最接近論文的基線：MNE 22 → 94 mm，eLORETA 8–16 時 0 mm、雜訊變大時誤差上升（results/s1_baselines.csv）。
決定：S1 主要用線性功率比（0.2–16 當比值）；dB 定義當次要（sim_test_S1_dB）。訓練模擬也改成線性比 0.2–16。
這是用基線校正雜訊尺度，不是用 DEMIST 的結果。判定 1–4 照原文字，只換 SNR 的讀法。

## 修訂 2（2026-11-27 晚上，逐行比對論文、repo 與我們的程式之後）

時機：決定這些修改時，DEMIST 還沒有任何評估結果。v1 第 4 個 epoch 的快速檢查是在決定重跑之後才跑的。
基線結果已看過（Colin27 版的 DLE 比論文差 6–12 mm），這也是做第 7 點的原因。

1. SD 改用 P² 權重。MODEL_CARD 說作者的評估程式這樣算，論文的數字由它產生。P 權重留成 sd_p 欄。
2. S1 測試集改成不重複抽：每個 SNR 676 筆、共 4,732 筆（MODEL_CARD 寫 676 trials @ SNR 16）。
   測試集用同一個種子重新產生，基線重跑。
3. 預訓練重跑（v2）：加上 Xavier uniform 初始化（repo scripts/train.py）；名字含 bias 的參數不做 weight decay
   （HF Trainer）；種子 42。v1 跑了 5 小時（到 step 8,500）沒有這兩項，checkpoint 留在 ckpt/pretrain_v1。
   v1 第 4 個 epoch 的 S1 快速檢查（每 ROI 2 點）：DLE 中位 40–57 mm、AUC 0.90–0.92，還不會定位。
4. 電極對齊改成 9 參數「traditional」（FieldTrip cfg.warp；repo finetune.yaml 的設定）。
   舊的 7 參數等比版本留在 data/lmi_globalrescale 與 results/*globalrescale*。
5. 微調照 repo 的 HF Trainer 行為：weight decay 0、學習率線性遞減到 0、跨受試者混批、
   50 epoch 的排程，第 10 與第 50 個 epoch 各評估一次。
6. leadfield 尺度改成所有 leadfield 除以同一個常數（以前每組各自除）。
   為什麼重要：loss = mean(重建誤差²) + 0.1 · mean(JᵀWJ)。leadfield 放大 c 倍，正則化就變弱 c² 倍。
   - 我們：62 通道那組 trace(LW⁻¹Lᵀ)/C = 1，等效 eLORETA α ≈ 0.1 × 62 / 5003 ≈ 0.0012（標準 eLORETA 是 0.05）。
   - 如果 repo 是 SI 單位（V/(A·m)，跟頭模型內附的 K 同級）：正則化弱約 1.9e10 倍，等於沒有；
     leadfield encoder 讀得到增益值。
   - 如果 repo 是 FieldTrip 的 mm 幾何（數值約 SI 的 1e-6）：正則化強約 53 倍（約 0.066，接近標準 eLORETA）；
     增益值太小，encoder 讀不到。我們的增益值中位 2e-4，也讀不到。
   兩種都有可能，我們在中間。這是最大的未知數。DEMIST 的結果要帶著它解讀。
7. 基線另外跑兩個因素：頭模型（Colin27 模板 vs 資料集附的 8,196 點個人 forward，MNE 預設 loose 0.2）
   × 時間窗（DEMIST 的 200 點窗 vs Localize-MI 原論文的刺激假影峰值 ±2 ms）。
   目的：找出基線比論文差的原因。DLE 中位（MNE／dSPM／eLORETA，mm）：
   - Colin27＋200 點窗（7 參數對齊）：39.1／25.5／35.9
   - Colin27＋峰值窗（7 參數對齊）：33.7／21.8／32.7
   - Colin27＋200 點窗（9 參數對齊，主要）：38.1／25.2／35.6（SD 50.8／41.5／50.2；AUC 0.73／0.98／0.87）
   - Colin27＋峰值窗（9 參數對齊）：35.5／22.6／33.4
   - 個人頭模型＋200 點窗：27.4／23.2／28.1（SD 47.8／33.8／45.1；AUC 0.83／0.92／0.92）
   - 個人頭模型＋峰值窗：26.1／21.2／26.4（SD 31.0／27.0／29.0；AUC 0.92／0.94／0.95；跟 eye_fiducials f2 逐 session 相同）
   - 論文：約 27／19／25（SD 約 49／49／51；AUC 約 0.94／0.93／0.91）
   → DLE 的落差主要來自頭模型（模板 vs 個人，差 2–12 mm），時間窗是次要的（1–5 mm）。
   → 論文 Fig 6 的基線很可能用資料集附的個人頭模型；時間窗分不出來（DLE、AUC 偏向峰值窗，SD 偏向 200 點窗）。
   → DEMIST 的輸入卻是 Colin27 模板。若屬實，論文的 DEMIST 與基線不是同一種輸入，而且這對 DEMIST 不利（模板下限約 9 mm）。
   （程式錯誤紀錄：個人 forward 的源點在 head 框，第一次跑時沒轉到 MRI 框，DLE 被高估；
     結果作廢，放在 results/_wrong_frame/。）
8. 因此 Localize-MI 多報一個次要比較：DEMIST vs「論文式基線」（個人頭模型，200 點窗與峰值窗各一組）。
   判定標準 5–7 仍用同輸入的基線（Colin27、200 點窗、同一組電極、同一個真值），因為這才是公平的比較。
9. 預訓練預算從「48 小時牆鐘」改成「80,000 步」（約 47 小時運算、作者步數的 17 %）。
   原因：11-27 23:32 螢幕闔上，Mac 睡眠；牆鐘照走、訓練幾乎沒動（3.5 小時 900 步）。
   v2 在 11-28 03:04 用同樣設定從頭重跑。睡眠只延後完成時間，不減少訓練量。

判定標準 1–8 的文字不變。標準 6 的 SD 用 P²。標準 5–7 用第 10 個 epoch（論文正文）；第 50 個 epoch 另外報。

## 輸出

- code/：a0_assets.py、a1_simulate.py、a2_ssvep.py、p_pretrain.py、s1_baselines.py、s1_eval.py、
  r0_lmi_prep.py、r1_baselines.py、r2_demist_lmi.py、stats.py（每個檔案做什麼見 README.md）
- results/：CSV 與圖；RESULTS.md 逐條判定 1–8。
