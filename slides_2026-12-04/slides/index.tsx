import { type DesignSystem, type Page, type SlideMeta, type SlideTransition, useSlidePageNumber } from '@open-slide/core';
import type { CSSProperties, ReactNode } from 'react';
// 數據圖：claude_experiments/demist_repro_20261127/code/manual_figs.py 從結果檔直接用 matplotlib 出的 PNG（說明書的同一批圖）。
// 這裡只放圖，不改圖、不疊字。由 reports/professor_meetings/2026-12-04_demist-repro/code/collect_figs.py 複製進 assets/。
import figLeadfield from './assets/fig_leadfield.png';
import figD2 from './assets/fig_d2.png';
import figLmiBase from './assets/fig_lmi_baselines.png';
import figCurve from './assets/fig_learning_curve.png';

// 數字來源：reports/professor_meetings/2026-12-04_demist-repro/README.md 的逐頁出處表（data/ 底下的 CSV）。

export const design: DesignSystem = {
  palette: { bg: '#FFFFFF', text: '#1B2433', accent: '#A8431B' },
  fonts: {
    display: '"Songti TC", "Noto Serif TC", "Source Han Serif TC", Georgia, serif',
    body: '"PingFang TC", "Noto Sans TC", -apple-system, BlinkMacSystemFont, system-ui, sans-serif',
  },
  typeScale: { hero: 124, body: 32 },
  radius: 10,
};

// 語意色：藍 = 照作者做、有依據；橘 = 猜的、最大的未知數、沒過；灰 = 沒辦法檢查、沒做；綠 = 通過
const C = {
  soft: '#3F4856',
  muted: '#6B7280',
  rule: '#D9D3C7',
  paper: '#F6F3EC',
  task: '#2B6CB0',
  subj: '#D9622B',
  gray: '#8A8F98',
  dark: '#1B2433',
  green: '#5B8C5A',
};

const fill: CSSProperties = {
  width: '100%',
  height: '100%',
  position: 'relative',
  background: 'var(--osd-bg)',
  color: 'var(--osd-text)',
  fontFamily: 'var(--osd-font-body)',
  overflow: 'hidden',
};

const num: CSSProperties = { fontVariantNumeric: 'tabular-nums' };

const EASE_OUT = 'cubic-bezier(0, 0, 0.2, 1)';
const EASE_IN = 'cubic-bezier(0.4, 0, 1, 1)';
const HOLD: Keyframe[] = [{ opacity: 1 }, { opacity: 1 }];

export const transition: SlideTransition = {
  duration: 260,
  exit: { duration: 260, easing: EASE_IN, keyframes: HOLD },
  enter: {
    duration: 260,
    easing: EASE_OUT,
    keyframes: [
      { opacity: 0, transform: 'translateY(6px)' },
      { opacity: 1, transform: 'translateY(0)' },
    ],
  },
};

// ───────────────────────── 共用元件 ─────────────────────────

const Footer = () => {
  const { current, total } = useSlidePageNumber();
  return (
    <div
      style={{
        position: 'absolute',
        left: 120,
        right: 120,
        bottom: 40,
        display: 'flex',
        justifyContent: 'space-between',
        fontSize: 22,
        color: C.muted,
        borderTop: `1px solid ${C.rule}`,
        paddingTop: 14,
      }}
    >
      <span>DEMIST 重現：程式與我們的猜法 · 2026-12-04</span>
      <span style={num}>
        {String(current).padStart(2, '0')} / {String(total).padStart(2, '0')}
      </span>
    </div>
  );
};

const Frame = ({ eyebrow, title, sub, children }: { eyebrow: string; title: ReactNode; sub?: ReactNode; children: ReactNode }) => (
  <div style={fill}>
    <div style={{ position: 'absolute', left: 120, right: 120, top: 72 }}>
      <div style={{ fontSize: 22, letterSpacing: '0.14em', color: 'var(--osd-accent)', fontWeight: 600, display: 'flex', alignItems: 'center', gap: 16 }}>
        <span style={{ width: 36, height: 3, background: 'var(--osd-accent)', display: 'inline-block' }} />
        {eyebrow}
      </div>
      <h2 style={{ fontFamily: 'var(--osd-font-display)', fontSize: 54, fontWeight: 700, lineHeight: 1.2, margin: '14px 0 0' }}>{title}</h2>
      {sub ? <div style={{ fontSize: 26, color: C.muted, marginTop: 10, lineHeight: 1.4 }}>{sub}</div> : null}
    </div>
    {children}
    <Footer />
  </div>
);

const Body = ({ top, children, style }: { top: number; children: ReactNode; style?: CSSProperties }) => (
  <div style={{ position: 'absolute', left: 120, right: 120, top, ...style }}>{children}</div>
);

// 實驗程式出的圖，原樣放
const Fig = ({ src, w, top, left = 120 }: { src: string; w: number; top: number; left?: number }) => (
  <img src={src} style={{ position: 'absolute', left, top, width: w, display: 'block' }} />
);

const Note = ({ children, top }: { children: ReactNode; top: number }) => (
  <Body top={top}>
    <div style={{ fontSize: 22, color: C.muted, lineHeight: 1.5 }}>{children}</div>
  </Body>
);

const Box = ({ children, style }: { children: ReactNode; style?: CSSProperties }) => (
  <div style={{ background: C.paper, border: `1px solid ${C.rule}`, borderRadius: 'var(--osd-radius)', padding: '18px 28px', ...style }}>{children}</div>
);

const Spec = ({ k, v }: { k: string; v: ReactNode }) => (
  <div style={{ display: 'flex', gap: 24, padding: '18px 0', borderBottom: `1px solid ${C.rule}` }}>
    <div style={{ width: 170, flexShrink: 0, fontSize: 26, fontWeight: 700, color: 'var(--osd-accent)' }}>{k}</div>
    <div style={{ fontSize: 27, lineHeight: 1.45, color: C.soft }}>{v}</div>
  </div>
);

const Callout = ({ color, head, children }: { color: string; head: ReactNode; children: ReactNode }) => (
  <div style={{ borderLeft: `5px solid ${color}`, paddingLeft: 20 }}>
    <div style={{ fontSize: 32, fontWeight: 700, color, lineHeight: 1.25, ...num }}>{head}</div>
    <div style={{ fontSize: 24, color: C.soft, lineHeight: 1.45, marginTop: 6 }}>{children}</div>
  </div>
);

const Pipe = ({ title, sub, color, w }: { title: string; sub: string; color: string; w: number }) => (
  <div style={{ width: w, background: C.paper, border: `1px solid ${C.rule}`, borderTop: `6px solid ${color}`, borderRadius: 'var(--osd-radius)', padding: '20px 22px', boxSizing: 'border-box' }}>
    <div style={{ fontSize: 27, fontWeight: 700, color }}>{title}</div>
    <div style={{ fontSize: 22, color: C.soft, marginTop: 8, lineHeight: 1.45 }}>{sub}</div>
  </div>
);

const Arr = () => <div style={{ fontSize: 44, color: C.gray, alignSelf: 'center' }}>→</div>;

