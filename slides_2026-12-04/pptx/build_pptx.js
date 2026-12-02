// 把 open-slide 簡報（../slides/index.tsx）做成 PowerPoint：同樣的頁、同樣的講稿（備忘稿）。
// - 數據圖：實驗分析程式直接用 matplotlib 出的 PNG（../slides/assets/fig_*.png），原樣放，不改圖。
// - 文字：標題、副標、說明框、條列、講稿都直接從 index.tsx 讀（改簡報後重跑就跟上），PowerPoint 裡都能編輯。
// - 位置：照 index.tsx 的 px 換算，1920×1080 px 畫布 = 13.333×7.5 in（1 in = 144 px，字級 1 pt = 2 px）。
//
//   PPTX_SKILL_DIR=<pptx skill 資料夾> NODE_PATH=../../../pptx/node_modules node build_pptx.js
//   → ../簡報_DEMIST重現_2026-12-04.pptx
//   精簡版：DECK=short（讀 ../short/slides/index.tsx）→ ../簡報_DEMIST重現_精簡版_2026-12-04.pptx
const fs = require('fs');
const path = require('path');
const ROOT = path.resolve(__dirname, '../../../..');
const NM = path.join(ROOT, 'reports/pptx/node_modules');
const pptxgen = require(path.join(NM, 'pptxgenjs'));
const JSZip = require(path.join(NM, 'jszip'));
const { applyTheme } = require(path.join(process.env.PPTX_SKILL_DIR, 'scripts/apply_theme.js'));

const HERE = __dirname;
const REP = path.resolve(HERE, '..');
const SHORT = process.env.DECK === 'short';
const DECK = SHORT ? path.join(REP, 'short') : REP;
const OUT = path.join(REP, SHORT ? '簡報_DEMIST重現_精簡版_2026-12-04.pptx' : '簡報_DEMIST重現_2026-12-04.pptx');
const ASSET = (name) => path.join(DECK, 'slides/assets', name + '.png');
const pngSize = (f) => { const b = fs.readFileSync(f); return [b.readUInt32BE(16), b.readUInt32BE(20)]; };   // PNG 檔頭的寬、高
const tsx = fs.readFileSync(path.join(DECK, 'slides/index.tsx'), 'utf8');
const DECK_TITLE = tsx.match(/export const meta[\s\S]*?title: '([^']*)'/)[1];
const FOOTER = tsx.match(/<span>(DEMIST[^<]*)<\/span>/)[1];

// ───────── 從 index.tsx 讀：頁序、講稿、圖檔 import ─────────
const nb = tsx.slice(tsx.indexOf('export const notes'));
const NOTES = new Function('return ' + nb.slice(nb.indexOf('= [') + 2, nb.indexOf('\n];') + 2))();
const ORDER = tsx.slice(tsx.indexOf('export default [')).match(/\[([\s\S]*?)\]/)[1].split(',').map((s) => s.trim()).filter(Boolean);
const IMPORTS = Object.fromEntries([...tsx.matchAll(/import (\w+) from '\.\/assets\/(\w+)\.png'/g)].map((m) => [m[1], m[2]]));
const block = (name) => {
  const i = tsx.indexOf(`const ${name}: Page = () => (`);
  if (i < 0) throw new Error(`index.tsx 找不到頁面 ${name}`);
  const j = tsx.indexOf('\n);\n', i);
  return tsx.slice(i, j);
};
// 取出某個開始標籤的屬性（跳過引號和大括號裡的 >）
const openTag = (s, tag) => {
  const i = s.indexOf('<' + tag + ' ');
  if (i < 0) return null;
  let q = false, d = 0, k = i;
  for (; k < s.length; k++) {
    const ch = s[k];
    if (ch === '"' && d === 0) q = !q;
    else if (!q && ch === '{') d++;
    else if (!q && ch === '}') d--;
    else if (!q && d === 0 && ch === '>') break;
  }
  const a = s.slice(i + tag.length + 1, k);
  const attrs = {};
  for (const m of a.matchAll(/(\w+)="([^"]*)"/g)) attrs[m[1]] = m[2];
  for (const m of a.matchAll(/(\w+)=\{([^{}]*)\}/g)) attrs[m[1]] = m[2];
  return attrs;
};
// JSX 文字 → 簡單標記：<b>…</b> = **…**（深色粗體）、<b style={{ color: C.subj }}> = [[…]]（橘色粗體）、<br /> = 換行
const jsxText = (s) => s
  .replace(/<br\s*\/>/g, '\u0000')
  .replace(/<b style=\{\{ color: C\.subj \}\}>([\s\S]*?)<\/b>/g, '[[$1]]')
  .replace(/<b[^>]*>([\s\S]*?)<\/b>/g, '**$1**')
  .replace(/<[^>]+>/g, '')
  .replace(/\s*\n\s*/g, ' ')
  .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&')
  .trim()
  .replace(/\s*\u0000\s*/g, '\n');

