# DEMIST 重現實驗說明書

> 論文：Chuang & Chen, *DEMIST: Decoding EEG via montage-informed source transformer for brain source imaging*,
> Advanced Engineering Informatics 77 (2027) 105412。PDF 在 `~/Downloads/1-s2.0-S1474034626011043-main.pdf`。
> 作者程式：github.com/CCHENYUCHI/DEMIST-EEG-Source-Localization（commit aa2092f）。
> 本機複本在 `data/ext_code/demist_repo`。
> 最後更新：2026-11-30（全部評估跑完；結果在 [RESULTS.md](RESULTS.md)）。
> 圖解版（比喻＋圖）：`manual/DEMIST重現實驗說明書_圖解版.pdf`。重產：先跑 `code/manual_figs.py`，再跑 `manual/build_manual.py`。
> GitHub（私人）：github.com/dhggdhfnjd/demist-repro（2026-11-29 建立）。repo 裡沒有這些（見 `.gitignore`）：
> `data/`（資料 3.9 GB，以及沒有授權、只能在本機用的作者程式與 `fx_bids.py`）、`ckpt/`（模型權重）、`paper.txt`（論文全文）。
> 取得方式見第 13 節；重做步驟見第 6 節。`code/lmi_lib.py` 是 eye_fiducials 實驗的 Localize-MI 讀檔程式的複本。

---

## 0. 三十秒版

- 我們在這台 Mac（M5 Pro）上重跑 DEMIST，是縮小版。
- 作者沒公開訓練好的權重，所以我們自己預訓練 48 小時。
- 要重現兩張圖：
  - **Fig 2B**：單源模擬，DEMIST vs MNE vs eLORETA。
  - **Fig 6**：Localize-MI 真實刺激資料，DEMIST vs MNE、dSPM、eLORETA。
- 成功與否用 8 條事先寫好的標準判定，標準在 `PLAN.md`。
- 現在狀態（11-30 全部跑完）：預訓練 80,000 步（作者步數的 17 %），評估全部做完。
- 結果：8 條標準 2 條成立（3、8）、6 條不成立。細節在 [RESULTS.md](RESULTS.md)。
  - 模擬：DEMIST 誤差 25–29 mm，跟 SNR 無關；論文是 8–10 mm。
  - Localize-MI：DEMIST 誤差 90 mm，AUC 0.44；基線 25–38 mm。微調沒有幫助。
- 重跑時，**螢幕要打開**。闔上螢幕 Mac 會睡眠，訓練就停。
- 基線方法（MNE、dSPM、eLORETA、LCMV）不需要訓練。結果見第 10 節。

---

## 1. 這個實驗在做什麼

DEMIST 是一個 transformer。它從頭皮 EEG 估計大腦皮質上 5,003 個點的電流。

它有三個部分：

1. **EEG encoder**：讀每個電極的訊號和電極的 3D 座標。
2. **Leadfield encoder**：讀 leadfield（頭模型算出的「源點 → 電極」增益表），為每個源點做一個 token。
3. **自迴歸 decoder**：每一步產生 150 個源點的電流，直到 5,003 個點都產生。

訓練不需要源點的正確答案，是自監督：

- 模型估出電流 Ĵ。
- 用 leadfield L 把 Ĵ 投回頭皮：L·Ĵ。
- 損失 = (L·Ĵ 和原本 EEG 的差)² 的平均 + 0.1 × eLORETA 正則項的平均。

評估時才用正確答案：

- **模擬資料**：我們知道放了哪個源點。
- **Localize-MI**：顱內電刺激的兩個接點中點就是真正的源。

---

## 2. 流程圖

```
 原始資料                       準備（只跑一次）                 訓練               評估
 ─────────                      ──────────────                  ────               ────
 EEGLAB Colin27 頭模型 ──► a0_assets.py ──► 62 通道 leadfield、eLORETA W
                                    │
                                    ├──► a1_simulate.py ──► 模擬訓練集 6,960 窗
                                    │                     └► S1 測試集 4,732 筆 ──────────────┐
 Tsinghua SSVEP（35 人）─► a2_ssvep.py ──► SSVEP 窗 25,200 窗                                  │
                                    │                                                          │
                                    └────────────────────────► p_pretrain.py（48 小時）        │
                                                                       │                      │
                                                                       ▼                      ▼
                                                              預訓練 checkpoint ──► s1_eval.py（DEMIST）
                                                                       │            s1_baselines.py（MNE、eLORETA）
 Localize-MI（7 人）─► r0_lmi_prep.py ──► 對齊到 Colin27、256 通道 leadfield                  │
                                    │                  │                                       │
                                    │                  └──► r1_baselines.py（MNE、dSPM、eLORETA）
                                    │                                                          │
                                    └──────────────────────► r2_demist_lmi.py                  │
                                                             （zero-shot ＋ 微調 ＋ 評估）      │
                                                                       │                      │
                                                                       ▼                      ▼
                                                                 stats.py ──► 標準 1–8 判定、圖、RESULTS.md
```

---

## 3. 現在跑到哪裡