const QCard = ({ letter, color, title, q }: { letter: string; color: string; title: string; q: string }) => (
  <div style={{ background: C.paper, border: `1px solid ${C.rule}`, borderTop: `6px solid ${color}`, borderRadius: 'var(--osd-radius)', padding: '30px 30px', height: 400, boxSizing: 'border-box' }}>
    <div style={{ fontFamily: 'var(--osd-font-display)', fontSize: 68, fontWeight: 800, color, lineHeight: 1 }}>{letter}</div>
    <div style={{ fontSize: 33, fontWeight: 700, marginTop: 22, lineHeight: 1.3 }}>{title}</div>
    <div style={{ fontSize: 26, color: C.soft, marginTop: 16, lineHeight: 1.55 }}>{q}</div>
  </div>
);

const Attacker = ({ name, what, color }: { name: string; what: string; color: string }) => (
  <div style={{ display: 'flex', gap: 22, padding: '14px 0', borderBottom: `1px solid ${C.rule}` }}>
    <div style={{ width: 200, flexShrink: 0, fontSize: 27, fontWeight: 700, color }}>{name}</div>
    <div style={{ fontSize: 24, color: C.soft, lineHeight: 1.45 }}>{what}</div>
  </div>
);

const Retract = ({ n, color, head, children }: { n: string; color: string; head: string; children: ReactNode }) => (
  <div style={{ display: 'flex', gap: 28, padding: '15px 0', borderBottom: `1px solid ${C.rule}` }}>
    <div style={{ fontFamily: 'var(--osd-font-display)', fontSize: 42, fontWeight: 800, color, lineHeight: 1, width: 60, flexShrink: 0 }}>{n}</div>
    <div>
      <div style={{ fontSize: 30, fontWeight: 700, lineHeight: 1.3 }}>{head}</div>
      <div style={{ fontSize: 24, color: C.soft, marginTop: 6, lineHeight: 1.5 }}>{children}</div>
    </div>
  </div>
);

const DQ = ({ n, color, head: h, children }: { n: string; color: string; head: string; children: ReactNode }) => (
  <div style={{ display: 'flex', gap: 30, padding: '20px 0', borderBottom: `1px solid ${C.rule}` }}>
    <div style={{ fontFamily: 'var(--osd-font-display)', fontSize: 44, fontWeight: 800, color, lineHeight: 1, width: 70, flexShrink: 0 }}>{n}</div>
    <div>
      <div style={{ fontSize: 31, fontWeight: 700, lineHeight: 1.3 }}>{h}</div>
      <div style={{ fontSize: 24, color: C.soft, marginTop: 8, lineHeight: 1.5 }}>{children}</div>
    </div>
  </div>
);

// 驗證梯子的一列：步｜做什麼｜論文的考題｜過了沒｜我們
const RungHead = () => (
  <div style={{ display: 'flex', paddingBottom: 10, borderBottom: `2px solid ${C.dark}`, fontSize: 22, color: C.muted, fontWeight: 600 }}>
    <div style={{ width: 80, flexShrink: 0 }}>步</div>
    <div style={{ width: 460, flexShrink: 0 }}>做什麼（程式）</div>
    <div style={{ width: 460, flexShrink: 0 }}>論文的考題</div>
    <div style={{ width: 70, flexShrink: 0 }} />
    <div>我們</div>
  </div>
);

const Rung = ({ n, color, what, target, mark, ours }: { n: string; color: string; what: string; target: string; mark: string; ours: string }) => (
  <div style={{ display: 'flex', alignItems: 'baseline', padding: '14px 0', borderBottom: `1px solid ${C.rule}`, fontSize: 26, lineHeight: 1.35 }}>
    <div style={{ width: 80, flexShrink: 0, fontFamily: 'var(--osd-font-display)', fontSize: 34, fontWeight: 800, color }}>{n}</div>
    <div style={{ width: 460, flexShrink: 0, fontWeight: 700 }}>{what}</div>
    <div style={{ width: 460, flexShrink: 0, color: C.soft }}>{target}</div>
    <div style={{ width: 70, flexShrink: 0, fontSize: 30, fontWeight: 800, color }}>{mark}</div>
    <div style={{ color: C.soft, ...num }}>{ours}</div>
  </div>
);

// ───────────────────────── 1 封面 ─────────────────────────

const Cover: Page = () => (
  <div style={fill}>
    <div style={{ position: 'absolute', left: 140, top: 240, width: 1640 }}>
      <div style={{ fontSize: 26, letterSpacing: '0.16em', color: 'var(--osd-accent)', fontWeight: 600 }}>論文重現 · EEG 源定位</div>
      <h1 style={{ fontFamily: 'var(--osd-font-display)', fontSize: 'var(--osd-size-hero)', fontWeight: 800, lineHeight: 1.12, margin: '36px 0 0' }}>
        DEMIST 重現：
        <br />
        程式與我們的猜法
      </h1>
      <p style={{ fontSize: 34, color: C.soft, margin: '44px 0 0', lineHeight: 1.5 }}>程式在做什麼、邏輯是什麼、論文沒寫清楚的地方怎麼猜</p>
      <p style={{ fontSize: 26, color: C.muted, margin: '28px 0 0', lineHeight: 1.5 }}>
        Chuang &amp; Chen 2027 · Advanced Engineering Informatics 77:105412 · Mac 縮小版重現
        <br />
        黃立達　指導教授：魏群樹
      </p>
    </div>
  </div>
);

// ───────────────────────── 2 今天的論證 ─────────────────────────

const Overview: Page = () => (
  <Frame eyebrow="OVERVIEW" title="今天的四段論證">
    <Body top={225}>
      <Box style={{ fontSize: 26, lineHeight: 1.6, color: C.soft }}>
        今天講<b style={{ color: C.dark }}>方法</b>：程式在做什麼、邏輯是什麼、論文沒寫清楚的地方怎麼猜。結果的細節在說明書第 11、12 章，今天只在第 18、19 頁帶到。
      </Box>
    </Body>
    <Body top={420} style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 26 }}>
      <QCard letter="1" color={C.task} title="程式照論文的每一步走" q="論文拆成 26 個方法步驟，每一步對到一支程式；模型直接用作者的程式（第 3–12 頁）" />
      <QCard letter="2" color={C.subj} title="論文沒寫清楚的 10 點" q="每一點寫下猜法、依據、怎麼檢查；能跑兩種讀法的都跑（第 13–17 頁）" />
      <QCard letter="3" color={C.dark} title="一小步一小步驗證" q="不用訓練的前 3 步都對上論文；卡在完整預訓練（第 18–19 頁）" />
      <QCard letter="4" color={C.gray} title="下一步" q="問作者、等步數的小實驗、用 4090 跑完整版（第 20 頁）" />
    </Body>
  </Frame>
);

// ───────────────────────── 3 DEMIST 想做什麼 ─────────────────────────

const Demist: Page = () => (
  <Frame eyebrow="背景 · DEMIST" title="DEMIST：用 transformer 從頭皮 EEG 估皮質電流" sub="論文 §2.2–2.3（p3–4）；作者程式 eeg_sl/models、eeg2source2eeg.py">
    <Body top={290} style={{ display: 'flex', gap: 12 }}>
      <Pipe w={368} color={C.gray} title="輸入" sub="EEG 窗 62 × 200、電極座標、leadfield 62 × 5,003 × 3、eLORETA 權重 W" />
      <Arr />
      <Pipe w={368} color={C.task} title="DEMIST" sub="EEG encoder＋leadfield encoder＋自迴歸 decoder（每步 150 個源點）；1,525 萬參數" />
      <Arr />
      <Pipe w={368} color={C.task} title="輸出 J" sub="5,003 個源點 × 3 個方向 × 200 點的電流" />
      <Arr />
      <Pipe w={368} color={C.subj} title="loss（不用答案）" sub="J 用 leadfield 投回頭皮，跟原本的 EEG 比；再加 0.1 × eLORETA 罰分" />
    </Body>
    <Body top={620}>
      <Box style={{ fontSize: 26, lineHeight: 1.6, color: C.soft }}>
        訓練<b style={{ color: C.dark }}>不用答案</b>（自監督）：loss 只看 J 投回頭皮後像不像原本的 EEG。評估才用答案：模擬資料知道放了哪個源點；Localize-MI 的答案是顱內刺激點。
      </Box>
    </Body>
    <Note top={830}>所以重現要讓四件事一樣：模型、loss、資料、設定。模型和 loss 直接用作者的程式；資料和設定是後面幾頁要講的。</Note>
  </Frame>
);

