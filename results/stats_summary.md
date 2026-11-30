
## S1 linear：DLE 中位（mm）
|   snr |   DEMIST |   MNE |   eLORETA |
|------:|---------:|------:|----------:|
|   0.2 |     29   |  90.2 |      48   |
|   0.5 |     25.5 |  37.4 |      21.2 |
|   1   |     24.5 |  24.9 |      15   |
|   2   |     26.1 |  22.1 |       9.8 |
|   4   |     27.4 |  21.6 |       5.3 |
|   8   |     27.3 |  21.5 |       0   |
|  16   |     28.1 |  21.2 |       0   |

DEMIST vs eLORETA（Holm）：DEMIST 較低 p = 0.2:3e-17, 0.5:1, 1:1, 2:1, 4:1, 8:1, 16:1；DEMIST 較高 p = 0.2:1, 0.5:1, 1:2.8e-13, 2:3.7e-67, 4:4.6e-108, 8:7.5e-111, 16:1.2e-111

DEMIST vs MNE（Holm）：DEMIST 較低 p = 0.2:5.4e-58, 0.5:1.6e-24, 1:4.4e-06, 2:1, 4:1, 8:1, 16:1；DEMIST 較高 p = 0.2:1, 0.5:1, 1:1, 2:0.099, 4:1.6e-12, 8:2e-20, 16:4.8e-29

標準 1（中位 8–10 ± 5 mm 且持平 ≤ 5 mm 範圍）：不成立（24.5–29.0 mm）
標準 2（≤ 4 時 DEMIST < eLORETA）：不成立
標準 3（8、16 時 eLORETA < DEMIST）：成立
標準 4（每個 SNR DEMIST < MNE）：不成立

## S1 各 ROI（論文 Fig 3）：DEMIST 顯著較好 0 個、eLORETA 顯著較好 48 個、無差 20 個（論文 29／18／21）
深度中位（mm）：eLORETA 20.5、無差 43.8
每個 ROI 的配對數：56–70；細節 results/s1_roi.csv

## 雙源（論文 Fig 5）：35 格（5 種組合 × 7 個 SNR）中顯著較好的格數
AUC vs MNE：DEMIST 較好 11、MNE 較好 21、無差 3（論文 DEMIST／基線／無差 = 33／?／?）
AUC vs eLORETA：DEMIST 較好 7、eLORETA 較好 26、無差 2（論文 DEMIST／基線／無差 = 15／17／3）
SD vs MNE：DEMIST 較好 23、MNE 較好 7、無差 5（論文 DEMIST／基線／無差 = 33／?／?）
SD vs eLORETA：DEMIST 較好 27、eLORETA 較好 4、無差 4（論文 DEMIST／基線／無差 = 28／?／?）

各組合的中位（7 個 SNR 合併）
|          |   ('sd', 'DEMIST') |   ('sd', 'MNE') |   ('sd', 'eLORETA') |   ('auc', 'DEMIST') |   ('auc', 'MNE') |   ('auc', 'eLORETA') |
|:---------|-------------------:|----------------:|--------------------:|--------------------:|-----------------:|---------------------:|
| 近淺     |             38.33  |          47.14  |              55.184 |               0.985 |            0.993 |                0.997 |
| 遠淺     |             32.66  |          44.864 |              51.203 |               0.966 |            0.979 |                0.985 |
| 遠跨深度 |             36.644 |          43.927 |              49.285 |               0.622 |            0.623 |                0.657 |
| 近深     |             69.927 |          72.618 |              72.084 |               0.406 |            0.57  |                0.9   |
| 遠深     |             61.974 |          64.002 |              64.156 |               0.355 |            0.423 |                0.536 |

## S1 dB：DLE 中位（mm）
|   snr |   DEMIST |   MNE |   eLORETA |
|------:|---------:|------:|----------:|
|   0.2 |     25.4 |  24.9 |      14.5 |
|   0.5 |     25.4 |  24.8 |      13.7 |
|   1   |     25.8 |  23.7 |      13.1 |
|   2   |     26   |  22.8 |      12.1 |
|   4   |     27.3 |  22.3 |       8.6 |
|   8   |     27.5 |  21.6 |       2.4 |
|  16   |     27.7 |  21.2 |       0   |

DEMIST vs eLORETA（Holm）：DEMIST 較低 p = 0.2:1, 0.5:1, 1:1, 2:1, 4:1, 8:1, 16:1；DEMIST 較高 p = 0.2:6.7e-18, 0.5:6.3e-19, 1:1.3e-23, 2:4.8e-44, 4:2.5e-82, 8:2.6e-111, 16:2.6e-111