| 步驟 | 狀態 | 備註 |
|---|---|---|
| A0 leadfield、eLORETA W | 完成 | 跟頭模型內附 K 的相關中位 0.967 |
| A1 模擬資料 | 完成 | S1 測試集在修訂 2 重新產生（每個 SNR 676 筆） |
| A2 SSVEP | 完成 | S1–S32 訓練、S33–S35 驗證 |
| P 預訓練 v1 | 停掉（留存） | 少了 Xavier 初始化，跑了 5 小時，存在 `ckpt/pretrain_v1/` |
| P 預訓練 v2（第一次） | 停掉 | 11-27 23:11 開始；23:32 螢幕闔上後 Mac 睡眠，3.5 小時只跑 900 步（`logs/pretrain_v2_sleep.log`） |
| **P 預訓練 v2** | **完成** | 11-28 03:04 → 11-30 06:23，80,000 步，運算 46.6 小時；看守重啟 12 次（記憶體洩漏，見下面）。最後驗證 loss：SSVEP 0.167、模擬 0.164 |
| S1 基線 | 完成 | 修訂 2 重跑 |
| R0 Localize-MI 準備 | 完成 | 9 參數「traditional」對齊；真值到最近源點中位 8.8 mm |
| R1 Localize-MI 基線 | 完成 | 頭模型 × 時間窗的比較見第 10.2 節 |
| R1 LCMV（11-28 加） | 完成 | reg 0.05：Colin27 DLE 30.7、SD 78.3、AUC 0.89；個人頭模型 26.5、69.7、0.89（論文約 39、68、0.92）；20 種 reg 的 DLE 中位都在 30.4–31.4 mm；sub-03 run-06 失敗（缺值） |
| A3、S2 雙源模擬（11-28 加） | 完成 | 5 種組合 × 100 對 × 7 個 SNR = 3,500 筆（論文 Fig 5）。SD 對 eLORETA 贏 27/35 格（論文 28）；AUC 沒重現 |
| 對照檢查 C2、C7（11-28 加） | 完成 | C2：不重新參考 77.3 mm（平均參考 80.9，p 0.18）；C7：最好的算法 55–78 mm。兩者都不是失敗的原因 |
| S1 DEMIST 評估 | 完成 | DLE 24.5–29.0 mm（論文 8–10）；各 ROI：DEMIST 贏 0、eLORETA 贏 48、沒差別 20（論文 29／18／21）；學習曲線 48.4 → 25.6 mm |
| R2 DEMIST zero-shot＋微調 | 完成 | zero-shot 80.9 mm；微調 10 輪 90.5 mm、AUC 0.44；50 輪 96.3 mm。fold A 5.4 小時、fold B 4.6 小時 |
| stats、RESULTS.md | 完成 | 11-30 16:45 跑完；判定見 RESULTS.md |
| D1、D1b、D2 診斷（11-30 加） | 完成 | 流程沒錯；評估算法讓 eLORETA 也失敗；先平均後 DEMIST 仍找不到短脈衝；訓練目標的最佳解在我們的單位下定位差。見 RESULTS.md 第 9 節 |
| F1 源圖（11-30 加） | 完成 | 論文 Fig 4、Fig 7 的源圖；`manual/figs/fig_maps_*.png` |

看進度：

```bash
tail -f claude_experiments/demist_repro_20261127/logs/pretrain.log
```

- 每 100 步記一行：`step  ep  loss  秒/步（最近 100 步中位）  牆鐘分鐘  時間戳`。
- 有一步超過 30 秒，行尾會標 ⚠。多半是 Mac 睡著了。
- 每個 epoch 結束記一行 `EPOCH`，含驗證 loss 和「運算累計」時數（睡眠不算）。
- 每 5 個 epoch 存一次 `ckpt/pretrain/epXXX_stepYYYY.pt`。

Mac 睡眠（11-27 晚上真的發生過）：

- `caffeinate -i -w <訓練 pid>` 只擋「閒置睡眠」。
- **闔上螢幕還是會睡**。11-27 23:32 闔上後，Mac 每 15 分鐘醒 2 分鐘，醒來就過熱（Dark Wake Thermal Emergency）又睡回去。
- 所以訓練期間請讓螢幕開著。不要用軟體強制關掉睡眠：系統是因為過熱才睡的。
- 接外接螢幕、闔上筆電也可以（clamshell 模式），但**外接螢幕要一直開著**。
  外接螢幕關掉或待機，Mac 就會睡。11-28 08:16 外接螢幕打開後，速度回到每步 2.07 秒。
- 預算是步數，睡眠不會吃掉訓練量，只會讓完成時間往後延。
- 中斷了也沒關係：重跑同一個指令，它會從 `ckpt/pretrain/latest.pt` 接著跑。

查 Mac 有沒有睡過：

```bash
pmset -g log | grep -E "Entering Sleep|DarkWake from" | tail
```

記憶體洩漏與看守程式（11-28 發現）：

- 11-28 15:24，第 14,000 步：預訓練行程佔 65.6 GB。Mac 的 RAM 只有 51.5 GB，swap 用了 38.7 GB。
- 洩漏在 PyTorch 的 MPS 底層：30 GB 是很小的配置（MALLOC_TINY，28,656 個區塊）。
  Python 層沒有東西在累積。每步約漏 2.5 MB。
- 速度沒有變慢，因為漏掉的記憶體被換到 swap。
  但照這個速度，到 80,000 步要再多約 165 GB，超過磁碟剩下的 67 GB。
- 做法：`code/run_guard.sh` 在每個 epoch 存檔後量行程的記憶體（footprint）。超過 40 GB 就停掉、續跑。
  - 續跑從 `latest.pt` 接著跑（模型、優化器、步數都在裡面），只丟掉存檔後幾秒的步數。
  - 重啟後約 29 GB，每個 epoch 多約 4.8 GB，所以大約每 3 個 epoch 重啟一次，每次多花約 2 分鐘。
  - 唯一的程式改動：續跑時資料順序的種子改成 42 + epoch。不改的話，每次續跑都會重複第 0 個 epoch 的順序。
