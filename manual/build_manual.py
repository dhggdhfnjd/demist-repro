"""組出圖解版說明書，再用 Chrome 印成 PDF。

manual_src.html（手寫的比喻、圖、說明）
  + {{…}}：從 ../logs/pretrain.log 算的進度（步數、預計完成時間、時間線位置）
  + <!--README:n,…-->：README.md 的第 n 節（附錄 A–D，跟 README 同一份來源）
  + <!--MD:檔名-->：整份 Markdown（附錄 E = STEPS.md、附錄 F = RESULTS.md）
  → manual.html → DEMIST重現實驗說明書_圖解版.pdf

用法（先跑 ../code/manual_figs.py 更新數據圖）：
  cd manual && ../.venv/bin/python build_manual.py
"""
import html
import os
import re
import statistics
import subprocess
import tempfile
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT_HTML = os.path.join(HERE, "manual.html")
OUT_PDF = os.path.join(HERE, "DEMIST重現實驗說明書_圖解版.pdf")
TOTAL = 80000
T0 = datetime(2026, 11, 27, 18, 0)   # 時間線左端
PX_PER_H = 9.0                        # 時間線比例：1 小時 = 9 個單位
V2_START_X = 141.6                    # v2 在 11-28 03:04 開始


def ts(s):
    return datetime.strptime("2026-" + s, "%Y-%m-%d %H:%M")


def progress():
    step_re = re.compile(r"^step (\d+) ep \d+ loss [\d.]+ ([\d.]+)s/step 牆鐘 ([\d.]+) 分 (\d\d-\d\d \d\d:\d\d)(.*)$")
    ep_re = re.compile(r"^EPOCH \d+ step (\d+) .* (\d\d-\d\d \d\d:\d\d)$")
    steps, epochs = [], []
    for ln in open(os.path.join(EXP, "logs", "pretrain.log"), encoding="utf-8"):
        ln = ln.rstrip("\n")
        if m := step_re.match(ln):
            steps.append((int(m[1]), float(m[2]), float(m[3]), ts(m[4]), "⚠" in m[5]))
        elif m := ep_re.match(ln):
            epochs.append((int(m[1]), ts(m[2])))
    step, _, _, t_last, _ = steps[-1]
    warn_steps = [s for s, *_, w in steps if w]
    # 速度：相鄰兩個 EPOCH 之間沒有 ⚠ 的區段（含驗證時間）；不夠就用最近的每 100 步中位
    dt = ds = 0.0
    for (s0, t0), (s1, t1) in zip(epochs, epochs[1:]):
        if not any(s0 < w <= s1 for w in warn_steps):
            dt += (t1 - t0).total_seconds()
            ds += s1 - s0
    if ds:
        rate = dt / ds
    else:
        rate = statistics.median([wm for _, _, wm, _, w in steps[-20:] if not w]) * 60 / 100
    eta = t_last + timedelta(seconds=max(TOTAL - step, 0) * rate)
    half = eta + timedelta(minutes=15)                       # 取最接近的整點或半點
    eta = half.replace(minute=30 if half.minute >= 30 else 0, second=0, microsecond=0)
    return step, t_last, rate, eta


def timeline_x(t):
    return 60 + PX_PER_H * (t - T0).total_seconds() / 3600


def placeholders():
    step, t_last, rate, eta = progress()
    done = step >= TOTAL
    now_x = timeline_x(t_last)
    eta_x = min(timeline_x(eta), 650.0)
    eval_end = min(eta_x + 12 * PX_PER_H, 708.0)
    fig_steps = open(os.path.join(HERE, "figs", "fig_training_steps.csv"), encoding="utf-8").read().strip().split("\n")
    return {
        "BUILD": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "STEP": f"{step:,}",
        "PCT": f"{100 * step / TOTAL:.0f}",
        "PCT_W": f"{100 * step / TOTAL:.1f}",
        "ETA": "已完成" if done else f"{eta:%m-%d %H:%M} 左右",
        "LOGTIME": f"{t_last:%m-%d %H:%M}",
        "SPS": f"{rate:.2f}",
        "NOW_X": f"{now_x:.1f}",
        "V2_DONE_W": f"{max(now_x - V2_START_X, 0):.1f}",
        "V2_LEFT_W": f"{max(eta_x - now_x, 0):.1f}",
        "V2_LABEL_X": f"{now_x + 8:.1f}",
        "ETA_X": f"{eta_x:.1f}",
        "EVAL_W": f"{eval_end - eta_x:.1f}",
        "EVAL_LABEL_X": f"{eta_x - 6:.1f}",
        "FIGTIME": fig_steps[-1].split(",")[5],
    }