DEMIST vs MNE（Holm）：DEMIST 較低 p = 0.2:0.012, 0.5:0.00029, 1:0.27, 2:1, 4:1, 8:1, 16:1；DEMIST 較高 p = 0.2:1, 0.5:1, 1:1, 2:1, 4:0.00034, 8:5.5e-19, 16:3.5e-29

標準 1（中位 8–10 ± 5 mm 且持平 ≤ 5 mm 範圍）：不成立（25.4–27.7 mm）
標準 2（≤ 4 時 DEMIST < eLORETA）：不成立
標準 3（8、16 時 eLORETA < DEMIST）：成立
標準 4（每個 SNR DEMIST < MNE）：不成立

## Localize-MI：每 session 中位（mm／AUC；SD 權重 P²，SD_P 權重 P）
| method          |    dle |     sd |   sd_p |   auc |
|:----------------|-------:|-------:|-------:|------:|
| DEMIST          | 90.46  | 89.85  | 88.973 | 0.439 |
| DEMIST_ep50     | 96.341 | 89.279 | 87.34  | 0.452 |
| DEMIST_heldout  | 82.747 | 89.228 | 88.462 | 0.403 |
| DEMIST_zeroshot | 80.89  | 89.032 | 88.912 | 0.303 |
| LCMV            | 30.666 | 78.252 | 81.209 | 0.891 |
| MNE             | 38.122 | 50.818 | 78.215 | 0.732 |
| dSPM            | 25.205 | 41.487 | 67.082 | 0.978 |
| eLORETA         | 35.604 | 50.151 | 75.617 | 0.873 |

真值到最近 Colin27 源點的距離（DLE 下限）：中位 8.8 mm

### 同輸入基線：DEMIST（配對 Wilcoxon 雙尾、Holm）
dle: vs MNE 差中位 +42.5，session p 2.8e-07，7 人 p 0.047；vs dSPM 差中位 +53.4，session p 2.7e-09，7 人 p 0.047；vs eLORETA 差中位 +42.4，session p 1.9e-07，7 人 p 0.047
sd: vs MNE 差中位 +28.5，session p 1e-07，7 人 p 0.047；vs dSPM 差中位 +43.3，session p 6e-11，7 人 p 0.047；vs eLORETA 差中位 +30.1，session p 5.6e-09，7 人 p 0.047
auc: vs MNE 差中位 -0.201，session p 5.2e-07，7 人 p 0.047；vs dSPM 差中位 -0.482，session p 4.7e-11，7 人 p 0.047；vs eLORETA 差中位 -0.282，session p 1.4e-08，7 人 p 0.047

### 同輸入基線：DEMIST_ep50（配對 Wilcoxon 雙尾、Holm）
dle: vs MNE 差中位 +47.2，session p 1.1e-06，7 人 p 0.047；vs dSPM 差中位 +62.5，session p 4.1e-09，7 人 p 0.047；vs eLORETA 差中位 +46.9，session p 3.1e-07，7 人 p 0.047
sd: vs MNE 差中位 +27.1，session p 1.7e-07，7 人 p 0.047；vs dSPM 差中位 +41.4，session p 7e-11，7 人 p 0.047；vs eLORETA 差中位 +27.7，session p 8.2e-09，7 人 p 0.047
auc: vs MNE 差中位 -0.168，session p 4.8e-06，7 人 p 0.047；vs dSPM 差中位 -0.455，session p 6.7e-11，7 人 p 0.047；vs eLORETA 差中位 -0.257，session p 8.3e-08，7 人 p 0.047

### 同輸入基線：DEMIST_heldout（配對 Wilcoxon 雙尾、Holm）
dle: vs MNE 差中位 +42.5，session p 1.1e-06，7 人 p 0.047；vs dSPM 差中位 +48.5，session p 4.3e-09，7 人 p 0.047；vs eLORETA 差中位 +40.1，session p 2.6e-07，7 人 p 0.047
sd: vs MNE 差中位 +31.9，session p 1e-07，7 人 p 0.047；vs dSPM 差中位 +44.7，session p 6.3e-11，7 人 p 0.047；vs eLORETA 差中位 +33.5，session p 6.4e-09，7 人 p 0.047
auc: vs MNE 差中位 -0.256，session p 2.9e-07，7 人 p 0.047；vs dSPM 差中位 -0.483，session p 4.7e-11，7 人 p 0.047；vs eLORETA 差中位 -0.33，session p 1.8e-08，7 人 p 0.047