- 看守也負責預訓練結束後的評估：S1（最後存檔）→ 學習曲線 → 雙源（DEMIST）→ Localize-MI fold A → fold B
  → 對照檢查 C2、C7 → 合併 → stats。（11-29 00:06 換成第 3 版看守，加了雙源與對照檢查。）
  fold A、B 分兩個行程跑，也是為了洩漏：每個行程只漏一半。
- 要暫時讓出 GPU：建立 `logs/guard.pause`。看守會在下一次重啟時停住，等這個檔被刪掉才續跑。
- 第一次重啟（11-28 16:15，epoch 8 後）暫停了 11 分鐘：
  - 空檔試跑了微調（每人 1 個 session、6 個 trial、10 個 epoch）和 stats.py。兩個都正常跑完。
  - 單獨跑時，微調每步約 1.9 秒。之前跟預訓練一起跑，一步要 110 秒。
  - 重啟後記憶體從 68 GB 回到 28 GB。
- 看守約每 10 分鐘記一次記憶體，寫在 `logs/footprint.csv`。

看看守和評估跑到哪裡：

```bash
cat logs/pipeline.status
```

```bash
tail logs/guard.log
```

---

## 4. 資料夾

```
demist_repro_20261127/            （在 claude_experiments/ 底下，整個不進 git）
├── README.md                     這份說明書
├── PLAN.md                       事先定的標準 1–8、偏離表、修訂 1、修訂 2
├── STEPS.md                      照論文順序，每一步的對照表（論文／作者程式／我們）
├── RESULTS.md                    結果：8 條標準的判定、每張圖的數字、對照檢查、診斷、解讀
├── .venv/                        Python 環境（transformers 4.46.1，MPS 版 PyTorch）
├── code/                         所有程式（見第 5 節）
├── data/
│   ├── assets/                   頭模型、62 通道 leadfield、eLORETA W、座標
│   ├── ext_code/demist_repo/     作者 repo 的本機複本（沒有授權檔，只在本機用）
│   ├── ext_code/fx_bids.py       Localize-MI 作者的讀檔程式（沒有授權檔，只在本機用）
│   ├── ssvep_train.npy、ssvep_val.npy、sim_*.npy、sim_test_S1*.npy
│   ├── lmi/                      Localize-MI 準備好的資料（9 參數對齊，主要）
│   ├── lmi_noref/                同上，但 DEMIST 輸入不重新參考（對照 C2）
│   ├── sim_test_D2*.npy          雙源模擬測試集（Fig 5）
│   └── lmi_globalrescale/        舊的 7 參數對齊（留著比較）
├── ckpt/
│   ├── pretrain/                 v2 預訓練（每 5 epoch 一個存檔；最後一個 ep042_step80000.pt）
│   ├── finetune_fold{A,B}_ep0{10,50}.pt  Localize-MI 微調後的模型
│   └── pretrain_v1/              v1（停掉的那次）
├── logs/                         每個步驟的紀錄；guard.log、pipeline.status 是看守與自動評估的紀錄
├── manual/                       圖解版說明書：PDF、HTML 原稿、build_manual.py、figs/（數據圖）
└── results/                      CSV、圖、stats_summary.md、d1_*、f1_maps.npz
```

原始資料在 T7 外接碟：

- SSVEP：`/Volumes/Work/EEG_data/EEG_Tommy_shu/tsinghua_ssvep_benchmark/raw`
- Localize-MI：`/Volumes/Work/EEG_data/EEG_Tommy_shu/localize_mi/derivatives`

T7 沒掛載時，`r0`、`r1`、`a2` 會找不到檔案。

---

## 5. 每支程式做什麼