// ───────── 主題 ─────────
const THEME = {
  name: 'DEMIST Repro',
  headFontFace: 'Songti TC',
  bodyFontFace: 'PingFang TC',
  colors: {
    dk1: '1B2433', lt1: 'FFFFFF', dk2: '3F4856', lt2: 'F6F3EC',
    accent1: '2B6CB0',   // SCN／每 session 白化（準確率這一側）
    accent2: 'D9622B',   // 身分
    accent3: '8A8F98',   // INLP、沒成功的方法、格線
    accent4: '5B8C5A',
    accent5: 'A8431B',   // eyebrow
    accent6: '6B7280',   // 次要文字
    hlink: '2B6CB0', folHlink: '6B7280',
  },
};

const pres = new pptxgen();
pres.layout = 'LAYOUT_WIDE';   // 13.333 × 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = DECK_TITLE;
pres.author = 'EEG_Tommy_shu';
const C = pres.SchemeColor;
const S = pres.shapes;
const COL = { dark: C.text1, soft: C.text2, muted: C.accent6, task: C.accent1, subj: C.accent2, gray: C.accent3, green: C.accent4, accent: C.accent5 };

// ───────── 換算與小工具 ─────────
const P = (px) => px / 144;                 // px → in
const F = (px) => px / 2;                   // px 字級 → pt
const LSM = (css) => css / 1.2;             // CSS line-height → PowerPoint 行距倍數（單行距約 1.2 倍字高）
const L = P(120), W = P(1680);
const isWide = (ch) => /[\u2000-\uFFFF]/.test(ch);
// 字寬（em）：中英交界多算一點（PowerPoint／LibreOffice 都會在中英之間自動加空隙）
const em = (s) => {
  const cs = [...s];
  const base = cs.reduce((a, ch) => a + (isWide(ch) ? 1 : ch === ' ' ? 0.3 : 0.58), 0);
  const seams = cs.slice(1).filter((ch, i) => /\w/.test(ch) !== /\w/.test(cs[i]) && (isWide(ch) || isWide(cs[i]))).length;
  return base + 0.25 * seams;
};
const plain = (s) => s.replace(/\*\*|\[\[|\]\]/g, '');
const nLines = (s, fpx, wpx) => plain(s).split('\n').reduce((a, seg) => a + Math.max(1, Math.ceil((em(seg) * fpx) / wpx)), 0);
const md = (s, o = {}) => {
  const out = [];
  const lines = s.split('\n');
  lines.forEach((line, li) => {
    const parts = line.split(/(\*\*[^*]+\*\*|\[\[[^\]]+\]\])/).filter(Boolean);
    parts.forEach((p, pi) => {
      let opt = { ...o }, t = p;
      if (p.startsWith('**')) { t = p.slice(2, -2); opt = { ...opt, bold: true, color: COL.dark }; }
      else if (p.startsWith('[[')) { t = p.slice(2, -2); opt = { ...opt, bold: true, color: COL.subj }; }
      if (pi === parts.length - 1 && li < lines.length - 1) opt.breakLine = true;
      out.push({ text: t, options: opt });
    });
  });
  return out;
};
const T = (sl, text, o) => sl.addText(typeof text === 'string' ? md(text) : text, { isTextBox: true, margin: 0, valign: 'top', color: COL.dark, fontSize: 13, ...o });
// 標題＋說明放在同一個文字框：標題換行時說明自然往下推，不會疊在一起。paras = [{ text, fpx, lh, bold, color, font, before }]
const paraH = (paras, wpx) => paras.reduce((a, p) => a + (p.before || 0) + nLines(p.text, p.fpx, wpx) * p.fpx * (p.lh || 1.3), 0);
const flow = (sl, xpx, ypx, wpx, paras, o = {}) => {
  const runs = [];
  paras.forEach((p, pi) => {
    const rs = md(p.text, { fontSize: F(p.fpx), color: p.color || COL.soft, bold: !!p.bold, lineSpacingMultiple: LSM(p.lh || 1.3), ...(p.font ? { fontFace: p.font } : {}) });
    rs[0].options.paraSpaceBefore = pi ? F(p.before || 0) : 0;
    if (pi < paras.length - 1) rs[rs.length - 1].options.breakLine = true;
    runs.push(...rs);
  });
  sl.addText(runs, { isTextBox: true, margin: 0, valign: 'top', x: P(xpx), y: P(ypx), w: P(wpx), h: P(o.hpx || paraH(paras, wpx)), objectName: o.name });
  return paraH(paras, wpx);
};
const rule = (sl, x, y, w, name) => sl.addShape(S.LINE, { x, y, w, h: 0, line: { color: COL.gray, width: 0.75, transparency: 45 }, objectName: name });
const panel = (sl, x, y, w, h, name, o = {}) => sl.addShape(S.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: P(10), fill: { color: C.background2 }, line: { color: COL.gray, width: 0.75, transparency: 45 }, objectName: name, ...o });
const colorOf = (expr) => COL[(expr || '').replace('C.', '')] || COL.dark;

