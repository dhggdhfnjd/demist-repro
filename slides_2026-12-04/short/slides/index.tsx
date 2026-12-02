import { type DesignSystem, type Page, type SlideMeta, type SlideTransition, useSlidePageNumber } from '@open-slide/core';
import type { CSSProperties, ReactNode } from 'react';
// 數據圖：claude_experiments/demist_repro_20261127/code/manual_figs.py 從結果檔直接用 matplotlib 出的 PNG（說明書的同一批圖）。
// 這裡只放圖，不改圖、不疊字。由 reports/professor_meetings/2026-12-04_demist-repro/code/collect_figs.py 複製進 assets/。
import figCurve from './assets/fig_learning_curve.png';

// 精簡版（10 頁）：完整版 slides/demist-repro 的子集，給教授看的版本，只放有數字佐證的內容。數字來源同完整版的逐頁出處表（reports/professor_meetings/2026-12-04_demist-repro/README.md）。
// pptx-sections: Cover=開場 Demist=程式 Guess=論文沒寫清楚的地方 Ladder=驗證與下一步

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
      <span>DEMIST 重現進度 · 2026-12-04</span>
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
        DEMIST 重現進度
      </h1>
      <p style={{ fontSize: 34, color: C.soft, margin: '44px 0 0', lineHeight: 1.5 }}>程式已對齊論文；預訓練後的準度還差一截，原因還分不開</p>
      <p style={{ fontSize: 26, color: C.muted, margin: '28px 0 0', lineHeight: 1.5 }}>
        Chuang &amp; Chen 2027 · Advanced Engineering Informatics 77:105412 · Mac 縮小版重現
        <br />
        黃立達　指導教授：魏群樹
      </p>
    </div>
  </div>
);

// ───────────────────────── 2 一句話 ─────────────────────────

const Summary: Page = () => (
  <Frame eyebrow="結論" title="程式已對齊論文，模型準度還差一截">
    <Body top={250} style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 26 }}>
      <QCard letter="1" color={C.task} title="程式已對齊" q="模型和 loss 用作者公開的程式。頭模型、基線、loss 三項檢查都對上論文" />
      <QCard letter="2" color={C.subj} title="論文未寫明 10 處" q="最關鍵的是 SNR 定義和 leadfield 單位。有依據的照依據，沒有的兩種讀法都跑" />
      <QCard letter="3" color={C.dark} title="預訓練未達標" q="練到作者 17 % 的步數。模擬考 DLE 25–29 mm，論文 8–10 mm" />
    </Body>
    <Body top={720}>
      <Box style={{ fontSize: 26, lineHeight: 1.6, color: C.soft }}>
        差距有三個可能的原因：<b style={{ color: C.dark }}>訓練量、leadfield 單位、評估算法</b>。目前還分不開。
      </Box>
    </Body>
  </Frame>
);

// ───────────────────────── 3 DEMIST 在做什麼 ─────────────────────────

const Demist: Page = () => (
  <Frame eyebrow="背景 · DEMIST" title="DEMIST：用 transformer 從頭皮 EEG 估皮質電流" sub="論文 §2.2–2.3；作者程式 github.com/CCHENYUCHI/DEMIST-EEG-Source-Localization（commit aa2092f）">
    <Body top={290} style={{ display: 'flex', gap: 12 }}>
      <Pipe w={368} color={C.gray} title="輸入" sub="EEG 窗 62 × 200、電極座標、leadfield L（62 × 5,003 × 3）、eLORETA 權重 W" />
      <Arr />
      <Pipe w={368} color={C.task} title="DEMIST" sub="EEG encoder＋leadfield encoder＋自迴歸 decoder；15,250,200 個參數" />
      <Arr />
      <Pipe w={368} color={C.task} title="輸出 J" sub="5,003 個源點 × 3 方向 × 200 點的電流" />
      <Arr />
      <Pipe w={368} color={C.subj} title="loss（不用答案）" sub="mean((L·J − x)²) + 0.1 × mean(Jᵀ W J)" />
    </Body>
    <Body top={600}>
      <Box style={{ fontSize: 26, lineHeight: 1.6, color: C.soft }}>
        <b style={{ color: C.dark }}>自監督</b>：loss 只比較 L·J 與原本的 EEG，不用源的位置。評估時才用答案：模擬資料的源點、Localize-MI 的顱內刺激點。
      </Box>
    </Body>
    <Note top={830}>模型和 loss 直接用作者的程式，所以這兩項一定一樣。會不一樣的是資料和設定。</Note>
  </Frame>
);