| 程式 | 對應論文 | 做什麼 | 輸出 | 時間 |
|---|---|---|---|---|
| `common.py` | — | 路徑、頭模型讀取、BEM、leadfield、eLORETA、MNE、指標 DLE／SD／AUC | — | — |
| `model_io.py` | — | 建模型（作者的程式）、leadfield 尺度、批次組裝 | — | — |
| `a0_assets.py` | §2.4.1 | 用 MNE-Python 在 Colin27 上算 62 通道 BEM leadfield 與 eLORETA W | `data/assets/` | 約 1 分 |
| `a1_simulate.py` | §2.4.1、§2.4.2 | 模擬訓練集（1–10 源）、S1 測試集 | `data/sim_*.npy` | 約 1 分 |
| `a2_ssvep.py` | §2.4.1 | SSVEP 解壓 → 100 Hz → 2 秒窗 | `data/ssvep_*.npy` | 約 10 分 |
| `p_pretrain.py` | §2.4.1 | 預訓練（80,000 步） | `ckpt/pretrain/` | 約 47 小時（螢幕開著） |
| `run_guard.sh` | — | 看守預訓練（記憶體洩漏時停掉續跑），結束後自動跑 S1、學習曲線、r2、stats | `logs/guard.log`、`logs/pipeline.status` | 跟預訓練一樣長，再加評估 |
| `s1_baselines.py` | Fig 2B | MNE、eLORETA 在 S1 | `results/s1_baselines*.csv` | 約 5 分 |
| `s1_eval.py` | Fig 2B | DEMIST 在 S1 | `results/s1_demist_*.csv` | 約 5 分（`--sub 2` 約 40 秒） |
| `r0_lmi_prep.py` | §2.4.1 | Localize-MI 電極對齊到 Colin27、256 通道 leadfield、真值 | `data/lmi/` | 約 35 分 |
| `r1_baselines.py` | Fig 6 | MNE、dSPM、eLORETA 在 Localize-MI；`--lcmv` 加 LCMV（Colin27 另做 20 種 reg） | `results/r1_baselines*.csv`、`r1_lcmv_sweep.csv` | 約 5–15 分；加 LCMV 約 30 分 |
| `r0_noref.py` | — | 對照 C2：Localize-MI 的 DEMIST 輸入不重新參考（作者程式的做法） | `data/lmi_noref/` | 約 1 分 |
| `a3_dual.py` | §2.4.2、Fig 5 | 雙源模擬測試集（5 種組合 × 100 對 × 7 個 SNR） | `data/sim_test_D2*.npy` | 約 1 分 |
| `s2_dual.py` | Fig 5 | 雙源：`baselines`（MNE、eLORETA）或 `demist <ckpt>` | `results/s2_*.csv` | 基線約 30 秒；DEMIST 約 3 分 |
| `r3_variants.py` | — | 對照 C7：session 源功率的三種算法（用存好的微調模型） | `results/r3_variants.csv` | 約 20 分 |
| `r2_demist_lmi.py` | Fig 6、Fig S4 | DEMIST zero-shot、微調、評估 | `results/r2_demist_lmi.csv` | 約 11 小時（每步 1.9 秒） |
| `stats.py` | — | 統計檢定、判定標準 1–8、畫圖 | `results/stats_summary.md`、`fig_*.png` | 1 分 |
| `d1_lmi_sanity.py` | —（論文沒有） | 診斷 D1：答案已知的輸入（模擬式正弦、真背景＋假脈衝、只有背景）走 Localize-MI 同一條流程，DEMIST 與 eLORETA 都跑 | `results/d1_lmi_sanity*.csv`、`d1_lmi_maps.npz` | 約 45 分（第一次要讀 8 kHz epoch；之後用 `data/d1_cache.pkl`） |
| `d1b_paths.py` | —（論文沒有） | 診斷 D1b：eLORETA 四條評估路徑（每 trial 算功率／先平均／丟壞通道）；DEMIST 先平均 | `results/d1b_paths.csv` | 約 5 分（要先有 `data/d1_cache.pkl`） |
| `d2_objective_optimum.py` | —（論文沒有） | 診斷 D2：DEMIST 的 loss 的公式解（三種 leadfield 單位讀法）在 S1、Localize-MI 的定位；`--loss` 比 DEMIST 與最佳解的 loss | `results/d2_*.csv` | CPU 約 10 分；`--loss` 約 10 分 |
| `f1_maps.py` | Fig 4、Fig 7 | 源圖用的源功率（S1 的淺、深各一點；Localize-MI 的 sub-01、sub-05 各一個 session） | `results/f1_maps.npz` | 約 3 分 |
| `s1_snr_probe.py` | — | 試四種 SNR 定義（修訂 1 的依據） | `results/s1_snr_probe.csv` | — |
| `manual_figs.py` | — | 圖解版說明書的數據圖（頭模型、leadfield、嫌疑地圖、基線、訓練進度） | `manual/figs/` | 約 1 分 |

---

## 6. 怎麼從頭跑一次

全部在 `code/` 資料夾裡跑：

```bash
cd ~/Desktop/EEG_Tommy_shu/claude_experiments/demist_repro_20261127/code
```

準備（只跑一次）：

```bash
../.venv/bin/python a0_assets.py
../.venv/bin/python a1_simulate.py
../.venv/bin/python a2_ssvep.py
../.venv/bin/python r0_lmi_prep.py
```

預訓練（背景跑，讓 Mac 不睡）：

```bash
nohup ../.venv/bin/python p_pretrain.py --max_steps 80000 > ../logs/pretrain.stdout 2>&1 &
echo $! > ../logs/pretrain.pid
```

接著啟動看守（記憶體洩漏時停掉續跑；預訓練結束後自動跑下面「預訓練結束後」那幾步）：

```bash
nohup caffeinate -i ./run_guard.sh >> ../logs/guard.log 2>&1 &
```

基線（跟預訓練同時跑也可以）：

```bash
../.venv/bin/python s1_baselines.py ""
../.venv/bin/python s1_baselines.py _dB
../.venv/bin/python r1_baselines.py --fwd colin
../.venv/bin/python r1_baselines.py --fwd colin --win peak
../.venv/bin/python r1_baselines.py --fwd indiv
../.venv/bin/python r1_baselines.py --fwd indiv --win peak
../.venv/bin/python r1_baselines.py --fwd colin --lcmv
../.venv/bin/python r1_baselines.py --fwd indiv --lcmv
../.venv/bin/python r0_noref.py
../.venv/bin/python a3_dual.py
../.venv/bin/python s2_dual.py baselines
```

預訓練結束後（看守會自動跑；手動跑的話，`<ckpt>` 換成 `ckpt/pretrain/` 裡最後一個 `ep*.pt`）：