### 同輸入基線：DEMIST_zeroshot（配對 Wilcoxon 雙尾、Holm）
dle: vs MNE 差中位 +24.5，session p 2e-05，7 人 p 0.11；vs dSPM 差中位 +36.7，session p 1.1e-08，7 人 p 0.047；vs eLORETA 差中位 +21.2，session p 2.4e-06，7 人 p 0.062
sd: vs MNE 差中位 +34.5，session p 6.6e-09，7 人 p 0.047；vs dSPM 差中位 +44.8，session p 7e-11，7 人 p 0.047；vs eLORETA 差中位 +33.2，session p 2e-09，7 人 p 0.047
auc: vs MNE 差中位 -0.209，session p 3.3e-08，7 人 p 0.047；vs dSPM 差中位 -0.564，session p 4.5e-11，7 人 p 0.047；vs eLORETA 差中位 -0.28，session p 2e-09，7 人 p 0.047

### 同輸入基線＋LCMV（Holm 跨 4 個）：DEMIST（配對 Wilcoxon 雙尾、Holm）
dle: vs MNE 差中位 +42.5，session p 2.8e-07，7 人 p 0.062；vs dSPM 差中位 +53.4，session p 3.7e-09，7 人 p 0.062；vs eLORETA 差中位 +42.4，session p 2.8e-07，7 人 p 0.062；vs LCMV 差中位 +50.8，session p 2.8e-07，7 人 p 0.062
sd: vs MNE 差中位 +28.5，session p 1.1e-07，7 人 p 0.062；vs dSPM 差中位 +43.3，session p 8e-11，7 人 p 0.062；vs eLORETA 差中位 +30.1，session p 8.4e-09，7 人 p 0.062；vs LCMV 差中位 +9.34，session p 1.1e-07，7 人 p 0.062
auc: vs MNE 差中位 -0.201，session p 5.2e-07，7 人 p 0.062；vs dSPM 差中位 -0.482，session p 6.3e-11，7 人 p 0.062；vs eLORETA 差中位 -0.282，session p 1.4e-08，7 人 p 0.062；vs LCMV 差中位 -0.419，session p 1.5e-10，7 人 p 0.062

### 同輸入基線＋LCMV（Holm 跨 4 個）：DEMIST_ep50（配對 Wilcoxon 雙尾、Holm）
dle: vs MNE 差中位 +47.2，session p 1.1e-06，7 人 p 0.062；vs dSPM 差中位 +62.5，session p 5.5e-09，7 人 p 0.062；vs eLORETA 差中位 +46.9，session p 4.6e-07，7 人 p 0.062；vs LCMV 差中位 +55.2，session p 4.9e-07，7 人 p 0.062
sd: vs MNE 差中位 +27.1，session p 3.5e-07，7 人 p 0.062；vs dSPM 差中位 +41.4，session p 9.3e-11，7 人 p 0.062；vs eLORETA 差中位 +27.7，session p 1.2e-08，7 人 p 0.062；vs LCMV 差中位 +8.49，session p 3.5e-07，7 人 p 0.062
auc: vs MNE 差中位 -0.168，session p 4.8e-06，7 人 p 0.062；vs dSPM 差中位 -0.455，session p 8.9e-11，7 人 p 0.062；vs eLORETA 差中位 -0.257，session p 8.3e-08，7 人 p 0.062；vs LCMV 差中位 -0.371，session p 7.7e-10，7 人 p 0.062

### LCMV 20 種 reg 的 session 中位（論文：多試 20 種正則化，確認 LCMV 沒有調得不好）
|         reg |    dle |     sd |   auc |
|------------:|-------:|-------:|------:|
| 0.0001      | 31.449 | 79.761 | 0.878 |
| 0.000162378 | 31.449 | 79.759 | 0.878 |
| 0.000263665 | 31.449 | 79.757 | 0.878 |
| 0.000428133 | 31.449 | 79.753 | 0.88  |
| 0.000695193 | 31.449 | 79.668 | 0.884 |
| 0.00112884  | 31.449 | 79.43  | 0.887 |
| 0.00183298  | 31.449 | 79.253 | 0.887 |
| 0.00297635  | 31.449 | 79.251 | 0.887 |
| 0.00483293  | 31.449 | 79.248 | 0.887 |
| 0.0078476   | 31.449 | 79.243 | 0.888 |
| 0.0127427   | 31.449 | 79.234 | 0.888 |
| 0.0206914   | 30.691 | 79.127 | 0.889 |
| 0.0335982   | 30.666 | 78.868 | 0.89  |
| 0.0545559   | 30.666 | 78.104 | 0.891 |
| 0.0885867   | 30.666 | 77.096 | 0.894 |
| 0.143845    | 30.895 | 76.236 | 0.895 |
| 0.233572    | 30.437 | 74.608 | 0.907 |
| 0.379269    | 30.895 | 72.037 | 0.915 |
| 0.615848    | 30.895 | 69.001 | 0.931 |
| 1           | 30.895 | 64.954 | 0.935 |
20 種裡最好的 DLE 中位 30.4 mm（reg 0.23）；主要用的 reg 0.05：30.7 mm