// ───────── 版面（layouts）─────────
const footer = () => [
  { line: { x: L, y: P(1000), w: W, h: 0, line: { color: COL.gray, width: 0.75, transparency: 45 } } },
  { text: { text: FOOTER, options: { x: L, y: P(1014), w: 8, h: P(30), fontSize: F(22), color: COL.muted, margin: 0 } } },
];
const slideNum = () => ({ x: L + W - 1.2, y: P(1014), w: 1.2, h: P(30), fontSize: F(22), color: COL.muted, align: 'right', margin: 0 });
const head = (withSub) => [
  { rect: { x: L, y: P(85), w: P(36), h: P(3), fill: { color: COL.accent }, line: { type: 'none' } } },
  { placeholder: { options: { name: 'eyebrow', type: 'body', x: L + P(52), y: P(70), w: W - P(52), h: P(30), fontSize: F(22), bold: true, color: COL.accent, charSpacing: 2, margin: 0, valign: 'top', align: 'left' }, text: '' } },
  { placeholder: { options: { name: 'title', type: 'title', x: L, y: P(108), w: W, h: P(72), fontSize: F(54), bold: true, color: COL.dark, margin: 0, valign: 'top', align: 'left' }, text: '' } },
  ...(withSub ? [{ placeholder: { options: { name: 'sub', type: 'body', x: L, y: P(184), w: W, h: P(40), fontSize: F(26), color: COL.muted, margin: 0, valign: 'top', align: 'left' }, text: '' } }] : []),
];
pres.defineSlideMaster({ title: 'COVER', background: { color: C.background1 }, objects: [] });
pres.defineSlideMaster({ title: 'SECTION', background: { color: C.background1 }, objects: footer(), slideNumber: slideNum() });
pres.defineSlideMaster({ title: 'CONTENT', background: { color: C.background1 }, objects: [...head(false), ...footer()], slideNumber: slideNum() });
pres.defineSlideMaster({ title: 'CONTENT_SUB', background: { color: C.background1 }, objects: [...head(true), ...footer()], slideNumber: slideNum() });

// 章節：index.tsx 有「// pptx-sections: 頁名=章節 …」就用它
const secLine = tsx.match(/\/\/ pptx-sections: (.*)/);
const SECTIONS = secLine ? Object.fromEntries(secLine[1].trim().split(/\s+/).map((kv) => kv.split('=')))
  : { Cover: '開場', Flow: '程式', Criteria: '判定', Guess1: '論文沒寫清楚的地方', Ladder: '驗證與下一步' };
let section = null, slideNo = 0;
const newSlide = (name, master) => {
  if (SECTIONS[name] && SECTIONS[name] !== section) { section = SECTIONS[name]; pres.addSection({ title: section }); }
  const sl = pres.addSlide({ masterName: master, sectionTitle: section });
  if (NOTES[slideNo]) sl.addNotes(NOTES[slideNo]);
  slideNo += 1;
  return sl;
};