```bash
../.venv/bin/python s1_eval.py <ckpt>
../.venv/bin/python s2_dual.py demist <ckpt>
../.venv/bin/python r2_demist_lmi.py <ckpt> --folds A --out r2_demist_lmi_A.csv
../.venv/bin/python r2_demist_lmi.py <ckpt> --folds B --out r2_demist_lmi_B.csv
../.venv/bin/python r2_demist_lmi.py <ckpt> --lmi ../data/lmi_noref --folds --out r2_demist_lmi_noref.csv
../.venv/bin/python r3_variants.py <ckpt>
../.venv/bin/python d1_lmi_sanity.py <ckpt> ../ckpt/finetune_foldA_ep010.pt
../.venv/bin/python f1_maps.py <ckpt> ../ckpt/finetune_foldA_ep010.pt
../.venv/bin/python d1b_paths.py <ckpt> ../ckpt/finetune_foldA_ep010.pt
../.venv/bin/python d2_objective_optimum.py
../.venv/bin/python d2_objective_optimum.py --loss <ckpt> ../ckpt/finetune_foldA_ep010.pt
```

兩個 r2 檔合併成 `results/r2_demist_lmi.csv`（zero-shot 用 fold A 那次；做法見 `run_guard.sh` 最後一段），再跑：

```bash
../.venv/bin/python stats.py ../results/s1_demist_<ckpt 名稱>.csv ../results/r2_demist_lmi.csv
```

---

## 7. 參數對照：論文、作者程式、我們

記號：✓ 一樣；≈ 做法不同但目標一樣；✗ 不一樣（原因在第 8 節）；? 論文和程式都沒寫。

### 7.1 模型

| 項目 | 論文 | 作者程式 | 我們 | |
|---|---|---|---|---|
| 架構 | 雙流 transformer＋自迴歸 decoder | `eeg_sl/models` | 直接 import 作者的模型程式 | ✓ |
| 大小 | — | d_model 256、FF 1024、8 頭、6 層、K = 150 | 同 | ✓ |
| 參數量 | — | 15.25 M | 15.25 M | ✓ |
| 電極位置嵌入 | 3D 座標 MLP | `Learned` | `Learned` | ✓ |
| 損失 | ‖Φ − LŜ‖² + α·Tr(ŜᵀWŜ) | MSE 平均 + 0.1 × mean(JᵀWJ) | 同（作者的程式算） | ✓ |
| α | 「超參數」 | 0.1 | 0.1 | ✓ |
| eLORETA W | eLORETA 迭代 | 附件（沒公開） | 自己算（向量版，α = 0.05 相對 trace，23 次收斂） | ≈ |

### 7.2 預訓練

| 項目 | 論文 | 作者程式 | 我們 | |
|---|---|---|---|---|
| 優化器 | AdamW | HF Trainer 的 AdamW（β 0.9/0.999、eps 1e-8） | 同 | ✓ |
| 學習率 | 1e-4 | 1e-4，固定（constant_with_warmup，warmup 0） | 同 | ✓ |
| weight decay | 0.01 | 0.01；名字含 bias 的參數不 decay | 同（v2 起） | ✓ |
| batch | 16 | 16 | 16 | ✓ |
| 精度 | — | bf16 | bf16（MPS autocast） | ✓ |
| 梯度裁切 | — | 1.0（HF 預設） | 1.0 | ✓ |
| 初始化 | — | 所有 dim > 1 的參數 Xavier uniform | 同（v2 起） | ✓ |
| 種子 | — | 42（HF 預設） | 42 | ✓ |
| 長度 | 80 epoch；圖用 step 467,568 | 同 | 80,000 步（約 47 小時運算，約作者的 17 %） | ✗ |

### 7.3 資料與模擬

| 項目 | 論文 | 作者程式 | 我們 | |
|---|---|---|---|---|
| 真實 EEG | resting 546 session、BCI 35 人、epilepsy 8 人 | 設定檔只開 SSVEP；但 step 數顯示四組都有 | Tsinghua SSVEP Benchmark 35 人 | ✗ |
| BCI 窗數 | 23,760 | — | 25,200（35 人 × 720） | ≈ |
| 模擬源數 | 1–10 | 單源、雙源、多源三個檔 | 單源、雙源、3–10 源各 1/3 | ✓ |
| 模擬頻率 | 6–20 Hz | 實際是 10 Hz（MODEL_CARD 第 4 點） | 10 Hz | ✓ 照實際 |
| 模擬方向 | 皮質法向 | — | 皮質法向 | ✓ |
| 模擬通道 | 64 | 64 → 去掉 CB1、CB2 → 62 | 62 | ✓ |
| 模擬窗數 | 6,960 | — | 6,960（另有驗證 300） | ✓ |
| 取樣、窗長 | 100 Hz、2 秒、200 點 | 同 | 同 | ✓ |
| 正規化 | — | 每窗一個全域 z-score | 同 | ✓ |
| 參考 | — | MODEL_CARD：不重新參考 | 平均參考（leadfield 也是） | ✗ 刻意 |
| 切分 | 受試者層級 90/10 | — | S1–S32 訓練、S33–S35 驗證 | ✓ |
| 頭模型 | Colin27 BEM（FieldTrip） | 附件沒公開 | MNE-Python 3 層 BEM，用頭模型內的表面，導電率 0.3/0.006/0.3 | ≈ |
| 源點 | 5,003 | 5,003 | 5,003 | ✓ |
| leadfield 單位 | — | 沒公開 | 全部除以同一個常數 | ? |

### 7.4 單源模擬測試（S1，Fig 2B）

| 項目 | 論文 | 作者程式 | 我們 | |
|---|---|---|---|---|
| 源點 | 68 ROI × 10 點 | MODEL_CARD：SNR 16 有 676 筆 | 68 ROI × 10 點，2 個 ROI 只有 8 點 → 每個 SNR 676 筆 | ✓ |
| SNR | 0.2、0.5、1、2、4、8、16「dB」 | — | 同樣 7 個數，當線性功率比（主要）；dB 讀法當次要 | ≈ 修訂 1 |
| 雜訊 | 高斯白雜訊 | — | 同，平均參考 | ✓ |
| 檢定 | 配對 Wilcoxon，Holm 跨 7 個 SNR | — | 同 | ✓ |