## 次要：論文式基線（個人頭模型、200 點窗） 每 session 中位
| method   |    dle |     sd |   sd_p |   auc |
|:---------|-------:|-------:|-------:|------:|
| LCMV     | 26.529 | 69.685 | 73.334 | 0.889 |
| MNE      | 27.416 | 47.775 | 67.58  | 0.83  |
| dSPM     | 23.246 | 33.797 | 58.439 | 0.916 |
| eLORETA  | 28.108 | 45.051 | 65.224 | 0.918 |
個人頭模型的 DLE 下限：中位 2.2 mm

### 論文式基線（個人頭模型、200 點窗）：DEMIST（配對 Wilcoxon 雙尾、Holm）
dle: vs MNE 差中位 +52.2，session p 9.8e-09，7 人 p 0.047；vs dSPM 差中位 +57.5，session p 5.5e-10，7 人 p 0.047；vs eLORETA 差中位 +52.8，session p 9.8e-09，7 人 p 0.047
sd: vs MNE 差中位 +40.6，session p 4.7e-11，7 人 p 0.047；vs dSPM 差中位 +53.3，session p 3.5e-11，7 人 p 0.047；vs eLORETA 差中位 +43.7，session p 4.7e-11，7 人 p 0.047
auc: vs MNE 差中位 -0.358，session p 5.9e-11，7 人 p 0.047；vs dSPM 差中位 -0.451，session p 5.7e-11，7 人 p 0.047；vs eLORETA 差中位 -0.451，session p 5.7e-11，7 人 p 0.047

### 論文式基線（個人頭模型、200 點窗）：DEMIST_ep50（配對 Wilcoxon 雙尾、Holm）
dle: vs MNE 差中位 +56.2，session p 7.2e-09，7 人 p 0.047；vs dSPM 差中位 +63.9，session p 5.2e-10，7 人 p 0.047；vs eLORETA 差中位 +55，session p 7.2e-09，7 人 p 0.047
sd: vs MNE 差中位 +37.8，session p 4e-11，7 人 p 0.047；vs dSPM 差中位 +48.6，session p 3.5e-11，7 人 p 0.047；vs eLORETA 差中位 +36.5，session p 4e-11，7 人 p 0.047
auc: vs MNE 差中位 -0.353，session p 9.6e-10，7 人 p 0.047；vs dSPM 差中位 -0.422，session p 1.3e-10，7 人 p 0.047；vs eLORETA 差中位 -0.383，session p 5.6e-10，7 人 p 0.047

### 論文式基線（個人頭模型、200 點窗）＋LCMV（Holm 跨 4 個）：DEMIST（配對 Wilcoxon 雙尾、Holm）
dle: vs MNE 差中位 +52.2，session p 9.8e-09，7 人 p 0.062；vs dSPM 差中位 +57.5，session p 7.3e-10，7 人 p 0.062；vs eLORETA 差中位 +52.8，session p 9.8e-09，7 人 p 0.062；vs LCMV 差中位 +52.8，session p 4.3e-09，7 人 p 0.062
sd: vs MNE 差中位 +40.6，session p 7.6e-11，7 人 p 0.062；vs dSPM 差中位 +53.3，session p 4.7e-11，7 人 p 0.062；vs eLORETA 差中位 +43.7，session p 7e-11，7 人 p 0.062；vs LCMV 差中位 +18，session p 7.6e-11，7 人 p 0.062
auc: vs MNE 差中位 -0.358，session p 1.2e-10，7 人 p 0.062；vs dSPM 差中位 -0.451，session p 7.7e-11，7 人 p 0.062；vs eLORETA 差中位 -0.451，session p 8.5e-11，7 人 p 0.062；vs LCMV 差中位 -0.454，session p 6e-10，7 人 p 0.062

## 次要：論文式基線（個人頭模型、峰值 ±2 ms） 每 session 中位
| method   |    dle |     sd |   sd_p |   auc |
|:---------|-------:|-------:|-------:|------:|
| MNE      | 26.119 | 30.957 | 42.266 | 0.918 |
| dSPM     | 21.19  | 27.045 | 38.886 | 0.939 |
| eLORETA  | 26.385 | 28.96  | 42.737 | 0.955 |
個人頭模型的 DLE 下限：中位 2.2 mm