// ───────── 元件（對應 index.tsx 裡同名的 React 元件）─────────
const fig = (sl, ref, w, top, left = 120, alt = '') => {
  const name = IMPORTS[ref];
  const [pw, ph] = pngSize(ASSET(name));
  sl.addImage({ path: ASSET(name), x: P(left), y: P(top), w: P(w), h: P((w * ph) / pw), objectName: name, altText: `數據圖 ${name}（實驗分析程式用 matplotlib 出的圖）${alt ? '：' + alt : ''}` });
};
const note = (sl, text, top, fpx = 22) => T(sl, text, { x: L, y: P(top), w: W, h: P(nLines(text, fpx, 1680) * fpx * 1.5), fontSize: F(fpx), color: COL.muted, lineSpacingMultiple: LSM(1.5) });
const callout = (sl, x, y, w, color, h1, body) => {
  const h = flow(sl, x + 25, y, w - 25, [{ text: h1, fpx: 32, lh: 1.25, bold: true, color }, { text: body, fpx: 24, lh: 1.45, before: 6 }], { name: '說明 ' + plain(h1).slice(0, 12) });
  sl.addShape(S.RECTANGLE, { x: P(x), y: P(y), w: P(5), h: P(h), fill: { color }, line: { type: 'none' }, objectName: '標示線 ' + plain(h1).slice(0, 12) });
};
const box = (sl, top, text, fpx, lh, name) => {
  const h = nLines(text, fpx, 1680 - 56) * fpx * lh + 36;
  panel(sl, L, P(top), W, P(h), name);
  T(sl, text, { x: L + P(28), y: P(top + 18), w: W - P(56), h: P(h - 36), fontSize: F(fpx), color: COL.soft, lineSpacingMultiple: LSM(lh) });
};
// 一列「標籤｜說明」，底下一條線；回傳下一列的 y（px）
const rowKV = (sl, x, w, y, kw, gap, pad, k, kpx, kcolor, v, vpx, vlh, kFont) => {
  const vl = nLines(v, vpx, w - kw - gap), kl = nLines(k, kpx, kw);
  const h = pad + Math.max(kl * kpx * 1.3, vl * vpx * vlh) + pad;
  T(sl, k, { x: P(x), y: P(y + pad), w: P(kw), h: P(kl * kpx * 1.3), lineSpacingMultiple: LSM(1.3), fontSize: F(kpx), bold: true, color: kcolor, ...(kFont ? { fontFace: kFont } : {}) });
  T(sl, v, { x: P(x + kw + gap), y: P(y + pad), w: P(w - kw - gap), h: P(vl * vpx * vlh), fontSize: F(vpx), color: COL.soft, lineSpacingMultiple: LSM(vlh) });
  rule(sl, P(x), P(y + h), P(w), '分隔線');
  return y + h;
};
const spec = (sl, y, k, v) => rowKV(sl, 120, 1680, y, 170, 24, 18, k, 26, COL.accent, v, 27, 1.45);
const attacker = (sl, x, w, y, name, what, color) => rowKV(sl, x, w, y, 200, 22, 14, name, 27, color, what, 24, 1.45);
// 編號＋標題＋說明（Retract／DQ／Concl 共用）
const numbered = (sl, y, o) => {
  const tw = 1680 - o.nw - o.gap;
  const top = y + o.pad;
  T(sl, o.n, { x: L, y: P(top), w: P(o.nw), h: P(o.npx * 1.1), fontSize: F(o.npx), bold: true, color: o.color, fontFace: THEME.headFontFace });
  const h = flow(sl, 120 + o.nw + o.gap, top, tw, [{ text: o.head, fpx: o.hpx, lh: 1.3, bold: true, color: COL.dark }, { text: o.body, fpx: o.bpx, lh: o.blh, before: o.mt }], { name: '條目 ' + o.n });
  const end = top + h + o.pad;
  if (o.line) rule(sl, L, P(end), W, '分隔線 ' + o.n);
  return end + (o.mb || 0);
};
// 有上色條的卡片（QCard／Pipe）
const topCard = (sl, x, y, w, h, color, name) => {
  panel(sl, P(x), P(y), P(w), P(h), name);
  sl.addShape(S.RECTANGLE, { x: P(x), y: P(y), w: P(w), h: P(6), fill: { color }, line: { type: 'none' }, objectName: name + ' 色條' });
};