### 7.5 Localize-MI（Fig 6）

| 項目 | 論文 | 作者程式 | 我們 | |
|---|---|---|---|---|
| 資料 | 7 人、256 通道、8 kHz | `load_bids` 讀公開 epochs | 同 | ✓ |
| DEMIST 輸入窗 | 「−300 到 +50 ms」 | 重取樣到 1000 Hz，取最後 200 點 | 同 → 實際是 −190 到 +10 ms（公開 epochs 只到 +10 ms） | ✓ 同程式 |
| 電極對齊 | 「traditional」 | `use_elect_align_method: traditional`（程式沒公開） | 9 參數 ICP（旋轉、平移、各軸縮放）＝ FieldTrip 的 traditional | ≈（v2 起） |
| 源空間 | Colin27 皮質 5,003 點 | surface | 同 | ✓ |
| 平均參考 | 有 | MODEL_CARD：不重新參考 | 有 | ≈ 照論文 |
| 微調受試者 | sub-01–04 微調，7 人都評估 | 同 | 同；另做 fold B（sub-05–07 微調，評估 sub-01–04） | ✓ |
| 微調 epoch | 10 | 50 | 50 epoch 的排程，第 10、50 個 epoch 各評估 | ✓ 兩種都有 |
| 微調設定 | — | batch 6、lr 5e-5、wd 0、線性遞減、跨受試者混批、bf16 | 同（v2 起） | ✓ |
| 評估單位 | 沒寫 | 每個 trial 存一份源估計 | 每個 session：trial 的源功率平均 | ? |

### 7.6 基線方法

| 項目 | 論文 | 我們 | |
|---|---|---|---|
| MNE、dSPM | MNE-Python 預設（λ² = 1/9、depth 0.8、loose 0.2） | 同；但 Colin27 版的源空間是 discrete，只能 loose = 1 | ≈ |
| eLORETA | α = 0.05 相對 trace | λ² = 0.05 | ✓ |
| 雜訊共變異 | −250 到 −50 ms，自動正則化 | 同 | ✓ |
| 平均參考 | 有 | 有 | ✓ |

### 7.7 指標

| 指標 | 論文 Table 1 | 作者評估程式（MODEL_CARD） | 我們 |
|---|---|---|---|
| DLE | 估計峰值到真值的距離 | 峰值 = sum_t \|j\|² 最大的點 | 同 |
| SD | 權重 = 功率 P | 權重 = P² | 主要用 P²（欄位 `sd`）；另存 P（欄位 `sd_p`） |
| AUC | ROC 曲線下面積 | 真值 20 mm 內的源點當正例 | 同 |
| DLE 下限 | — | — | 真值到最近源點的距離（欄位 `floor`） |

---

## 8. 一定對不齊的地方

1. **預訓練資料**。論文用了三組真實資料。resting 與 epilepsy 不公開，我們只有 SSVEP。
   作者的 step 數顯示每個 epoch 約 14.7 萬窗。我們每個 epoch 只有 3 萬窗。
2. **預訓練長度**。論文的圖用 step 467,568。我們跑 80,000 步，約 17 %。
3. **leadfield 的單位（最大的未知數）**。
   - 損失 = 重建誤差 + 0.1 × 正則項。leadfield 放大 c 倍，正則項的影響變小 c² 倍。
   - 作者的 leadfield 檔沒公開，單位不知道。
   - 如果是 SI 單位：正則項幾乎沒作用。
   - 如果是 FieldTrip 毫米單位：正則項比我們強約 53 倍，接近標準 eLORETA。
   - 我們選中間：62 通道那組的 trace(LW⁻¹Lᵀ)/C = 1。
   - 細節在 `PLAN.md` 修訂 2 第 6 點。
4. **頭模型軟體**。論文用 FieldTrip。我們沒有 MATLAB，改用 MNE-Python。
   跟頭模型內附的 leadfield 比，相關中位 0.967。
5. **參考**。我們把 EEG 和 leadfield 都做平均參考，讓兩邊一致。
   作者的 leadfield 參考方式不明。
6. **電極對齊**。作者的對齊程式沒公開。我們自己實作同一種 9 參數轉換。

---

## 9. 論文和作者程式自己不一致的地方

| 項目 | 論文說 | 程式或 MODEL_CARD 說 |
|---|---|---|
| 預訓練資料 | 三組真實資料＋模擬 | MODEL_CARD：只有 SSVEP＋模擬；但 step 數只對得上四組都有 |
| 通道數 | 64 | 62（去掉 CB1、CB2） |
| BCI 資料引用 | BETA（70 人） | 35 人、64 通道是 Tsinghua Benchmark |
| 模擬頻率 | 6–20 Hz | 實際 10 Hz（設定寫錯欄位） |
| 微調 epoch | 10 | 50 |
| 微調受試者 | 7 人都評估 | sub-01–04 在微調時看過 |
| 源空間 | — | finetune.yaml 用 surface，inference.yaml 用 volume |
| SD 權重 | Table 1：P | 評估程式：P² |
| S1 筆數 | 4,760 | 676 / SNR（= 4,732） |
| Localize-MI 窗 | epoch −300 到 +50 ms | 公開 epochs 是 −250 到 +10 ms；程式取 −190 到 +10 ms |
| Localize-MI 的參考 | 重新參考到平均 | MODEL_CARD 與 `load_bids`：DEMIST 的輸入不重新參考 |
| 管線 2 的頭模型 | 「MNI152 leadfield」 | 資料集的 forward 是個人 MRI 做的（源空間受試者 s1，每人有 anat 資料夾） |
| 管線 2 的 DEMIST | 資料集的 leadfield「直接」餵給 DEMIST | `use_personalized_leadfield` 的源點位置還是 5,003 點，跑不起來；MODEL_CARD 第 3 點：只適用 Colin27 5,003 點 |
| Fig 6 的 Holm | 跨 5 個基線 | 論文自己列了 6 個基線 |