// ───────────────────────── 4 做法 ─────────────────────────

const Approach: Page = () => (
  <Frame eyebrow="做法" title="三份來源、三個原則">
    <Body top={230} style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 40 }}>
      <Callout color={C.dark} head="論文">Chuang &amp; Chen 2027，AEI 77:105412：方法、主張、圖表</Callout>
      <Callout color={C.task} head="作者程式">公開 repo（commit aa2092f）：模型、loss、訓練與評估的設定</Callout>
      <Callout color={C.gray} head="MODEL_CARD">作者附的說明：實際跑的設定，以及跟論文不一樣的地方</Callout>
    </Body>
    <Body top={420}>
      <Retract n="1" color={C.task} head="論文和作者程式不一樣時，跟作者程式">
        論文的數字是那份程式跑出來的。例外：參考方式跟物理走（Φ = LJ 兩邊要同一種參考）
      </Retract>
      <Retract n="2" color={C.task} head="兩邊都不清楚時，兩種讀法都跑">
        看結論會不會變：SNR、微調輪數、參考方式、算分法都這樣做
      </Retract>
      <Retract n="3" color={C.subj} head="先決定、寫下來，再看 DEMIST 的結果">
        8 條標準 11-27 寫好（PLAN.md）；兩次修訂都在 DEMIST 評估之前，那時只看過基線
      </Retract>
    </Body>
    <Note top={800}>每一步怎麼對應：STEPS.md（論文 26 個方法步驟、10 個結果圖表，各寫「論文／作者程式／我們」）。參數對照：README 第 7 節。</Note>
  </Frame>
);

// ───────────────────────── 5 縮小版 ─────────────────────────

const Gaps: Page = () => (
  <Frame eyebrow="縮小版" title="一定對不齊的 5 件事" sub="這 5 件做不到跟作者一樣；結果不好時，照事先的約定寫「可能訓練不足」，不寫「論文錯」">
    <Body top={262}>
      <Spec k="預訓練資料" v="作者：SSVEP＋resting＋epilepsy＋模擬，每個 epoch 約 14.7 萬窗。我們：SSVEP＋模擬，3 萬窗" />
      <Spec k="訓練長度" v="論文的圖用 467,568 步。我們 80,000 步（17 %），Mac M5 Pro 運算 46.6 小時" />
      <Spec k="頭模型軟體" v="作者：FieldTrip（MATLAB）。我們：MNE-Python 3 層 BEM；跟頭模型內附的 leadfield 相關 0.967" />
      <Spec k="leadfield 檔" v="作者的檔案沒公開，單位也不知道。我們自己算，全部除以同一個常數（第 16 頁）" />
      <Spec k="電極對齊" v="作者的程式沒公開。我們自己實作同一種 9 參數轉換（FieldTrip 的 traditional）" />
    </Body>
    <Note top={880}>14.7 萬是從作者的步數推的：每個 epoch 9,168 步 × batch 16。resting、epilepsy 兩組資料不公開。</Note>
  </Frame>
);

// ───────────────────────── 6 程式流程 ─────────────────────────

const Flow: Page = () => (
  <Frame eyebrow="程式" title="程式分五段：名稱的字母就是階段" sub="claude_experiments/demist_repro_20261127/code/（GitHub 私人 repo demist-repro）">
    <Body top={290} style={{ display: 'flex', gap: 12 }}>
      <Pipe w={280} color={C.gray} title="準備" sub="a0 頭模型；a1、a3 模擬；a2 SSVEP；r0 Localize-MI 對齊" />
      <Arr />
      <Pipe w={280} color={C.task} title="預訓練" sub="p_pretrain：作者的模型＋自寫迴圈，80,000 步" />
      <Arr />
      <Pipe w={280} color={C.task} title="考試" sub="模擬考 s1_eval、s2_dual；真實考 r1 基線、r2 DEMIST、r3 算分法" />
      <Arr />
      <Pipe w={280} color={C.dark} title="判定" sub="stats：事先寫好的 8 條標準；Wilcoxon＋Holm" />
      <Arr />
      <Pipe w={280} color={C.subj} title="診斷" sub="d1、d1b、d2：論文沒有；分清楚流程、算分法、模型" />
    </Body>
    <Body top={650}>
      <Box style={{ fontSize: 26, lineHeight: 1.6, color: C.soft }}>
        共用：common.py（頭模型、BEM、eLORETA、DLE／SD／AUC）、model_io.py（建模型、組批次、leadfield 尺度）、lmi_lib.py（讀 Localize-MI）。每支程式開頭都寫：對應論文哪一節、輸入、輸出、用法。
      </Box>
    </Body>
    <Note top={860}>作者的程式（data/ext_code/）沒有授權：只在本機用，不放進 GitHub。論文全文也不放。</Note>
  </Frame>
);

// ───────────────────────── 7 準備 1：頭模型 ─────────────────────────

const Prep1: Page = () => (
  <Frame eyebrow="準備 1 · a0_assets.py" title="leadfield：每個源點放 1 單位電流，每個電極收到多少" sub="Colin27 頭模型、5,003 個源點 × 62 個電極 × 3 個方向；MNE-Python 3 層 BEM（論文用 FieldTrip）">
    <Fig src={figLeadfield} w={1400} top={250} left={260} />
    <Note top={872}>跟頭模型內附的 leadfield 逐源點比：相關中位 0.967；振幅比中位 0.686（大小不一樣，第 16 頁）。eLORETA 權重 W 也自己算：α 0.05 相對 trace，23 次迭代收斂。</Note>
  </Frame>
);

// ───────────────────────── 8 準備 2：訓練資料 ─────────────────────────

const Prep2: Page = () => (
  <Frame eyebrow="準備 2 · a1_simulate.py、a2_ssvep.py" title="訓練資料：模擬 EEG＋清華 SSVEP，每個 epoch 3 萬窗">
    <Body top={240}>
      <Spec k="模擬（a1）" v="單源、雙源、3–10 源各 1/3；10 Hz 正弦、隨機相位、單位振幅、方向垂直皮質；6,960 窗" />
      <Spec k="SNR" v="加白雜訊，SNR 0.2–16 均勻抽；SNR = 訊號功率 ÷ 雜訊功率（第 15 頁）" />
      <Spec k="真 EEG（a2）" v="清華 SSVEP 35 人；去掉 CB1、CB2 → 62 通道；250 → 100 Hz；每個 trial 切 3 個 2 秒窗" />
      <Spec k="切分" v="受試者層級：S1–S32 訓練（23,040 窗）、S33–S35 驗證（2,160 窗）" />
      <Spec k="前處理" v="每個窗一個全域 z-score（同作者程式）；EEG 和 leadfield 都做平均參考（第 13 頁）" />
    </Body>
    <Note top={860}>論文寫模擬 6–20 Hz、64 通道；作者實際跑的是 10 Hz、62 通道（MODEL_CARD 第 4 點）。我們照實際跑的。</Note>
  </Frame>
);