// 架構比較的一列（ArchRow）：名稱｜3 個步驟方塊｜維數｜特點；回傳下一列的 y（px）
const archRow = (sl, y, [name, a, b, c, dim, nt, hi]) => {
  const H = 104, SW = 250, AW = 44;
  T(sl, name, { x: L, y: P(y), w: P(190), h: P(H), fontSize: F(28), bold: true, valign: 'middle', objectName: '架構 ' + name });
  let x = 310;
  [[a, 'a'], [b, 'b'], [c, 'c']].forEach(([text, k]) => {
    const on = hi.includes(k);
    panel(sl, P(x), P(y), P(SW), P(H), `方塊 ${name} ${text}`, on ? { fill: { color: COL.accent, transparency: 90 }, line: { color: COL.accent, width: 1.5 } } : {});
    T(sl, text, { x: P(x), y: P(y), w: P(SW), h: P(H), fontSize: F(26), bold: on, color: on ? COL.accent : COL.soft, align: 'center', valign: 'middle', objectName: `方塊文字 ${name} ${text}` });
    T(sl, '→', { x: P(x + SW), y: P(y), w: P(AW), h: P(H), fontSize: F(30), color: COL.gray, align: 'center', valign: 'middle', objectName: `箭頭 ${name} ${k}` });
    x += SW + AW;
  });
  T(sl, dim, { x: P(x), y: P(y), w: P(130), h: P(H), fontSize: F(26), align: 'center', valign: 'middle', objectName: `維數 ${name}` });
  x += 130 + 28;
  T(sl, nt, { x: P(x), y: P(y), w: P(1800 - x), h: P(H), fontSize: F(24), color: COL.soft, lineSpacingMultiple: LSM(1.4), valign: 'middle', objectName: `特點 ${name}` });
  return y + H + 16;
};

// ───────── 解析一個 <Body> 區塊 ─────────
const bodies = (b) => [...b.matchAll(/<Body top=\{(\d+)\}(?: style=\{\{([^}]*)\}\})?>([\s\S]*?)<\/Body>/g)].map((m) => ({ top: +m[1], style: m[2] || '', inner: m[3] }));
const styleNum = (style, k) => { const m = style.match(new RegExp(k + ':\\s*(\\d+)')); return m ? +m[1] : null; };