照論文順序、一步一步的對照表在 [STEPS.md](STEPS.md)（11-28 加）。

---

## 10. 目前的結果

### 10.1 單源模擬的基線（S1，修訂 2 之後）

DLE 中位數（mm），SNR 當線性功率比：

| SNR | 0.2 | 0.5 | 1 | 2 | 4 | 8 | 16 |
|---|---|---|---|---|---|---|---|
| MNE | 90.2 | 37.4 | 24.9 | 22.1 | 21.6 | 21.5 | 21.2 |
| eLORETA | 48.0 | 21.2 | 15.0 | 9.8 | 5.3 | 0.0 | 0.0 |
| 論文 | MNE 約 94 → 22；eLORETA 高 SNR 約 0、低 SNR 上升 | | | | | | |

- MNE 跟論文吻合（22 → 94 mm）。
- eLORETA 在 SNR 8、16 是 0 mm，也吻合。
- 這兩點支持「論文的 SNR 其實是線性比」（修訂 1）。

### 10.2 Localize-MI 的基線：為什麼比論文差

兩個因素交叉：頭模型（Colin27 模板／資料集附的個人頭模型）× 時間窗（200 點窗／刺激假影峰值 ±2 ms）。
每格是 61 個 session 的中位數，三個數字依序是 MNE／dSPM／eLORETA。SD 用 P² 權重。

| 頭模型 | 時間窗 | DLE（mm） | SD（mm） | AUC | DLE 下限 |
|---|---|---|---|---|---|
| **論文 Fig 6** | 沒寫 | **~27／~19／~25** | **~49／~49／~51** | **~0.94／~0.93／~0.91** | — |
| Colin27（7 參數對齊） | 200 點 | 39.1／25.5／35.9 | 52.1／41.8／50.8 | 0.73／0.98／0.86 | 8.7 |
| Colin27（7 參數對齊） | 峰值 ±2 ms | 33.7／21.8／32.7 | 38.6／31.6／37.9 | 0.87／0.98／0.94 | 8.7 |
| **Colin27（9 參數，主要）** | **200 點** | **38.1／25.2／35.6** | **50.8／41.5／50.2** | **0.73／0.98／0.87** | **8.8** |
| Colin27（9 參數） | 峰值 ±2 ms | 35.5／22.6／33.4 | 37.7／31.4／37.9 | 0.87／0.98／0.94 | 8.8 |
| 個人頭模型（8,196 點） | 200 點 | 27.4／23.2／28.1 | 47.8／33.8／45.1 | 0.83／0.92／0.92 | 2.2 |
| 個人頭模型（8,196 點） | 峰值 ±2 ms | 26.1／21.2／26.4 | 31.0／27.0／29.0 | 0.92／0.94／0.95 | 2.2 |

判讀：

- **基線方法沒有訓練**。它們比論文差，跟「還沒訓練完」無關。
- **SD 的落差來自公式**。改用作者的 P² 權重後，Colin27＋200 點窗的 SD 從 67–78 mm 降到 41–51 mm，
  接近論文的 49–51。
- **DLE 的落差主要來自頭模型**。
  - 同樣用 200 點窗：Colin27 模板 38／25／36 mm，個人頭模型 27／23／28 mm，差 2–11 mm。
  - 原因：個人頭模型的皮質和接點在同一個 MRI 裡，真值離最近源點只有 2.2 mm。
    Colin27 是別人的大腦，真值離最近源點有 8.8 mm。
  - 時間窗是次要的：換成峰值窗，DLE 再少 1–3 mm。
  - 對齊方式影響很小：7 參數換成 9 參數，DLE 只差 0.3–1.8 mm。
- **論文的基線最像「個人頭模型」**。DLE、AUC 最接近；時間窗分不出來
  （DLE、AUC 偏向峰值窗，SD 偏向 200 點窗）。
  個人頭模型＋峰值窗的結果，跟 eye_fiducials 專案 f2 逐 session 相同。
- **這代表什麼**：論文的 DEMIST 輸入是 Colin27 模板（finetune.yaml：surface、traditional）。
  如果基線用個人頭模型，兩者就不是同一種輸入，跟論文寫的「All methods received identical input」不一致。
  這種不一致對 DEMIST 不利，因為模板本身就有約 9 mm 的下限。
- **我們的判定**：標準 5–7 用同一種輸入（Colin27、200 點窗）比較，這是公平的比較。
  「論文式基線」（個人頭模型）另外報，用來對照論文的數字。
- 程式錯誤紀錄：個人頭模型第一次算錯座標框（源點在 head 框、真值在 MRI 框），DLE 被高估。
  已修正。錯的結果放在 `results/_wrong_frame/`，不要用。

### 10.3 DEMIST（11-30，完整結果在 [RESULTS.md](RESULTS.md)）