// ───────────────────────── 9 模型與預訓練 ─────────────────────────

const Model: Page = () => (
  <Frame eyebrow="預訓練 · p_pretrain.py、model_io.py" title="模型直接用作者的程式；訓練設定逐行對過">
    <Body top={240}>
      <Spec k="模型" v="直接 import 作者的 eeg_sl/models，設定同 pretrain.yaml；15,250,200 個參數（論文 Table S1：15.25 M）" />
      <Spec k="一筆輸入" v="EEG 窗 62 × 200、電極座標、leadfield 62 × 5,003 × 3、eLORETA 權重 W → 輸出 J" />
      <Spec k="loss" v="mean((L·J − x)²) + 0.1 × mean(Jᵀ W J)：投回頭皮的誤差＋罰分（作者 eeg2source2eeg.py）" />
      <Spec k="設定" v="AdamW lr 1e-4、wd 0.01（bias 不 decay）、batch 16、bf16、梯度裁切 1.0、Xavier 初始化、種子 42" />
      <Spec k="長度" v="80,000 步（論文的圖用 467,568 步，我們是 17 %）；Mac 運算 46.6 小時" />
    </Body>
    <Note top={850}>第一版漏了 Xavier 初始化和「bias 不 decay」：逐行比對作者程式後補上、從頭重跑（第一版 5 小時作廢）。Mac 的 MPS 有記憶體洩漏（每步約 2.5 MB）：看守程式在存檔後重啟，共 12 次。</Note>
  </Frame>
);

// ───────────────────────── 10 模擬考 ─────────────────────────

const Tests1: Page = () => (
  <Frame eyebrow="考試 1 · 模擬考" title="模擬考：答案已知，跟 MNE、eLORETA 比" sub="論文 Fig 2B、Fig 3、Fig 5；程式 a1（--test_only）、a3_dual、s1_baselines、s1_eval、s2_dual">
    <Body top={270}>
      <Spec k="S1 單源" v="68 個腦區 × 每區 10 點 × 7 個 SNR = 4,732 筆（2 個腦區只有 8 點）；源點跨 SNR 固定，只換雜訊" />
      <Spec k="雙源" v="深淺 3 層 × 距離 3 組 → 5 種組合 × 100 對 × 7 個 SNR = 3,500 筆（每組幾對論文沒寫）" />
      <Spec k="基線" v="MNE（λ² 1/9、depth 0.8，MNE-Python 預設）、eLORETA（α 0.05，論文）：同一份輸入" />
      <Spec k="三個分數" v="DLE：功率最大的源點離答案幾 mm；SD：地圖多散（功率平方加權）；AUC：離答案 20 mm 內算對" />
      <Spec k="統計" v="每個 SNR 配對 Wilcoxon，兩個方向分開，Holm 跨 7 個 SNR（同論文）" />
    </Body>
  </Frame>
);

// ───────────────────────── 11 真實考 ─────────────────────────

const Tests2: Page = () => (
  <Frame eyebrow="考試 2 · 真實考" title="真實考：Localize-MI，顱內電刺激就是答案" sub="論文 Fig 6、Fig S4；程式 r0_lmi_prep、r1_baselines、r2_demist_lmi、r3_variants">
    <Body top={270}>
      <Spec k="資料" v="7 人、61 個 session、256 通道；答案 = 兩個刺激接點的中點" />
      <Spec k="對齊（r0）" v="電極用 9 參數 ICP 貼到 Colin27 頭皮；刺激點用同一個轉換" />
      <Spec k="DEMIST 輸入" v="照作者程式：1000 Hz 最後 200 點（−190 到 +10 ms）、每個 trial z-score、256 通道全用" />
      <Spec k="基線（r1）" v="MNE、dSPM、eLORETA、LCMV：先平均 trial、丟壞通道、用刺激前的雜訊共變異白化" />
      <Spec k="微調（r2）" v="fold A：sub-01–04 微調（論文設定）；fold B：sub-05–07 微調；50 輪排程，第 10、50 輪評估" />
    </Body>
    <Note top={860}>論文的設定讓 4 個人的 EEG 在微調時看過，所以加 fold B：每個人都有「沒看過」的分數。</Note>
  </Frame>
);

// ───────────────────────── 12 判定標準 ─────────────────────────

const Criteria: Page = () => (
  <Frame eyebrow="判定" title="看結果之前，先把論文的主張寫成 8 條標準" sub="PLAN.md（11-27）；3 和 8 是論文自己說 DEMIST 會輸的地方">
    <Body top={280} style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 50 }}>
      <div>
        <div style={{ fontSize: 30, fontWeight: 700, color: C.task, marginBottom: 14 }}>模擬考 S1（Fig 2B）</div>
        <Attacker color={C.dark} name="標準 1" what="DLE 中位 8–10 ± 5 mm，而且跟 SNR 無關" />
        <Attacker color={C.dark} name="標準 2" what="SNR ≤ 4 時，DEMIST 顯著贏 eLORETA" />
        <Attacker color={C.gray} name="標準 3" what="SNR 8、16 時，eLORETA 顯著贏 DEMIST" />
        <Attacker color={C.dark} name="標準 4" what="每個 SNR，DEMIST 都顯著贏 MNE" />
      </div>
      <div>
        <div style={{ fontSize: 30, fontWeight: 700, color: C.subj, marginBottom: 14 }}>真實考 Localize-MI（Fig 6、S4）</div>
        <Attacker color={C.dark} name="標準 5" what="DLE 中位 21 ± 5 mm，跟三個基線沒有顯著差別" />
        <Attacker color={C.dark} name="標準 6" what="SD 顯著比三個基線小" />
        <Attacker color={C.dark} name="標準 7" what="AUC 顯著比三個基線高" />
        <Attacker color={C.gray} name="標準 8" what="不微調時，DLE 比 MNE、eLORETA 差" />
      </div>
    </Body>
    <Body top={660}>
      <Box style={{ fontSize: 26, lineHeight: 1.6, color: C.soft }}>
        統計照論文：配對 Wilcoxon 加 Holm。真實考以 session 為單位（61 個），另報 7 個人的平均當穩健性。標準 5–7 用三個同輸入的基線（MNE、dSPM、eLORETA）、fold A 第 10 輪。
      </Box>
    </Body>
    <Note top={880}>標準不成立，不等於論文錯：我們的條件跟作者不一樣（第 5 頁）。</Note>
  </Frame>
);

// ───────────────────────── 13、14 論文沒寫清楚的 10 點 ─────────────────────────

