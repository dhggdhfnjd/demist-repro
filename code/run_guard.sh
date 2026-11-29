#!/bin/bash
# 預訓練看守 + 預訓練跑完後自動評估（2026-11-28 加）。
#
# 為什麼要看守：p_pretrain.py 在 MPS（torch 2.12）上有記憶體洩漏，每步約 2.5 MB 的小配置（MALLOC_TINY）。
#   11-28 15:24 第 14,000 步時，行程佔 65.6 GB（RAM 51.5 GB）。照這個速度到 80,000 步要再多約 165 GB，
#   超過磁碟能給 swap 的空間（剩 67 GB）。Python 層沒有東西在累積（每個 epoch 清空 run、每 100 步清空 win）。
#   做法：每個 epoch 存好 latest.pt 後量 footprint，超過門檻就停掉，用同一個指令續跑。
#   p_pretrain.py 本來就會從 latest.pt 續跑（模型、優化器、步數、epoch）。只丟掉存檔後幾秒的步數。
#   續跑後的資料順序用 42 + epoch 當種子（見 p_pretrain.py）；不影響其他設定。
# 預訓練跑完後：
#   1. s1_eval：最後存檔，線性 SNR 與 dB 兩組。
#   2. 學習曲線：每 5 epoch 的存檔與最後存檔，每 ROI 前 2 點（--sub 2），只跑線性 SNR。
#   3. r2：fold A、fold B 分成兩個行程（同樣的洩漏；分開跑每個行程少一半）。各自先做一次 zero-shot。
#   2b.（11-28 加）雙源模擬的 DEMIST（s2_dual.py；基線已先跑）。
#   4. 對照檢查（11-28 加）：C2 zero-shot 不重新參考（data/lmi_noref）、C7 評估單位三種算法（r3_variants.py）。
#   5. 合併兩個 r2 檔（zero-shot 用 fold A 那次），再跑 stats.py。
# 狀態：logs/pipeline.status（一行，開頭的英文字是給監看程式抓的）。過程：logs/guard.log。
# 記憶體紀錄：logs/footprint.csv（約每 10 分鐘一筆，畫說明書的圖用）。
# 暫停：建立 logs/guard.pause，看守在下一次重啟時停住，等這個檔被刪掉才續跑（讓出 GPU 給別的工作）。
#
# 用法（從 code/ 啟動；背景執行，不受 Claude session 結束影響；caffeinate 讓 Mac 不會閒置睡眠）：
#   nohup caffeinate -i ./run_guard.sh >> ../logs/guard.log 2>&1 &
set -u
cd "$(dirname "$0")"
PY=../.venv/bin/python
LOG=../logs/pretrain.log
CK=../ckpt/pretrain
RES=../results
STATUS=../logs/pipeline.status
PAUSE=../logs/guard.pause
LIMIT=${LIMIT_GB:-40}   # footprint 門檻（GB，十進位）。重啟後約 29 GB，每個 epoch 約多 4.8 GB → 約每 3 個 epoch 重啟一次
MAX_CRASH=5

say() { echo "$(date '+%m-%d %H:%M:%S') $*"; }
status() { echo "$* $(date '+%m-%d %H:%M')" > "$STATUS"; say "狀態：$*"; }
fp_gb() { footprint -p "$1" -f bytes 2>/dev/null | awk '{for (i = 1; i < NF; i++) if ($i == "Footprint:") {printf "%.0f", $(i + 1) / 1e9; exit}}'; }
mtime() { stat -f %m "$1" 2>/dev/null || echo 0; }
final_ckpt() { ls "$CK"/ep*_step80000.pt 2>/dev/null | head -1; }
alive() { kill -0 "$PID" 2>/dev/null; }

start_pretrain() {
  nohup "$PY" p_pretrain.py --max_steps 80000 >> ../logs/pretrain.stdout 2>&1 &
  PID=$!
  echo "$PID" > ../logs/pretrain.pid
  say "啟動預訓練 pid $PID"
}

stop_pretrain() {
  kill -TERM "$PID" 2>/dev/null
  for _ in $(seq 1 60); do alive || return 0; sleep 1; done
  kill -KILL "$PID" 2>/dev/null
  sleep 2
}

wait_stable() {  # 等檔案出現，且大小 6 秒不變
  local f="" s0=-1 s1
  for _ in $(seq 1 60); do f=$(ls $1 2>/dev/null | head -1); [ -n "$f" ] && break; sleep 2; done
  [ -z "$f" ] && return 1
  for _ in $(seq 1 30); do s1=$(stat -f %z "$f" 2>/dev/null || echo 0); [ "$s1" = "$s0" ] && return 0; s0=$s1; sleep 3; done
}

# ---------- 1. 看守預訓練 ----------
PID=$(cat ../logs/pretrain.pid)
say "看守開始：pid $PID，門檻 $LIMIT GB"
if ! alive && [ -z "$(final_ckpt)" ]; then
  if [ -f "$PAUSE" ]; then say "預訓練沒在跑，暫停檔存在：等它被刪掉"; status "PAUSED 預訓練暫停"; while [ -f "$PAUSE" ]; do sleep 10; done; fi
  start_pretrain