| | 我們 | 論文 |
|---|---|---|
| S1 DLE 中位（7 個 SNR） | 24.5–29.0 mm，跟 SNR 無關 | 約 8–10 mm，跟 SNR 無關 |
| 各 ROI 對 eLORETA（贏／輸／沒差別） | 0／48／20 | 29／18／21 |
| 雙源 SD 對 eLORETA（35 格中 DEMIST 贏） | 27 | 28 |
| 雙源 AUC 對 eLORETA（贏／輸／沒差別） | 7／26／2 | 15／17／3 |
| Localize-MI DLE（微調 10 輪） | 90.5 mm | 約 21 mm |
| Localize-MI AUC（微調 10 輪） | 0.44 | 約 0.98 |
| 8 條標準 | 成立 3、8；不成立 1、2、4、5、6、7 | — |

- 學習曲線（S1 子集）：48.4 mm（9,375 步）→ 25.6 mm（80,000 步），還在降，但越來越慢。
- 照事先的約定，判讀寫「可能是訓練不足」。Localize-MI 的失敗比 S1 嚴重得多，原因的檢查見 RESULTS.md 第 8–10 節。
- 舊的快速檢查：v1 第 4 個 epoch DLE 40–57 mm；v2 第 5 個 epoch 45–52 mm（每 ROI 2 點）。

---

## 11. 怎麼判讀

八條標準寫在 `PLAN.md`，事先定好，之後不改文字：

| # | 內容 | 資料 |
|---|---|---|
| 1 | DEMIST 各 SNR 的 DLE 中位在 8–10 ± 5 mm，而且持平 | S1 |
| 2 | SNR ≤ 4：DEMIST 顯著低於 eLORETA | S1 |
| 3 | SNR 8、16：eLORETA 顯著低於 DEMIST | S1 |
| 4 | 每個 SNR：DEMIST 顯著低於 MNE | S1 |
| 5 | DLE 中位 21 ± 5 mm，跟三個基線沒有顯著差別 | Localize-MI |
| 6 | SD 顯著低於三個基線（P² 權重） | Localize-MI |
| 7 | AUC 顯著高於三個基線 | Localize-MI |
| 8 | zero-shot 的 DLE 比 MNE、eLORETA 差 | Localize-MI |

- 主要比較：同一種輸入（Colin27、200 點窗、同一組電極、同一個真值）。這是公平的比較。
- 另外報：DEMIST 對「論文式基線」（個人頭模型；200 點窗與峰值窗各一組）。這是論文實際可能的比較。
- 每條寫「成立／不成立／無法判定」。
- 不成立時，如果原因可能是訓練不足，就寫「可能是訓練不足」，不寫「論文錯」。

---

## 12. 常見問題

**Q：基線比論文差那麼多，是還沒訓練完嗎？**
不是。MNE、dSPM、eLORETA 是固定公式，不需要訓練。落差來自兩件事：
SD 公式（已改成作者用的 P²），以及頭模型（論文的基線數字最像用資料集附的個人頭模型，我們主要用 Colin27 模板）。
見 10.2 節。

**Q：為什麼重跑預訓練？**
比對作者的 `scripts/train.py` 後發現兩個差別：
作者用 Xavier 初始化，而且 bias 不做 weight decay。我們 v1 沒有。
v1 只跑了 48 小時中的 5 小時，這時重跑損失最小。v1 留在 `ckpt/pretrain_v1/`。

**Q：DEMIST 的結果會受訓練長度影響嗎？**
會。我們的步數約是作者的 17 %，資料量約是作者每個 epoch 的 1/5。
但診斷 D2 顯示，在我們的 leadfield 單位下，「練得越多」會把模型推向一個噪音大時定位差的解（RESULTS.md 第 9.3 節）。
所以只靠多練，不一定會到論文的數字。

**Q：DEMIST 在 Localize-MI 為什麼失敗？是程式寫錯嗎？**
不是程式錯：同樣的模擬源放進 Localize-MI 的幾何，DEMIST 跟 S1 一樣是 27 mm。
失敗有兩層。第一，評估算法：每個 trial 的窗大多是背景，這樣算連 eLORETA 也失敗；基線靠先平均 trial 才成功。
第二，DEMIST 本身：先平均之後，它還是找不到刺激點的短脈衝。另外，在我們的 leadfield 單位下，訓練目標的最佳解本身就定位差。
細節在 RESULTS.md 第 9、10 節。

**Q：中途當掉怎麼辦？**
重跑 `p_pretrain.py`。它會從 `ckpt/pretrain/latest.pt` 接著跑，累計時間也會接著算。

**Q：可以把作者的程式或 fx_bids.py 傳給別人嗎？**
不行。兩者都沒有授權檔，只在本機使用。`claude_experiments/` 不進 git。

---

## 13. 資料來源與授權

| 東西 | 來源 | 授權／注意 |
|---|---|---|
| DEMIST 程式 | github.com/CCHENYUCHI/DEMIST-EEG-Source-Localization | 沒有授權檔，只在本機用 |
| Colin27 頭模型 | EEGLAB（github.com/sccn/eeglab） | 引用 Holmes et al. 1998 |
| Tsinghua SSVEP Benchmark | bci.med.tsinghua.edu.cn（Wang et al. 2016） | 照原網站條款 |
| Localize-MI | Mikulan et al., Scientific Data 7, 127 (2020) | 公開資料集；引用原論文 |
| fx_bids.py | github.com/iTCf/mikulan_et_al_2020 | 沒有授權檔，只在本機用 |