const Guess1: Page = () => (
  <Frame eyebrow="論文沒寫清楚 · 1/2" title="跟訓練有關的 5 點：我們怎麼猜">
    <Body top={210}>
      <Retract n="1" color={C.task} head="SNR 標成 dB，沒有公式 → 當成線性功率比">
        依據：試 3 種讀法，只有這種讓基線對上論文（第 15 頁）。檢查：dB 讀法也跑，判定一樣
      </Retract>
      <Retract n="2" color={C.subj} head="leadfield 單位不知道 → 全部除以同一個常數">
        單位決定罰分強弱：SI 讀法幾乎沒有罰分，FieldTrip mm 讀法強 53 倍；我們取中間（第 16 頁）
      </Retract>
      <Retract n="3" color={C.gray} head="預訓練資料：論文 3 組真資料 → SSVEP＋模擬">
        resting、epilepsy 不公開；MODEL_CARD 也說發布的模型只用 SSVEP＋模擬。沒辦法檢查
      </Retract>
      <Retract n="4" color={C.task} head="模擬頻率：論文寫 6–20 Hz → 10 Hz">
        MODEL_CARD 第 4 點：設定寫錯欄位，論文的結果實際是 10 Hz 做的
      </Retract>
      <Retract n="5" color={C.task} head="參考：作者程式不重新參考 → EEG 和 leadfield 都平均參考">
        Φ = LJ 要成立，兩邊參考要一樣。檢查：真實考不重新參考 77.3 vs 80.9 mm；預訓練沒測（要重練）
      </Retract>
    </Body>
    <Note top={830}>顏色：橘 = 最大的未知數；灰 = 沒辦法檢查；藍 = 有依據，或兩種讀法都跑過。完整清單：STEPS.md 的 C 節、README 第 8、9 節。</Note>
  </Frame>
);

const Guess2: Page = () => (
  <Frame eyebrow="論文沒寫清楚 · 2/2" title="跟評估有關的 5 點：我們怎麼猜">
    <Body top={210}>
      <Retract n="6" color={C.task} head="微調：論文寫 10 輪，設定檔寫 50 輪 → 兩個都評估">
        照 50 輪的學習率排程跑，第 10、50 輪各評估一次；設定檔是作者從實際那次讀回來的。判定一樣
      </Retract>
      <Retract n="7" color={C.task} head="一個 session 怎麼算分：論文沒寫 → 每個 trial 算功率再平均">
        另外試 2 種：先平均 trial 再送進模型、先平均源活動再算功率。最好的仍是 55–78 mm
      </Retract>
      <Retract n="8" color={C.task} head="SD 權重：論文寫 P，評估程式用 P² → 用 P²">
        論文的數字是評估程式產生的。P 權重的版本也存（sd_p 欄）
      </Retract>
      <Retract n="9" color={C.task} head="電極貼到 Colin27：程式沒公開 → 自己寫 9 參數對齊">
        設定檔寫 traditional（= FieldTrip cfg.warp）。跟 7 參數等比版比，DLE 只差 0.3–1.8 mm
      </Retract>
      <Retract n="10" color={C.subj} head="基線的頭模型：論文說「同樣的輸入」→ 主要用 Colin27">
        但論文的基線數字最像個人頭模型（第 17 頁）。主要比同輸入，論文式另外報
      </Retract>
    </Body>
    <Note top={830}>微調有兩組：fold A 照論文，fold B 補充。標準 5–7 都用 fold A 第 10 輪（論文正文的設定）。</Note>
  </Frame>
);

// ───────────────────────── 15–17 怎麼猜：三個例子 ─────────────────────────

const GuessSnr: Page = () => (
  <Frame eyebrow="怎麼猜 · 例子 1" title="SNR 沒有公式：用不需要訓練的基線把它猜出來" sub="s1_snr_probe.py：同一批模擬，3 種讀法各跑一次 MNE、eLORETA；那時 DEMIST 還沒訓練（修訂 1，11-27）">
    <Body top={270}>
      <Spec k="論文 Fig 2B" v="MNE 從約 94 降到 22 mm；eLORETA 在高 SNR 約 0 mm、雜訊大時上升" />
      <Spec k="功率比 ✓" v="MNE 87.2 → 22.8 mm；eLORETA 52.5 → 0.0 mm（SNR 0.2 → 16）：最像，採用" />
      <Spec k="振幅比" v="MNE 107.1 → 21.8 mm；eLORETA 106.2 → 0.0 mm：雜訊太大" />
      <Spec k="dB" v="MNE 24.9 → 21.8 mm；eLORETA 18.3 → 0.0 mm：雜訊太小（振幅、功率的 dB 是同一個比）" />
    </Body>
    <Body top={630}>
      <Box style={{ fontSize: 26, lineHeight: 1.6, color: C.soft }}>
        採用功率比，訓練和測試都用它。之後測試集照 MODEL_CARD 重產（修訂 2），最後的基線：MNE 90.2 → 21.2 mm、eLORETA 48.0 → 0.0 mm。
      </Box>
    </Body>
    <Note top={800}>這是用基線校正雜訊大小。所以第 18 頁第 2 步「基線對上論文」有一部分是我們調出來的，不能當獨立的證據。程式裡另有一行「振幅 dB」，跟功率 dB 是同一個比，但那一行寫錯運算順序，算成 10^((s/20)²)，不是它的名字；不影響選擇。</Note>
  </Frame>
);

const GuessLf: Page = () => (
  <Frame eyebrow="怎麼猜 · 例子 2" title="leadfield 的單位決定罰分強弱，論文沒寫" sub="loss = 重建誤差 + 0.1 × 罰分；leadfield 放大 c 倍，罰分就弱 c² 倍。D2：直接算出 loss 的最佳解（論文沒有）">
    <Fig src={figD2} w={1440} top={262} left={240} />
    <Note top={878}>我們的單位（紅虛線）：練到完美，SNR ≤ 4 也只有 82–110 mm。FieldTrip mm 讀法（青）接近 eLORETA。DEMIST 實際（紅實線）的 loss 是最佳解的 11.7 倍：它沒練到這個最佳解。</Note>
  </Frame>
);

const GuessHead: Page = () => (
  <Frame eyebrow="怎麼猜 · 例子 3" title="論文的真實考基線，比較像用個人頭模型" sub="頭模型（Colin27 模板／資料集附的個人頭模型）× 時間窗（200 點／刺激峰值 ±2 ms）；虛線 = 論文 Fig 6">
    <Fig src={figLmiBase} w={1440} top={262} left={240} />
    <Note top={878}>個人頭模型的 DLE 最接近論文（27.4／23.2／28.1 vs 約 27／19／25 mm）；右圖：模板上答案離最近的源點 8.8 mm，個人頭模型 2.2 mm。判定用同輸入（Colin27、200 點）比，論文式另外報。</Note>
  </Frame>
);

// ───────────────────────── 18 驗證梯子、19 卡在第 5 步 ─────────────────────────

const Ladder: Page = () => (
  <Frame eyebrow="驗證" title="一小步一小步：每一步拿論文的一個數字當考題" sub="前一步過了才走下一步；失敗時知道錯在哪一步">
    <Body top={270}>
      <RungHead />
      <Rung n="1" color={C.green} what="頭模型、leadfield（a0）" target="頭模型內附的 leadfield" mark="✓" ours="逐源點相關中位 0.967" />
      <Rung n="2" color={C.green} what="模擬＋基線（a1、s1_baselines）" target="Fig 2B：MNE、eLORETA 的曲線" mark="✓" ours="MNE 90 → 21 mm；eLORETA 高 SNR 0 mm" />
      <Rung n="3" color={C.green} what="loss 公式（model_io、d2）" target="作者程式自己算的 loss" mark="✓" ours="我們 0.3284，作者程式 0.3291" />
      <Rung n="4" color={C.gray} what="短訓練（約 1 萬步）" target="論文沒有中途的數字" mark="—" ours="48.4 mm，還在降" />
      <Rung n="5" color={C.subj} what="完整預訓練（p_pretrain）" target="Fig 2B：DEMIST 8–10 mm" mark="✗" ours="25–29 mm（只練 17 %）" />
      <Rung n="6" color={C.gray} what="真實考的基線（r0、r1）" target="Fig 6：約 27／19／25 mm" mark="≈" ours="模板差 6–11 mm；個人頭模型接近" />
      <Rung n="7" color={C.subj} what="真實考的 DEMIST（r2）" target="Fig 6：約 21 mm" mark="✗" ours="90.5 mm（微調 10 輪）" />
    </Body>
    <Note top={866}>前 3 步過了：程式寫錯的機會小。第 2 步的 SNR 讀法是用這一步選的（第 15 頁）。卡在第 5 步：它沒過，第 7 步的失敗就分不出原因。8 條標準成立 2 條（3、8）。</Note>
  </Frame>
);