const renderBody = (sl, bd, pageName) => {
  const { top, style, inner } = bd;
  // Callout 一排
  const calls = [...inner.matchAll(/<Callout color=\{(C\.\w+)\} head="([^"]*)">([\s\S]*?)<\/Callout>/g)];
  if (calls.length) {
    const gap = styleNum(style, 'gap') || 0, w = (1680 - gap * (calls.length - 1)) / calls.length;
    calls.forEach((m, i) => callout(sl, 120 + i * (w + gap), top, w, colorOf(m[1]), m[2], jsxText(m[3])));
    return;
  }
  const archs = [...inner.matchAll(/<ArchRow name="([^"]*)" a="([^"]*)" b="([^"]*)" c="([^"]*)" dim="([^"]*)" note="([^"]*)" hi="([^"]*)" \/>/g)];
  if (archs.length) { let y = top; for (const m of archs) y = archRow(sl, y, m.slice(1)); return; }
  const specs = [...inner.matchAll(/<Spec k="([^"]*)" v="([^"]*)" \/>/g)];
  if (specs.length) { let y = top; for (const m of specs) y = spec(sl, y, m[1], m[2]); return; }
  const qcards = [...inner.matchAll(/<QCard letter="(\w)" color=\{(C\.\w+)\} title="([^"]*)" q="([^"]*)" \/>/g)];
  if (qcards.length) {
    const gap = 26, w = (1680 - gap * (qcards.length - 1)) / qcards.length, h = 400;
    qcards.forEach((m, i) => {
      const x = 120 + i * (w + gap), c = colorOf(m[2]);
      topCard(sl, x, top, w, h, c, '卡片 ' + m[1]);
      T(sl, m[1], { x: P(x + 30), y: P(top + 36), w: P(w - 60), h: P(72), fontSize: F(68), bold: true, color: c, fontFace: THEME.headFontFace });
      flow(sl, x + 30, top + 36 + 68 + 22, w - 60, [{ text: m[3], fpx: 33, lh: 1.3, bold: true, color: COL.dark }, { text: m[4], fpx: 26, lh: 1.55, before: 16 }], { name: '卡片文字 ' + m[1] });
    });
    return;
  }
  // 流程方塊＋箭頭（Pipe：上色條卡片；Blk：瓶頸那兩格反白）
  const items = [...inner.matchAll(/<(Pipe|Blk) w=\{(\d+)\} color=\{(C\.\w+)\} title="([^"]*)" sub="([^"]*)"( hi)? \/>|<Arr \/>/g)];
  if (items.length) {
    const gap = styleNum(style, 'gap') || 12, aw = 40;
    const boxes = items.filter((m) => m[1]);
    const isPipe = boxes[0][1] === 'Pipe';
    const tpx = isPipe ? 27 : 25, spx = isPipe ? 22 : 20, slh = isPipe ? 1.45 : 1.4, padX = isPipe ? 22 : 18, padY = isPipe ? 20 : 18;
    const total = boxes.reduce((a, m) => a + +m[2], 0) + (items.length - boxes.length) * aw + gap * (items.length - 1);
    const k = Math.min(1, 1680 / total);       // 放不下就等比例縮（index.tsx 的 SCN 架構略超過 1680 px）
    const paras = (m) => [{ text: m[4], fpx: tpx, lh: 1.25, bold: true, color: colorOf(m[3]) }, { text: m[5], fpx: spx, lh: slh, before: 8 }];
    const hOf = (m) => padY + (isPipe ? 6 : 0) + paraH(paras(m), +m[2] * k - 2 * padX) + padY;
    const h = Math.max(...boxes.map(hOf)) + 24;   // 留一點餘裕：字寬只是估計
    let x = 120;
    for (const m of items) {
      if (!m[1]) { T(sl, '→', { x: P(x), y: P(top + h / 2 - 30), w: P(aw * k), h: P(60), fontSize: F(44), color: COL.gray, align: 'center' }); x += aw * k + gap * k; continue; }
      const w = +m[2] * k, c = colorOf(m[3]), name = '方塊 ' + m[4];
      if (isPipe) topCard(sl, x, top, w, h, c, name);
      else if (m[6]) panel(sl, P(x), P(top), P(w), P(h), name, { fill: { color: COL.task, transparency: 90 }, line: { color: COL.task, width: 1.5 } });
      else panel(sl, P(x), P(top), P(w), P(h), name);
      const ty = top + padY + (isPipe ? 6 : 0);
      flow(sl, x + padX, ty, w - 2 * padX, paras(m), { name: '方塊文字 ' + m[4], hpx: h - (ty - top) - padY });
      x += w + gap * k;
    }
    return;
  }
  // 兩欄 Attacker（新穎性那頁）或一欄
  const atts = [...inner.matchAll(/<Attacker color=\{(C\.\w+)\} name="([^"]*)" what="([^"]*)" \/>/g)];
  if (atts.length) {
    const heads = [...inner.matchAll(/<div style=\{\{ fontSize: 30, fontWeight: 700, color: (C\.\w+), marginBottom: 14 \}\}>([^<]*)<\/div>/g)];
    if (heads.length) {
      const gap = styleNum(style, 'gap') || 50, w = (1680 - gap) / 2;
      heads.forEach((hm, ci) => {
        const x = 120 + ci * (w + gap);
        T(sl, hm[2], { x: P(x), y: P(top), w: P(w), h: P(40), fontSize: F(30), bold: true, color: colorOf(hm[1]) });
        let y = top + 39 + 14;
        const end = ci + 1 < heads.length ? heads[ci + 1].index : inner.length;
        for (const m of atts.filter((a) => a.index > hm.index && a.index < end)) y = attacker(sl, x, w, y, m[2], m[3], colorOf(m[1]));
      });
    } else {
      const w = styleNum(style, 'width') || 1680;
      let y = top;
      for (const m of atts) y = attacker(sl, 120, w, y, m[2], m[3], colorOf(m[1]));
    }
    return;
  }
  const retr = [...inner.matchAll(/<Retract n="(\d+)" color=\{(C\.\w+)\} head="([^"]*)">([\s\S]*?)<\/Retract>/g)];
  if (retr.length) { let y = top; for (const m of retr) y = numbered(sl, y, { n: m[1], color: colorOf(m[2]), head: m[3], body: jsxText(m[4]), nw: 60, gap: 28, npx: 42, hpx: 30, bpx: 24, blh: 1.5, mt: 6, pad: 15, line: true }); return; }
  const concl = [...inner.matchAll(/<Concl n="(\d+)" color=\{(C\.\w+)\} head="([^"]*)">([\s\S]*?)<\/Concl>/g)];
  if (concl.length) { let y = top; for (const m of concl) y = numbered(sl, y, { n: m[1], color: colorOf(m[2]), head: m[3], body: jsxText(m[4]), nw: 56, gap: 28, npx: 56, hpx: 34, bpx: 25, blh: 1.5, mt: 8, pad: 0, mb: 44 }); return; }
  const dq = [...inner.matchAll(/<DQ n="(\w+)" color=\{(C\.\w+)\} head="([^"]*)">([\s\S]*?)<\/DQ>/g)];
  if (dq.length) { let y = top; for (const m of dq) y = numbered(sl, y, { n: m[1], color: colorOf(m[2]), head: m[3], body: jsxText(m[4]), nw: 70, gap: 30, npx: 44, hpx: 31, bpx: 24, blh: 1.5, mt: 8, pad: 20, line: true }); return; }
  // 驗證梯子（RungHead＋Rung）：步｜做什麼｜論文的考題｜過了沒｜我們
  const rungs = [...inner.matchAll(/<Rung n="(\d+)" color=\{(C\.\w+)\} what="([^"]*)" target="([^"]*)" mark="([^"]*)" ours="([^"]*)" \/>/g)];
  if (rungs.length) {
    const X0 = [0, 80, 540, 1000, 1070], WD = [80, 460, 460, 70, 610];
    let y = top;
    if (inner.includes('<RungHead />')) {
      ['步', '做什麼（程式）', '論文的考題', '', '我們'].forEach((t, i) => {
        if (t) T(sl, t, { x: P(120 + X0[i]), y: P(top), w: P(WD[i]), h: P(30), fontSize: F(22), bold: true, color: COL.muted, objectName: '表頭 ' + t });
      });
      sl.addShape(S.LINE, { x: L, y: P(top + 41), w: W, h: 0, line: { color: COL.dark, width: 1.5 }, objectName: '表頭線' });
      y = top + 42;
    }
    for (const m of rungs) {
      const c = colorOf(m[2]), H = 64;
      T(sl, m[1], { x: P(120 + X0[0]), y: P(y + 12), w: P(WD[0]), h: P(42), fontSize: F(34), bold: true, color: c, fontFace: THEME.headFontFace, objectName: '步 ' + m[1] });
      T(sl, m[3], { x: P(120 + X0[1]), y: P(y + 14), w: P(WD[1]), h: P(36), fontSize: F(26), bold: true, color: COL.dark, objectName: '做什麼 ' + m[1] });
      T(sl, m[4], { x: P(120 + X0[2]), y: P(y + 14), w: P(WD[2]), h: P(36), fontSize: F(26), color: COL.soft, objectName: '考題 ' + m[1] });
      T(sl, m[5], { x: P(120 + X0[3]), y: P(y + 12), w: P(WD[3]), h: P(40), fontSize: F(30), bold: true, color: c, objectName: '過了沒 ' + m[1] });
      T(sl, m[6], { x: P(120 + X0[4]), y: P(y + 14), w: P(WD[4]), h: P(36), fontSize: F(26), color: COL.soft, objectName: '我們 ' + m[1] });
      rule(sl, L, P(y + H), W, '分隔線 ' + m[1]);
      y += H + 1;
    }
    return;
  }
  const bx = inner.match(/<Box style=\{\{ fontSize: (\d+), lineHeight: ([\d.]+)[^}]*\}\}>([\s\S]*?)<\/Box>/);
  if (bx) { box(sl, top, jsxText(bx[3]), +bx[1], +bx[2], '說明框'); return; }
  const dv = inner.match(/^\s*<div style=\{\{ fontSize: (\d+), color: C\.muted \}\}>([\s\S]*?)<\/div>\s*$/);
  if (dv) { note(sl, jsxText(dv[2]), top, +dv[1]); return; }
  throw new Error(`${pageName}：看不懂這個 <Body top={${top}}>`);
};