# ---------- README（Markdown）→ HTML：只處理 README 用到的語法 ----------
def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", s)          # Markdown 連結：PDF 裡只留文字
    return s


def md_to_html(md):
    out, lines, i = [], md.split("\n"), 0
    item = re.compile(r"^\s*(- |\d+\. )")
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            j, buf = i + 1, []
            while j < len(lines) and not lines[j].startswith("```"):
                buf.append(lines[j])
                j += 1
            out.append("<pre><code>" + html.escape("\n".join(buf)) + "</code></pre>")
            i = j + 1
        elif ln.startswith("### "):
            out.append(f"<h4>{inline(ln[4:])}</h4>")
            i += 1
        elif ln.startswith("## "):                     # STEPS.md、RESULTS.md 的節
            out.append(f"<h3>{inline(ln[3:])}</h3>")
            i += 1
        elif ln.startswith("# "):                      # 檔案標題：附錄的 h2 已經有了
            i += 1
        elif ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip().replace("\x00", "|") for c in lines[i].replace("\\|", "\x00").strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[1:] if not set("".join(r)) <= set("-: ")]
            out.append("<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body) + "</tbody></table>")
        elif item.match(ln):
            tag = "ol" if re.match(r"^\s*\d+\. ", ln) else "ul"
            items = []
            while i < len(lines) and item.match(lines[i]):
                items.append(item.sub("", lines[i], count=1))
                i += 1
                while i < len(lines) and lines[i].startswith("  ") and lines[i].strip() and not item.match(lines[i]):
                    items[-1] += " " + lines[i].strip()
                    i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
        elif not ln.strip() or ln.strip() == "---":
            i += 1
        else:
            buf = [ln.strip()]
            i += 1
            while i < len(lines) and lines[i].strip() and not re.match(r"^(\s*- |\d+\. |\||```|#)", lines[i]):
                buf.append(lines[i].strip())
                i += 1
            out.append("<p>" + inline(" ".join(buf)) + "</p>")
    return "\n".join(out)


def readme_sections():
    md = open(os.path.join(EXP, "README.md"), encoding="utf-8").read()
    secs = {}
    for part in re.split(r"^## ", md, flags=re.M)[1:]:
        title, _, body = part.partition("\n")
        if m := re.match(r"(\d+)\.\s*(.*)", title):
            secs[int(m[1])] = (m[2].strip(), body)
    return secs


def main():
    src = open(os.path.join(HERE, "manual_src.html"), encoding="utf-8").read()
    secs = readme_sections()

    def appendix(m):
        parts = []
        for n in (int(x) for x in m[1].split(",")):
            title, body = secs[n]
            parts.append(f"<h3>{inline(title)}</h3>\n<p style=\"font-size:8.4pt;color:#6b7280\">取自 README.md 第 {n} 節。</p>\n" + md_to_html(body))
        return "\n".join(parts)

    doc = re.sub(r"<!--README:([\d,]+)-->", appendix, src)

    def md_file(m):
        body = open(os.path.join(EXP, m[1]), encoding="utf-8").read()
        return f"<p style=\"font-size:8.4pt;color:#6b7280\">取自 {m[1]}。</p>\n" + md_to_html(body)

    doc = re.sub(r"<!--MD:([\w.]+)-->", md_file, doc)
    ph = placeholders()
    doc = re.sub(r"\{\{(\w+)\}\}", lambda m: ph[m[1]], doc)
    assert not re.search(r"\{\{\w+\}\}", doc), "還有沒填的 {{…}}"
    open(OUT_HTML, "w", encoding="utf-8").write(doc)
    with tempfile.TemporaryDirectory() as prof:
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                        "--use-mock-keychain", "--password-store=basic", f"--user-data-dir={prof}",
                        "--no-pdf-header-footer", "--virtual-time-budget=10000",
                        f"--print-to-pdf={OUT_PDF}", "file://" + OUT_HTML],
                       check=True, capture_output=True, timeout=180)
    import fitz  # PyMuPDF：只用來數頁數
    n = len(fitz.open(OUT_PDF))
    print(f"PDF：{OUT_PDF}（{n} 頁，{os.path.getsize(OUT_PDF) / 1e6:.1f} MB）")
    print("進度：", {k: ph[k] for k in ("STEP", "PCT", "ETA", "LOGTIME", "SPS", "FIGTIME")})


if __name__ == "__main__":
    main()