const Stuck: Page = () => (
  <Frame eyebrow="卡在第 5 步" title="預訓練：誤差還在降，但離論文的 8–10 mm 很遠">
    <Fig src={figCurve} w={1200} top={210} left={360} />
    <Note top={878}>每 5 個 epoch 的存檔各跑一次 S1 子集（952 筆）：48.4 → 25.6 mm，最後 24,000 步只少 1.9 mm。同時雜訊大時地圖變散（SD 44 → 59 mm、AUC 0.96 → 0.90）。</Note>
  </Frame>
);

// ───────────────────────── 20 下一步 ─────────────────────────

const Next: Page = () => (
  <Frame eyebrow="DISCUSSION · 下一步" title="想請老師一起決定的三件事">
    <Body top={220}>
      <DQ n="Q1" color={C.task} head="寫信問作者三件事">
        leadfield 的單位、Localize-MI 怎麼算一個 session 的分數、能不能給訓練好的權重。最便宜，也最能分開兩個未知數
      </DQ>
      <DQ n="Q2" color={C.subj} head="等步數的小實驗：罰分加強 53 倍">
        其他全部不變，練 9,375 步，跟現在同步數的存檔（48.4 mm）比每個 SNR。Mac 約 5 小時
      </DQ>
      <DQ n="Q3" color={C.gray} head="用 4090 跑完整版">
        batch 16 一步要約 27 GB；4090（24 GB）改成 8 筆 × 累積 2 次，數學上一樣。80,000 步估 6–10 小時（沒實測）
      </DQ>
    </Body>
    <Note top={820}>如果作者給權重：直接用我們的評估程式測他們的模型，就能把「訓練」和「評估」兩個問題分開。</Note>
  </Frame>
);

// ───────────────────────── 講稿 ─────────────────────────