// ───────── 各頁 ─────────
const build = (name) => {
  const b = block(name);
  if (name === 'Cover') {
    const sl = newSlide(name, 'COVER');
    const ps = [...b.matchAll(/<p style=\{\{ fontSize: (\d+)[^}]*\}\}>([\s\S]*?)<\/p>/g)].map((m) => [+m[1], jsxText(m[2])]);
    const ey = jsxText(b.match(/letterSpacing[^>]*>([\s\S]*?)<\/div>/)[1]);
    const h1 = jsxText(b.match(/<h1[^>]*>([\s\S]*?)<\/h1>/)[1]);
    T(sl, ey, { x: P(140), y: P(240), w: P(1640), h: P(36), fontSize: F(26), bold: true, color: COL.accent, charSpacing: 3 });
    flow(sl, 140, 304, 1640, [
      { text: h1, fpx: 124, lh: 1.12, bold: true, color: COL.dark, font: THEME.headFontFace },
      { text: ps[0][1], fpx: ps[0][0], lh: 1.5, before: 44, color: COL.soft },
      { text: ps[1][1], fpx: ps[1][0], lh: 1.5, before: 28, color: COL.muted },
    ], { name: '封面標題與說明' });
    return;
  }
  const sec = openTag(b, 'Section');
  if (sec) {
    const sl = newSlide(name, 'SECTION');
    T(sl, sec.letter, { x: P(160), y: P(318), w: P(400), h: P(170), fontSize: F(150), bold: true, color: colorOf(sec.color), fontFace: THEME.headFontFace });
    const tl = nLines(sec.title, 84, 1600);
    T(sl, sec.title, { x: P(160), y: P(510), w: P(1600), h: P(tl * 84 * 1.2), fontSize: F(84), bold: true, fontFace: THEME.headFontFace, lineSpacingMultiple: LSM(1.2) });
    T(sl, sec.sub, { x: P(160), y: P(510 + tl * 101 + 28), w: P(1500), h: P(nLines(sec.sub, 34, 1500) * 34 * 1.5), fontSize: F(34), color: COL.soft, lineSpacingMultiple: LSM(1.5) });
    return;
  }
  const fr = openTag(b, 'Frame');
  if (!fr) throw new Error(`${name}：不是 Frame／Section／Cover`);
  const sl = newSlide(name, fr.sub ? 'CONTENT_SUB' : 'CONTENT');
  sl.addText(fr.eyebrow, { placeholder: 'eyebrow' });
  sl.addText(fr.title, { placeholder: 'title' });
  if (fr.sub) sl.addText(fr.sub, { placeholder: 'sub' });
  for (const m of b.matchAll(/<Fig src=\{(\w+)\} w=\{(\d+)\} top=\{(\d+)\}(?: left=\{(\d+)\})? \/>/g)) fig(sl, m[1], +m[2], +m[3], m[4] ? +m[4] : 120, fr.title);
  for (const m of b.matchAll(/<Note top=\{(\d+)\}>([\s\S]*?)<\/Note>/g)) note(sl, jsxText(m[2]), +m[1]);
  for (const bd of bodies(b)) renderBody(sl, bd, name);
};