// ───────────────────────── 4 程式五段 ─────────────────────────

const Flow: Page = () => (
  <Frame eyebrow="程式" title="程式分五段；模型與 loss 用作者的版本" sub="claude_experiments/demist_repro_20261127/code/（私人 GitHub repo demist-repro）">
    <Body top={290} style={{ display: 'flex', gap: 12 }}>
      <Pipe w={280} color={C.gray} title="準備" sub="重建頭模型、leadfield；訓練資料 30,000 窗" />
      <Arr />
      <Pipe w={280} color={C.task} title="預訓練" sub="作者的模型與 loss；Mac 46.6 小時、80,000 步" />
      <Arr />
      <Pipe w={280} color={C.task} title="考試" sub="模擬考（答案已知）；真實考 Localize-MI" />
      <Arr />
      <Pipe w={280} color={C.dark} title="判定" sub="看結果前，先寫好 8 條標準" />
      <Arr />
      <Pipe w={280} color={C.subj} title="診斷" sub="找沒重現的原因（論文沒有這段）" />
    </Body>
    <Body top={640}>
      <Box style={{ fontSize: 26, lineHeight: 1.6, color: C.soft }}>
        作者<b style={{ color: C.dark }}>沒公開</b>訓練好的權重、leadfield 檔、訓練資料（GitHub release 是空的，12-01 再查一次）。所以頭模型和 leadfield 我們自己重建，模型自己練。
      </Box>
    </Body>
    <Note top={860}>Localize-MI：7 個病人、61 個 session，在腦裡電刺激，同時記頭皮 EEG，所以知道真正的源在哪。作者的程式沒有授權檔：只在本機用，不放進我們的 GitHub。</Note>
  </Frame>
);

// ───────────────────────── 5 對不齊的事 ─────────────────────────

const Gaps: Page = () => (
  <Frame eyebrow="限制" title="有 4 項無法跟作者一致" sub="這 4 項都可能影響準度">
    <Body top={262}>
      <Spec k="資料" v="作者：SSVEP＋resting＋epilepsy＋模擬，每個 epoch 約 14.7 萬窗。我們：SSVEP＋模擬，3 萬窗（另兩組不公開）" />
      <Spec k="訓練長度" v="論文的圖用 467,568 步。我們 80,000 步，是 17 %" />
      <Spec k="頭模型" v="作者用 FieldTrip。我們用 MNE-Python；跟 EEGLAB 附的 leadfield 比，相關 0.967" />
      <Spec k="單位" v="作者的 leadfield 檔沒公開，單位不知道（下一頁例子 2）" />
    </Body>
    <Note top={800}>14.7 萬由作者的步數推算：每個 epoch 9,168 步 × batch 16。兩邊 batch 都是 16，所以訓練量用總步數比較。</Note>
  </Frame>
);

// ───────────────────────── 6 怎麼猜：三個例子 ─────────────────────────