export const notes: (string | undefined)[] = [
  `【開場】
今天報告 DEMIST 的重現。DEMIST 是老師給的源定位論文。
今天只講方法：程式在做什麼、邏輯是什麼、論文沒寫清楚的地方我們怎麼猜。
結果的細節在說明書第 11、12 章，今天只在最後帶到。
【一句話】
程式照論文的每一步走。不用訓練的步驟都對上論文。卡在完整預訓練。`,
  `【這一頁】
今天的論證有四段。
第一段：程式照論文的每一步走。我們把論文的方法拆成 26 個步驟。每一步寫三件事：論文寫什麼、作者程式做什麼、我們做什麼。模型直接用作者的程式。
第二段：論文沒寫清楚的 10 點。每一點寫下猜法、依據、怎麼檢查。能跑兩種讀法的，兩種都跑。
第三段：一小步一小步驗證。每一步拿論文的一個數字當考題。前 3 步過了，卡在第 5 步。
第四段：下一步，想請老師一起決定。
【不代表什麼】
今天不是要說論文錯。我們只練了作者 17 % 的步數，還少兩組資料。`,
  `【做法】
DEMIST 是一個 transformer。它從頭皮 EEG 估計皮質上 5,003 個點的電流。
輸入有四樣：EEG 窗、電極座標、leadfield、eLORETA 權重。
leadfield 是頭模型算出來的增益表：每個源點放 1 單位電流，每個電極收到多少。
模型有兩條 encoder：一條讀 EEG 和電極座標；一條讀 leadfield，替每個源點做一個 token。
decoder 一次產生 150 個源點，一直到 5,003 個點都產生。
【loss】
訓練不需要答案。模型估出電流 J，用 leadfield 投回頭皮，跟原本的 EEG 比。
再加 0.1 倍的 eLORETA 罰分，讓答案不要太大、太散。
【代表什麼】
DEMIST 學的是「解反問題」，不是背答案。
所以重現要讓四件事一樣：模型、loss、資料、設定。
【不代表什麼】
loss 不用答案，不代表訓練資料不重要。資料決定模型看過什麼樣的 EEG。`,
  `【三份來源】
論文、作者公開的程式、作者附的 MODEL_CARD。這三份有時候不一致。
【三個原則】
一、論文和作者程式不一樣時，跟作者程式。理由：論文的數字是那份程式跑出來的。
例外是參考方式。EEG 和 leadfield 要用同一種參考，Φ = LJ 才成立。所以我們兩邊都做平均參考。
二、兩邊都不清楚時，兩種讀法都跑，看結論會不會變。
三、先決定、寫下來，再看結果。8 條標準在 11-27 寫好。兩次修訂都在 DEMIST 評估之前，那時只看過基線。
【代表什麼】
結果不好時，我們可以說：設定不是看了結果才調的。
【不代表什麼】
有些地方三份來源都沒寫，只能猜。第 13 到 17 頁一點一點講。`,
  `【這一頁】
有 5 件事，我們做不到跟作者一樣。
一、預訓練資料。作者還有 resting、epilepsy 兩組資料，不公開。我們每個 epoch 3 萬窗，作者約 14.7 萬窗。
14.7 萬是從作者的步數推的：每個 epoch 9,168 步，乘上 batch 16。
二、訓練長度。論文的圖用 467,568 步。我們跑 80,000 步，約 17 %。Mac 運算 46.6 小時。
三、頭模型軟體。作者用 FieldTrip。我們沒有 MATLAB，用 MNE-Python。跟頭模型內附的 leadfield 比，相關 0.967。
四、leadfield 檔沒公開，單位不知道。這是最大的未知數，第 16 頁講。
五、電極對齊的程式沒公開。我們自己寫同一種 9 參數轉換。
【代表什麼】
結果不好時，照事先的約定，我們寫「可能訓練不足」，不寫「論文錯」。
【不代表什麼】
不代表這 5 件就是原因。哪一件最關鍵，要再做實驗才知道。`,
  `【做法】
程式名稱的字母就是階段。
a 是準備：a0 頭模型、a1 模擬、a2 SSVEP、a3 雙源模擬。r0 處理 Localize-MI。
p 是預訓練。s 是模擬考，r 是真實考。stats 判定 8 條標準。d 是診斷，論文沒有。
共用的工具放在 common、model_io、lmi_lib。
每支程式開頭都寫：對應論文哪一節、輸入、輸出、用法。
【怎麼對論文】
STEPS.md 照論文的順序，把 26 個方法步驟和 10 個結果圖表，各對到一支程式。
【不代表什麼】
作者的程式我們只在本機用。它沒有授權，所以不放到 GitHub。`,
  `【做法】
a0 在 Colin27 頭模型上算 leadfield。Colin27 是論文用的模板頭。
5,003 個源點在皮質上，62 個電極在頭皮上。
我們用 MNE-Python 做 3 層 BEM：頭皮、顱骨、腦。導電率 0.3、0.006、0.3。
圖是 leadfield 的一欄：一個源點放 1 單位電流，每個電極收到多少。
左邊是增益最大的源點，離最近電極 20 mm。中間是增益最小的，離電極 63 mm，增益只有左邊的 0.132 倍。
【結果】
EEGLAB 的頭模型檔本來就附一份 leadfield，叫 K。它不是作者的檔。我們的跟它逐源點比，相關中位 0.967。
eLORETA 權重也自己算：α 0.05 相對 trace，23 次迭代收斂。
【代表什麼】
空間分布對得上，所以換軟體不是大問題。
【不代表什麼】
振幅比中位 0.686，大小不一樣。所以 leadfield 的尺度要另外處理，第 16 頁講。`,
  `【模擬（a1）】
單源、雙源、3 到 10 個源，各佔三分之一。
每個源是 10 Hz 正弦，隨機相位，單位振幅，方向垂直皮質。
加白雜訊，SNR 從 0.2 到 16 均勻抽。SNR 是訊號功率除以雜訊功率。
62 通道、100 Hz、200 點，共 6,960 窗，跟作者一樣多。
【真 EEG（a2）】
清華 SSVEP 35 人。去掉 CB1、CB2 兩個電極，剩 62 個。250 Hz 降到 100 Hz。
每個 trial 6 秒，切成 3 個 2 秒窗。
受試者層級切分：S1 到 S32 訓練，S33 到 S35 驗證。
【前處理】
每個窗一個全域 z-score，跟作者程式一樣。EEG 和 leadfield 都做平均參考，這是我們加的。
【不代表什麼】
論文說模擬是 6 到 20 Hz、64 通道。我們用 10 Hz、62 通道，因為 MODEL_CARD 說論文的結果是這樣做的。`,
  `【做法】
模型直接 import 作者的程式，設定照作者的 pretrain.yaml。我們沒有重寫模型，所以架構一定一樣。
參數 15,250,200 個，跟論文 Table S1 的 15.25 M 一樣。
訓練迴圈是我們自己寫的，因為要在 Mac 上控制時間。設定照作者的 HF Trainer：
AdamW、lr 1e-4、weight decay 0.01、batch 16、bf16、梯度裁切 1.0、Xavier 初始化、種子 42。
【修正過的地方】
第一版漏了兩個細節：Xavier 初始化、bias 不做 weight decay。
逐行比對作者程式後補上，從頭重跑。第一版跑了 5 小時，作廢。
【工程問題】
Mac 的 MPS 有記憶體洩漏，每步約 2.5 MB。看守程式在每個 epoch 存檔後重啟，共重啟 12 次。
螢幕闔上時 Mac 會睡眠，所以預算用步數，不用時間。
【不代表什麼】
自寫迴圈可能有小差別，例如資料順序。我們用同樣的種子，但不保證每一步都相同。`,
  `【S1】
68 個腦區，每區隨機 10 個源點，7 個 SNR。2 個腦區只有 8 點，所以是 4,732 筆。
論文寫 4,760。MODEL_CARD 寫每個 SNR 676 筆，我們跟 MODEL_CARD。
源點跨 SNR 固定，只換雜訊，所以可以配對比較。
【雙源】
論文 Fig 5。源點到最近電極的距離分深、中、淺三層；兩個源的距離分近、中、遠三組。
組成 5 種組合，每種 100 對。每種幾對論文沒寫，我們定 100。
【基線】
MNE 用 MNE-Python 預設：λ² 1/9、depth 0.8。eLORETA 用論文的 α 0.05。
【三個分數】
DLE：功率最大的源點，離答案幾 mm。
SD：地圖多散，用功率平方加權。
AUC：離答案 20 mm 內的源點算正例，看它們有沒有排在前面。
三個都照作者的評估程式。
【統計】
每個 SNR 配對 Wilcoxon，兩個方向分開檢定，Holm 跨 7 個 SNR，同論文。`,
  `【資料】
Localize-MI：7 個病人，61 個 session。顱內電極刺激時，頭皮的 256 通道 EEG 同時記錄。
答案是兩個刺激接點的中點，所以知道真的源在哪。
【對齊（r0）】
DEMIST 只認 Colin27 的 5,003 個源點。所以每個人的電極要貼到 Colin27 頭上。
作者用 FieldTrip 的 traditional 對齊，9 個參數。程式沒公開，我們自己實作。刺激點用同一個轉換。
【DEMIST 的輸入】
照作者程式：重取樣到 1000 Hz，取最後 200 點，就是 −190 到 +10 ms。256 通道全用，壞通道也留著。
【基線（r1）】
MNE、dSPM、eLORETA、LCMV。照常規做：先把 trial 平均，丟壞通道，用刺激前的雜訊共變異白化。
【微調（r2）】
論文用 sub-01 到 04 微調，7 個人都評估。這樣有 4 個人的 EEG 在微調時看過。
所以我們另做 fold B：用 sub-05 到 07 微調，評估 sub-01 到 04。
設定照作者的 finetune.yaml：batch 6、lr 5e-5、線性遞減。50 輪的排程，第 10、50 輪各評估一次。
【不代表什麼】
DEMIST 和基線的算法不完全一樣，例如先不先平均 trial。這是照論文和作者程式的寫法，不是我們選的。`,
  `【做法】
看結果之前，我們把論文的主張寫成 8 條可以判定的標準。
1 到 4 是模擬考，對應 Fig 2B。5 到 8 是真實考，對應 Fig 6 和 Fig S4。
3 和 8 是論文自己說 DEMIST 會輸的地方：高 SNR 輸 eLORETA、不微調時輸基線。
統計照論文：配對 Wilcoxon 加 Holm。真實考以 session 為單位，另報 7 個人的平均當穩健性。
【代表什麼】
判定是事先定的，不會因為看到結果而改。
【不代表什麼】
標準不成立，不等於論文錯。我們的條件跟作者不一樣，第 5 頁的 5 件事。`,
  `【這一頁】
論文沒寫清楚、跟訓練有關的 5 點。
一、SNR。論文標成 dB，沒有公式。我們試 3 種讀法，選讓基線對上論文的那種：線性功率比。dB 讀法也跑了，判定一樣。第 15 頁有細節。
二、leadfield 單位。作者的檔案沒公開，單位決定罰分強弱。我們把所有 leadfield 除以同一個常數，取中間。這是最大的未知數，第 16 頁講。
三、預訓練資料。只有 SSVEP 公開。MODEL_CARD 說發布的模型只用 SSVEP 和模擬；但它的步數，只有四組資料都用才對得上。
四、模擬頻率。照 MODEL_CARD，用 10 Hz。
五、參考。作者程式不重新參考。我們兩邊都平均參考，因為 Φ = LJ 要成立。
真實考的部分有檢查：不重新參考是 77.3 mm，平均參考是 80.9 mm，結論一樣。預訓練的部分沒測，要重練才知道。
【顏色】
橘色：最大的未知數。灰色：沒辦法檢查。藍色：有依據，或兩種讀法都跑過。`,
  `【這一頁】
論文沒寫清楚、跟評估有關的 5 點。
六、微調輪數。論文寫 10，設定檔寫 50。作者說 50 是從實際那次讀回來的。
我們照 50 輪的學習率排程跑，在第 10、50 輪各評估一次。兩種讀法都有，判定一樣。
七、真實考怎麼算一個 session 的分數。論文沒寫。我們每個 trial 算源功率，再平均。
另外試兩種：先把 trial 平均再送進模型；先平均源活動，再算功率。最好的是後者，還是 55 到 78 mm，遠比基線差。
八、SD 的權重。論文 Table 1 寫用功率 P，作者的評估程式用 P 平方。論文的數字是程式產生的，所以用 P 平方。P 的版本也存了。
九、電極對齊。程式沒公開，設定檔寫 traditional。我們自己實作 9 參數版本。跟舊的 7 參數版比，DLE 只差 0.3 到 1.8 mm。
十、基線的頭模型。論文說所有方法拿到同樣的輸入。但論文基線的數字最像個人頭模型。我們主要用同輸入比，論文式另外報。第 17 頁講。`,
  `【問題】
論文說 SNR 是 0.2 到 16 dB，但沒給公式。讀法不同，雜訊大小就差很多。
【做法】
DEMIST 還沒訓練時，我們用不需要訓練的基線來猜。
同一批模擬，3 種讀法各跑一次 MNE 和 eLORETA，看哪種的誤差曲線像論文 Fig 2B。
論文 Fig 2B：MNE 在 SNR 最低時約 94 mm，降到 22 mm；eLORETA 在高 SNR 約 0。
【結果】
功率比最像：MNE 87.2 降到 22.8 mm，eLORETA 52.5 降到 0。
dB 讀法，MNE 在最低 SNR 只有 24.9 mm，雜訊太小。振幅比在最低 SNR 兩個都超過 100 mm，雜訊太大。
程式裡另有一行「振幅 dB」。振幅和功率的 dB 是同一個比，所以它不算第 4 種。那一行還寫錯運算順序，算出來的不是它的名字。不影響選擇。
【代表什麼】
論文的「dB」其實是線性功率比的數值。我們的訓練和測試都用這個讀法。
【不代表什麼】
這是用基線校正雜訊大小。所以第 18 頁第 2 步「基線對上論文」有一部分是我們調出來的，不能當獨立的證據。`,
  `【問題】
loss 等於重建誤差，加 0.1 乘罰分。leadfield 放大 c 倍，重建那一項不變，罰分就弱 c 平方倍。
所以 leadfield 的單位決定罰分強弱。作者的 leadfield 檔沒公開。
【三種讀法】
SI 單位：罰分幾乎是 0。
FieldTrip 毫米：罰分比我們強約 53 倍，接近標準 eLORETA。
我們：62 通道那組 trace(LW⁻¹Lᵀ)/C 等於 1，在兩者中間。
【做法】
這個 loss 對每個時間點都有公式解。我們直接算出「練到完美」的答案，看三種讀法下會定位得多準。這是診斷 D2，論文沒有。
【結果】
我們的單位，紅虛線：練到完美，SNR 4 以下也只有 82 到 110 mm。
FieldTrip 毫米讀法，青線：接近 eLORETA。
DEMIST 實際的 loss 是最佳解的 11.7 倍：它沒練到這個最佳解。
【代表什麼】
單位的猜法，可能比訓練量更關鍵。照我們的單位一直練下去，雜訊大時可能更差。
【不代表什麼】
不代表作者用的是 FieldTrip 毫米。要問作者，或照那個單位重練一次才知道。`,
  `【問題】
論文說所有方法拿到同樣的輸入。但我們的基線比論文差 6 到 11 mm。
基線不用訓練，所以這個差距跟訓練無關。
【做法】
兩個因素交叉：頭模型（Colin27 模板、資料集附的個人頭模型）× 時間窗（200 點窗、刺激峰值前後 2 ms）。
【結果】
個人頭模型最接近論文：27.4、23.2、28.1 mm；論文約 27、19、25。時間窗只差 1 到 3 mm。
右圖是原因之一：模板上，答案離最近的源點就有 8.8 mm；個人頭模型只有 2.2 mm。
【代表什麼】
論文的基線很可能用個人頭模型，但 DEMIST 用 Colin27 模板。如果是這樣，兩邊不是同樣的輸入，而且對 DEMIST 不利。
【我們怎麼做】
判定標準用同一種輸入比較：Colin27、200 點窗。這才公平。論文式的基線另外報。
【不代表什麼】
只是「最像」。論文沒有寫，不能確定。`,
  `【做法】
一小步一小步驗證：每一步拿論文的一個數字當考題，這一步過了才走下一步。
【結果】
第 1 步：頭模型。相關 0.967，過。
第 2 步：模擬加基線。MNE 從 90 降到 21 mm，eLORETA 高 SNR 是 0，跟論文一樣，過。但 SNR 讀法是用這一步選的。
第 3 步：loss。今天重新檢查：在 952 筆模擬上，我們照公式算 0.3284，作者程式自己算 0.3291，差不到 0.002，過。
第 4 步：短訓練。論文沒有中途的數字，只能看趨勢。
第 5 步：完整預訓練。論文 8 到 10 mm，我們 25 到 29 mm，沒過。
第 6 步：真實考的基線。模板差 6 到 11 mm，個人頭模型接近。
第 7 步：真實考的 DEMIST。論文約 21 mm，我們 90.5 mm。
【代表什麼】
前 3 步過了，所以程式寫錯的機會小。卡在第 5 步。
【不代表什麼】
第 5 步沒過，第 7 步的失敗就分不出原因：可能是預訓練不夠，也可能是真實考本身的問題。
8 條標準成立 2 條，第 3 和第 8 條，都是論文說 DEMIST 會輸的地方。`,
  `【做法】
每 5 個 epoch 存一次檔。每個存檔跑一次 S1 子集：每個腦區前 2 點，952 筆。
【結果】
誤差從 48.4 降到 25.6 mm，還在降，但越來越慢。最後 24,000 步只少 1.9 mm。
論文的 8 到 10 mm 在 467,568 步，在這張圖右邊很遠的地方。
同時，雜訊大時地圖變散：SD 從 44 變 59 mm，AUC 從 0.96 變 0.90。
【代表什麼】
只看這張圖，「訓練不夠」說得通。
但第 16 頁的診斷顯示：照我們的單位練到完美，雜訊大時也不準。所以單位可能更關鍵。
【不代表什麼】
不能用這條曲線外推到 467,568 步。`,
  `【三個選項】
Q1：寫信問作者三件事。leadfield 的單位、Localize-MI 怎麼算一個 session 的分數、能不能給訓練好的權重。
最便宜，也最能分開兩個未知數。如果有權重，可以直接用我們的評估程式測他們的模型。
Q2：等步數的小實驗。罰分加強 53 倍，其他全部不變，練 9,375 步。
跟現在同步數的存檔比，那時是 48.4 mm。Mac 約 5 小時。如果雜訊大時變好，就支持「單位是關鍵」。
Q3：用 4090 跑完整版。我量過：batch 16 一步要約 27 GB，4090 只有 24 GB。
改成 8 筆累積 2 次，數學上一樣。80,000 步估 6 到 10 小時，作者的步數估 1.5 到 2.5 天，都沒實測。
程式還要改裝置設定。
【想請老師決定】
要不要寫信給作者？GPU 時間要不要花在這裡？`,
];

export const meta: SlideMeta = {
  title: 'DEMIST 重現：程式與我們的猜法',
  createdAt: '2026-11-30T14:18:43.553Z',
};

export default [
  Cover,
  Overview,
  Demist,
  Approach,
  Gaps,
  Flow,
  Prep1,
  Prep2,
  Model,
  Tests1,
  Tests2,
  Criteria,
  Guess1,
  Guess2,
  GuessSnr,
  GuessLf,
  GuessHead,
  Ladder,
  Stuck,
  Next,
] satisfies Page[];