fi
status "PRETRAIN 預訓練中"
n_ep=$(grep -c '^EPOCH' "$LOG")
m_latest=$(mtime "$CK/latest.pt")
crash=0
tick=0
[ -f ../logs/footprint.csv ] || echo "time,step,pid,footprint_gb" > ../logs/footprint.csv
while true; do
  tick=$((tick + 1))
  if [ $((tick % 30)) -eq 1 ] && alive; then   # 約每 10 分鐘記一次記憶體（畫圖用）
    echo "$(date '+%m-%d %H:%M'),$(grep '^step ' "$LOG" | tail -1 | awk '{print $2}'),$PID,$(fp_gb "$PID")" >> ../logs/footprint.csv
  fi
  if ! alive; then
    if [ -n "$(final_ckpt)" ]; then say "預訓練結束：$(final_ckpt)"; break; fi
    crash=$((crash + 1))
    say "⚠ 預訓練行程不在了（第 $crash 次），從 latest.pt 續跑"
    if [ "$crash" -gt "$MAX_CRASH" ]; then status "FAIL 預訓練一直停掉，見 logs/pretrain.stdout"; exit 1; fi
    sleep 30
    start_pretrain
    continue
  fi
  n=$(grep -c '^EPOCH' "$LOG")
  if [ "$n" -gt "$n_ep" ]; then
    # 新的 EPOCH 行：等 latest.pt 換新（os.replace 是原子的，mtime 變了就是寫完）
    for _ in $(seq 1 90); do [ "$(mtime "$CK/latest.pt")" != "$m_latest" ] && break; sleep 2; done
    m_latest=$(mtime "$CK/latest.pt")
    n_ep=$n
    ep=$(grep '^EPOCH' "$LOG" | tail -1 | awk '{print $2}')
    st=$(grep '^EPOCH' "$LOG" | tail -1 | awk '{print $4}')
    if [ $((ep % 5)) -eq 0 ]; then wait_stable "$CK/ep$(printf %03d "$ep")_step*.pt" || say "⚠ 沒看到 epoch $ep 的存檔"; fi
    fp=$(fp_gb "$PID")
    say "epoch $ep（step $st）存好；footprint ${fp:-?} GB（門檻 $LIMIT）"
    if [ "$st" -ge 80000 ]; then
      say "最後一個 epoch：不重啟，等它存完最後的檔"   # latest.pt 之後才存 ep*_step80000.pt，這時停掉會壞檔
    elif [ -n "$fp" ] && [ "$fp" -gt "$LIMIT" ]; then
      say "重啟，放掉洩漏的記憶體"
      stop_pretrain
      if [ -f "$PAUSE" ]; then
        say "暫停中：預訓練已停，等 $PAUSE 被刪掉再續跑"
        status "PAUSED 預訓練暫停（epoch $ep 後）"
        while [ -f "$PAUSE" ]; do sleep 10; done
        say "暫停檔已刪除"
        status "PRETRAIN 預訓練中"
      fi
      sleep 5
      start_pretrain
    fi
  fi
  sleep 20
done

# ---------- 2. 評估 ----------
CKF=$(final_ckpt)
NAME=$(basename "$CKF" .pt)
status "EVAL S1 評估中（$NAME）"
"$PY" s1_eval.py "$CKF" >> ../logs/s1_eval.log 2>&1 || { status "FAIL s1_eval，見 logs/s1_eval.log"; exit 1; }
status "EVAL S1 學習曲線中"
for f in "$CK"/ep0*_step*.pt; do
  b=$(basename "$f" .pt)
  [ -f "$RES/s1_demist_${b}_sub2.csv" ] && continue
  "$PY" s1_eval.py "$f" --tags "" --sub 2 >> ../logs/s1_eval.log 2>&1 || say "⚠ 學習曲線 $b 失敗"
done
status "EVAL 雙源模擬（DEMIST）"
"$PY" s2_dual.py demist "$CKF" >> ../logs/s2_dual.log 2>&1 || say "⚠ 雙源模擬失敗（見 logs/s2_dual.log），繼續"
status "S1_DONE r2 fold A（Localize-MI 微調）中"
"$PY" r2_demist_lmi.py "$CKF" --folds A --out r2_demist_lmi_A.csv >> ../logs/r2_demist_lmi.stdout 2>&1 \
  || { status "FAIL r2 fold A，見 logs/r2_demist_lmi.log"; exit 1; }
status "S1_DONE r2 fold B 中"
"$PY" r2_demist_lmi.py "$CKF" --folds B --out r2_demist_lmi_B.csv >> ../logs/r2_demist_lmi.stdout 2>&1 \
  || { status "FAIL r2 fold B，見 logs/r2_demist_lmi.log"; exit 1; }
status "S1_DONE 對照檢查中（C2 不重新參考、C7 評估單位）"
"$PY" r2_demist_lmi.py "$CKF" --lmi ../data/lmi_noref --folds --out r2_demist_lmi_noref.csv >> ../logs/r2_demist_lmi.stdout 2>&1 \
  || say "⚠ C2 對照失敗，繼續"
"$PY" r3_variants.py "$CKF" >> ../logs/r3_variants.log 2>&1 || say "⚠ C7 對照失敗（見 logs/r3_variants.log），繼續"
"$PY" - <<'EOF' || { status "FAIL 合併 r2"; exit 1; }
import pandas as pd
a = pd.read_csv("../results/r2_demist_lmi_A.csv")
b = pd.read_csv("../results/r2_demist_lmi_B.csv")
za, zb = (x[x.model == "DEMIST_zeroshot"].set_index(["sub", "run"])[["dle", "auc"]] for x in (a, b))
print("兩次 zero-shot 的最大差：", (za - zb.loc[za.index]).abs().max().to_dict())
pd.concat([a, b[b.model != "DEMIST_zeroshot"]]).to_csv("../results/r2_demist_lmi.csv", index=False)
EOF
"$PY" stats.py "$RES/s1_demist_${NAME}.csv" "$RES/r2_demist_lmi.csv" > ../logs/stats.log 2>&1 \
  || { status "FAIL stats，見 logs/stats.log"; exit 1; }
status "ALL_DONE 全部完成"