const Guess: Page = () => (
  <Frame eyebrow="論文未寫明處" title="論文未寫明的地方：影響最大的三個" sub="原則：論文與作者程式不同時跟程式；兩邊都不清楚時，兩種讀法都跑">
    <Body top={262}>
      <Retract n="1" color={C.task} head="SNR 沒有公式 → 當成功率比">
        試 3 種讀法，只用不需要訓練的基線（MNE、eLORETA）比；功率比最像論文 Fig 2B。dB 讀法也跑了，判定一樣
      </Retract>
      <Retract n="2" color={C.subj} head="leadfield 單位不知道 → 全部除以同一個常數">
        單位決定罰分強弱：SI 單位罰分幾乎是 0；FieldTrip 毫米比我們強 53 倍。我們取中間。這是最大的未知數
      </Retract>
      <Retract n="3" color={C.subj} head="真實考基線的頭模型 → 主要用模板頭（同輸入）">
        論文說所有方法拿同樣的輸入。但用模板頭，基線比論文差 6–11 mm；用個人頭就接近論文。論文式另外報
      </Retract>
    </Body>
    <Note top={820}>藍＝有依據，兩種讀法都跑過；橘＝目前最大的未知數。其餘 7 處見 STEPS.md 的 C 節。</Note>
  </Frame>
);

// ───────────────────────── 7 驗證梯子 ─────────────────────────

const Ladder: Page = () => (
  <Frame eyebrow="逐步驗證" title="前 3 步對上論文，卡在預訓練" sub="每一步用論文的一個數字檢查；通過才往下">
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
    <Note top={866}>前 3 步過了：程式寫錯的機會小。卡在第 5 步：它沒過，第 7 步的失敗就分不出原因。第 2 步的 SNR 讀法是用這一步選的，不算獨立證據。</Note>
  </Frame>
);

// ───────────────────────── 8 學習曲線 ─────────────────────────

const Stuck: Page = () => (
  <Frame eyebrow="第 5 步 · 預訓練" title="DLE 還在降，但離論文的 8–10 mm 仍遠">
    <Fig src={figCurve} w={1200} top={210} left={360} />
    <Note top={878}>每 5 個 epoch 的存檔各跑一次 S1 子集（952 筆）：48.4 → 25.6 mm，最後 24,000 步只少 1.9 mm。同時雜訊大時地圖變散（SD 44 → 59 mm、AUC 0.96 → 0.90）。</Note>
  </Frame>
);

// ───────────────────────── 9 目前結論與限制 ─────────────────────────

const Sure: Page = () => (
  <Frame eyebrow="現況" title="已驗證的，與尚未釐清的">
    <Body top={240} style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 50 }}>
      <div>
        <div style={{ fontSize: 30, fontWeight: 700, color: C.task, marginBottom: 14 }}>已驗證</div>
        <Attacker color={C.task} name="程式" what="模型、loss 與作者程式一致（loss 0.3284 vs 0.3291，952 筆）" />
        <Attacker color={C.task} name="頭模型" what="與 EEGLAB 附的 leadfield 相關中位 0.967" />
        <Attacker color={C.task} name="基線" what="模擬考 MNE、eLORETA 的曲線與論文 Fig 2B 一致" />
        <Attacker color={C.task} name="預訓練" what="80,000 步（17 %）：S1 DLE 25–29 mm，仍在下降" />
      </div>
      <div>
        <div style={{ fontSize: 30, fontWeight: 700, color: C.subj, marginBottom: 14 }}>尚未釐清</div>
        <Attacker color={C.subj} name="差距原因" what="訓練量、leadfield 單位、評估算法，三者還分不開" />
        <Attacker color={C.subj} name="真實考" what="90.5 mm：第 5 步沒過，不能單獨歸因" />
        <Attacker color={C.subj} name="資料差異" what="少 resting、epilepsy 兩組資料，影響不知道" />
        <Attacker color={C.subj} name="4090 時間" what="只是估計，還沒實測" />
      </div>
    </Body>
    <Note top={820}>事先定的 8 條標準成立 2 條（第 3、8 條），都是論文自己預期 DEMIST 會輸的地方：高 SNR 輸 eLORETA、不微調時輸基線。</Note>
  </Frame>
);

// ───────────────────────── 10 下一步 ─────────────────────────