### 論文式基線（個人頭模型、峰值 ±2 ms）：DEMIST（配對 Wilcoxon 雙尾、Holm）
dle: vs MNE 差中位 +56.2，session p 8.8e-11，7 人 p 0.047；vs dSPM 差中位 +65，session p 4.7e-11，7 人 p 0.047；vs eLORETA 差中位 +54.7，session p 8.8e-11，7 人 p 0.047
sd: vs MNE 差中位 +59.2，session p 3.3e-11，7 人 p 0.047；vs dSPM 差中位 +61.8，session p 3.3e-11，7 人 p 0.047；vs eLORETA 差中位 +57.1，session p 3.3e-11，7 人 p 0.047
auc: vs MNE 差中位 -0.45，session p 3.3e-11，7 人 p 0.047；vs dSPM 差中位 -0.473，session p 3.3e-11，7 人 p 0.047；vs eLORETA 差中位 -0.47，session p 3.3e-11，7 人 p 0.047

### 論文式基線（個人頭模型、峰值 ±2 ms）：DEMIST_ep50（配對 Wilcoxon 雙尾、Holm）
dle: vs MNE 差中位 +61.9，session p 2.3e-10，7 人 p 0.047；vs dSPM 差中位 +72.6，session p 1e-10，7 人 p 0.047；vs eLORETA 差中位 +61.4，session p 2.3e-10，7 人 p 0.047
sd: vs MNE 差中位 +57.6，session p 3.3e-11，7 人 p 0.047；vs dSPM 差中位 +60.2，session p 3.3e-11，7 人 p 0.047；vs eLORETA 差中位 +55.5，session p 3.3e-11，7 人 p 0.047
auc: vs MNE 差中位 -0.389，session p 5e-11，7 人 p 0.047；vs dSPM 差中位 -0.445，session p 5e-11，7 人 p 0.047；vs eLORETA 差中位 -0.404，session p 5e-11，7 人 p 0.047

標準 5（DLE 中位 21 ± 5 且跟基線無顯著差）：不成立（90.5 mm）
標準 6（SD 顯著低於三個基線）：不成立
標準 7（AUC 顯著高於三個基線）：不成立
標準 8（zero-shot DLE 比 MNE、eLORETA 差）：成立（80.9 mm）

## 對照 C2：zero-shot 的輸入要不要平均參考（論文有、作者程式沒有）
dle：平均參考 80.9、不重新參考 77.3（配對 Wilcoxon p 0.18，n = 61）
sd：平均參考 89、不重新參考 91.2（配對 Wilcoxon p 0.0021，n = 61）
auc：平均參考 0.303、不重新參考 0.326（配對 Wilcoxon p 0.81，n = 61）

## 對照 C7：session 源功率的三種算法（每 session 中位）
|                                  |     dle |     sd |   auc |
|:---------------------------------|--------:|-------:|------:|
| ('DEMIST_ft_ep10_A', 'evoked')   |  97.935 | 89.413 | 0.586 |
| ('DEMIST_ft_ep10_A', 'meanJ')    |  77.848 | 81.31  | 0.587 |
| ('DEMIST_ft_ep10_A', 'trialpow') |  90.46  | 89.85  | 0.439 |
| ('DEMIST_ft_ep10_B', 'evoked')   |  76.329 | 83.059 | 0.512 |
| ('DEMIST_ft_ep10_B', 'meanJ')    |  61.815 | 76.594 | 0.475 |
| ('DEMIST_ft_ep10_B', 'trialpow') |  78.051 | 86.162 | 0.384 |
| ('DEMIST_ft_ep50_A', 'evoked')   | 100.426 | 86.491 | 0.631 |
| ('DEMIST_ft_ep50_A', 'meanJ')    |  61.668 | 77.796 | 0.59  |
| ('DEMIST_ft_ep50_A', 'trialpow') |  96.341 | 89.279 | 0.452 |
| ('DEMIST_ft_ep50_B', 'evoked')   |  88.603 | 83.195 | 0.665 |
| ('DEMIST_ft_ep50_B', 'meanJ')    |  55.111 | 72.57  | 0.518 |
| ('DEMIST_ft_ep50_B', 'trialpow') |  82.47  | 86.571 | 0.424 |
| ('DEMIST_zeroshot', 'evoked')    |  86.25  | 82.376 | 0.378 |
| ('DEMIST_zeroshot', 'meanJ')     |  68.29  | 87.234 | 0.393 |
| ('DEMIST_zeroshot', 'trialpow')  |  80.89  | 89.032 | 0.303 |