ORDER.forEach(build);
if (slideNo !== NOTES.length) throw new Error(`頁數 ${slideNo} 跟講稿 ${NOTES.length} 對不上`);

// ───────── 寫檔 → 套主題 → 東亞字型 ─────────
(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  const zip = await JSZip.loadAsync(fs.readFileSync(OUT));
  // 主題的東亞字型：標題宋體、內文蘋方（pptxgenjs 只寫 latin）
  for (const f of Object.keys(zip.files).filter((f) => /^ppt\/theme\/theme\d+\.xml$/.test(f))) {
    let x = await zip.file(f).async('string');
    x = x.replace(/(<a:majorFont>[\s\S]*?)<a:ea typeface="[^"]*"\/>/, `$1<a:ea typeface="${THEME.headFontFace}"/>`)
         .replace(/(<a:minorFont>[\s\S]*?)<a:ea typeface="[^"]*"\/>/, `$1<a:ea typeface="${THEME.bodyFontFace}"/>`);
    zip.file(f, x);
  }
  for (const f of Object.keys(zip.files)) if (zip.files[f].dir) delete zip.files[f];   // 資料夾項目：雲端服務會開不了，只留檔案
  fs.writeFileSync(OUT, await zip.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' }));
  console.log('wrote', OUT, `(${slideNo} 頁)`);
})();