const Next: Page = () => (
  <Frame eyebrow="下一步" title="三個選項，成本由低到高">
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
  `老師，這是 DEMIST 重現目前的進度。
結論先講：程式已經跟論文對齊，但預訓練後的準度還差論文一截。差距的原因目前還分不開。`,
  `【結果】
程式：模型和 loss 直接用作者公開的程式。頭模型、基線、loss 三項不需要訓練的檢查，都對上論文的數字。
論文有 10 處沒寫明。最關鍵的是 SNR 的定義和 leadfield 的單位。
預訓練練到作者 17 % 的步數。模擬考 DLE 25 到 29 mm，論文是 8 到 10 mm。
【代表什麼】
差距有三個可能的原因：訓練量不夠、leadfield 單位不同、評估算法不同。
【不代表什麼】
現在還不能說論文的結果有問題。我們的條件跟作者不一樣。`,
  `【做法】
DEMIST 從頭皮 EEG 估皮質上 5,003 個點的電流。
輸入有四樣：EEG 窗、電極座標、leadfield、eLORETA 權重。
模型有兩條 encoder：一條讀 EEG 和電極座標，一條讀 leadfield。decoder 一次產生 150 個源點。共 15,250,200 個參數。
訓練是自監督：估出的 J 用 leadfield 投回頭皮，跟原本的 EEG 比，再加 0.1 倍的 eLORETA 罰分。
評估時才用答案：模擬資料的源點、Localize-MI 的顱內刺激點。
【代表什麼】
模型和 loss 我們直接用作者的程式，所以這兩項一定一樣。會不一樣的是資料和設定。`,
  `【做法】
程式分五段。
準備：重建頭模型和 leadfield，整理 30,000 個訓練窗，SSVEP 23,040 個、模擬 6,960 個。
預訓練：用作者的模型和 loss，在 Mac 上跑 46.6 小時、80,000 步。
考試：模擬考的答案已知；真實考用 Localize-MI，7 個病人做顱內電刺激，所以知道源在哪。
判定：看結果之前，先把論文的主張寫成 8 條標準。
診斷：找差距的原因。這段論文沒有，是我們加的。
【為什麼要自己重建】
作者沒有公開權重、leadfield 檔和訓練資料。GitHub 的 release 是空的，12 月 1 日再查一次，還是空的。
【不代表什麼】
作者的程式沒有授權檔，所以只在本機用，沒有放進我們的 repo。`,
  `【限制】
有 4 項做不到跟作者一樣。
資料：作者還用了 resting 和 epilepsy 兩組，沒有公開。作者每個 epoch 約 14.7 萬窗，我們 3 萬窗。14.7 萬是用作者的步數推的。
訓練長度：論文的圖用 467,568 步，我們 80,000 步，是 17 %。兩邊 batch 都是 16，所以用總步數比。
頭模型：作者用 FieldTrip，我們用 MNE-Python。跟 EEGLAB 附的 leadfield 比，相關中位 0.967。
leadfield 單位：作者的檔沒公開，單位不知道。
【代表什麼】
結果不好時，我們先歸到「可能訓練不足」，這是事先定好的。
【不代表什麼】
不代表這 4 項就是原因。哪一項最關鍵，要再做實驗。`,
  `【原則】
論文和作者程式不一樣時，跟程式，因為論文的數字是程式跑出來的。兩邊都不清楚時，兩種讀法都跑。
【SNR】
論文寫 SNR 的單位是 dB，但沒有公式。我們在 DEMIST 訓練之前，用不需要訓練的 MNE 和 eLORETA 試了 3 種讀法。
功率比最像論文 Fig 2B：MNE 從 87 降到 23 mm，論文約從 94 降到 22。dB 讀法也跑了，判定一樣。
【leadfield 單位】
loss 是重建誤差加 0.1 倍罰分。leadfield 單位越大，罰分就越弱。
用 SI 單位，罰分幾乎是 0；用 FieldTrip 的毫米，比我們強 53 倍。我們取中間。這是目前最大的未知數。
【基線的頭模型】
論文說所有方法拿同樣的輸入。我們用模板頭時，基線比論文差 6 到 11 mm；換成個人頭模型就接近論文。
所以論文的基線可能用了個人頭模型。我們的判定用同樣的輸入，論文的做法另外報。
【不代表什麼】
第三點只是「最像」。論文沒寫，不能確定。`,
  `【做法】
每一步用論文的一個數字檢查，通過了才往下。
【結果】
第 1 步，頭模型：相關 0.967，通過。
第 2 步，模擬加基線：MNE 從 90 降到 21 mm，eLORETA 在高 SNR 是 0，跟論文一樣，通過。
第 3 步，loss：952 筆模擬上，我們照公式算 0.3284，作者程式算 0.3291，通過。
第 4 步，短訓練：論文沒有中途的數字，只看趨勢。48.4 mm，還在降。
第 5 步，完整預訓練：論文 8 到 10 mm，我們 25 到 29 mm，沒通過。
第 6 步，真實考的基線：模板頭差 6 到 11 mm，個人頭模型接近。
第 7 步，真實考的 DEMIST：論文約 21 mm，我們 90.5 mm。
【代表什麼】
前 3 步通過，程式寫錯的機會小。問題在第 5 步。
【不代表什麼】
第 2 步的 SNR 讀法是用這一步選的，所以不算獨立證據。
第 5 步沒過，第 7 步的差距就分不出原因。`,
  `【做法】
每 5 個 epoch 存一次檔，每個存檔跑一次模擬考的子集，952 筆。
【結果】
DLE 從 48.4 降到 25.6 mm，還在降，但越來越慢。最後 24,000 步只少 1.9 mm。
論文的 8 到 10 mm 在 467,568 步，在圖右邊很遠的地方。
同時，雜訊大時地圖變散：SD 從 44 變 59 mm，AUC 從 0.96 變 0.90。
【代表什麼】
只看這條曲線，訓練不夠說得通。
【不代表什麼】
不能用這條曲線推 467,568 步的結果。leadfield 單位也可能是原因。`,
  `【已驗證】
模型和 loss 跟作者程式一致：952 筆模擬上，loss 0.3284 對 0.3291。
頭模型跟 EEGLAB 附的 leadfield 相關中位 0.967。
模擬考的 MNE、eLORETA 曲線跟論文 Fig 2B 一致。
預訓練 80,000 步，是作者的 17 %；模擬考 25 到 29 mm，還在降。
【尚未釐清】
差距的原因：訓練量、leadfield 單位、評估算法，三者還分不開。
真實考 90.5 mm：第 5 步沒過，所以不能單獨歸因。
少了兩組訓練資料，影響多大還不知道。
4090 的訓練時間是估計，還沒實測。
【8 條標準】
事先定的 8 條成立 2 條，第 3 和第 8 條。這兩條是論文自己說 DEMIST 會輸的地方：高 SNR 輸 eLORETA、不微調時輸基線。`,
  `【三個選項】
第一，寫信問作者三件事：leadfield 單位、Localize-MI 一個 session 怎麼算分、能不能給訓練好的權重。成本最低。有權重的話，直接用我們的評估程式測，就能把訓練和評估分開。
第二，等步數的小實驗：罰分加強 53 倍，其他不變，練 9,375 步，跟同步數的存檔比，那時是 48.4 mm。Mac 約 5 小時。雜訊大時如果變好，就支持單位是關鍵。
第三，用 4090 跑完整版。batch 16 一步要約 27 GB，4090 只有 24 GB，改成 8 筆累積 2 次，數學上一樣。80,000 步估 6 到 10 小時，沒實測，程式也要改裝置設定。
【想請老師決定】
要不要先寫信給作者？GPU 時間要不要排給這個實驗？`,
];

export const meta: SlideMeta = {
  title: 'DEMIST 重現進度',
  createdAt: '2026-12-02T01:50:49.527Z',
};

export default [Cover, Summary, Demist, Flow, Gaps, Guess, Ladder, Stuck, Sure, Next] satisfies Page[];
