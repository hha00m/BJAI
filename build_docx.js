// Build the Computers & Education manuscript (.docx) from build/manuscript.json.
const fs = require('fs');
const path = require('path');
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, AlignmentType,
  BorderStyle, HeadingLevel, PageNumber, Footer, LineNumberRestartFormat, LevelFormat, PageBreak,
  VerticalAlign, ShadingType,
} = require('docx');

const M = JSON.parse(fs.readFileSync('build/manuscript.json', 'utf8'));
const FONT = 'Times New Roman';
const BODY = 24;          // 12 pt
const SMALL = 18;         // 9 pt
const LINE = 360;         // 1.5 spacing
const TEXTW = 9360;       // 6.5 in

function pngSize(p) {
  const b = fs.readFileSync(p);
  return [b.readUInt32BE(16), b.readUInt32BE(20)];
}
function tr(r, size = BODY, extra = {}) {
  return new TextRun({
    text: r.t, bold: r.b || extra.bold, italics: r.i || extra.italics, font: FONT, size,
    subScript: r.sub, superScript: r.sup,
  });
}
function para(runs, opts = {}) {
  return new Paragraph({
    children: runs.map(r => tr(r, opts.size || BODY, opts.run || {})),
    alignment: opts.align || AlignmentType.JUSTIFIED,
    spacing: { line: opts.line || LINE, after: opts.after ?? 120, before: opts.before || 0 },
    indent: opts.indent ? { firstLine: 360 } : undefined,
    keepNext: opts.keepNext,
  });
}
function plain(t, opts = {}) { return para([{ t }], opts); }

const children = [];
// ---------------------------------------------------------------- title page
children.push(new Paragraph({ children: [new TextRun({ text: M.title, bold: true, font: FONT, size: 32 })],
  alignment: AlignmentType.CENTER, spacing: { after: 240, line: 360 } }));
children.push(new Paragraph({ children: [new TextRun({ text: M.author.name, font: FONT, size: BODY, bold: true })],
  alignment: AlignmentType.CENTER, spacing: { after: 60 } }));
children.push(new Paragraph({ children: [new TextRun({ text: M.author.affil, font: FONT, size: 22, italics: true })],
  alignment: AlignmentType.CENTER, spacing: { after: 60 } }));
children.push(new Paragraph({ children: [new TextRun({ text: `Corresponding author. E-mail: ${M.author.email}. ORCID: ${M.author.orcid}`, font: FONT, size: 20 })],
  alignment: AlignmentType.CENTER, spacing: { after: 360 } }));

function heading(t, level) {
  return new Paragraph({
    children: [new TextRun({ text: t, bold: true, italics: level === 2, font: FONT, size: level === 0 ? 26 : BODY })],
    heading: level === 0 ? HeadingLevel.HEADING_1 : (level === 1 ? HeadingLevel.HEADING_1 : HeadingLevel.HEADING_2),
    spacing: { before: level === 2 ? 200 : 300, after: 120, line: 300 }, keepNext: true,
  });
}
children.push(heading('Highlights', 0));
M.highlights.forEach(h => children.push(new Paragraph({ children: [new TextRun({ text: h, font: FONT, size: BODY })],
  numbering: { reference: 'bul', level: 0 }, spacing: { line: LINE, after: 60 } })));
children.push(heading('Abstract', 0));
children.push(para(M.abstract));
children.push(para([{ t: 'Keywords: ', b: true }, { t: M.keywords.join('; ') }], { align: AlignmentType.LEFT }));
children.push(new Paragraph({ children: [new PageBreak()] }));

// ---------------------------------------------------------------- body
const BLACK = { style: BorderStyle.SINGLE, color: '000000' };
const NONE = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
function cell(text, w, { bold = false, top = NONE, bottom = NONE, align = AlignmentType.LEFT } = {}) {
  return new TableCell({
    width: { size: w, type: WidthType.DXA },
    borders: { top, bottom, left: NONE, right: NONE },
    margins: { top: 40, bottom: 40, left: 60, right: 60 },
    verticalAlign: VerticalAlign.CENTER,
    children: [new Paragraph({ children: [new TextRun({ text, bold, font: FONT, size: SMALL })], alignment: align,
      spacing: { line: 240, after: 0 } })],
  });
}
function table(b) {
  const total = b.widths.reduce((a, c) => a + c, 0);
  const scale = Math.min(1, TEXTW / total);
  const w = b.widths.map(x => Math.floor(x * scale));
  const tw = w.reduce((a, c) => a + c, 0);
  const al = (b.align || 'l'.repeat(w.length)).split('').map(c => c === 'r' ? AlignmentType.RIGHT : AlignmentType.LEFT);
  const rows = [];
  rows.push(new TableRow({ tableHeader: true, children: b.header.map((h, j) => cell(h, w[j], {
    bold: true, top: { ...BLACK, size: 12 }, bottom: { ...BLACK, size: 6 }, align: al[j] })) }));
  b.rows.forEach((r, i) => rows.push(new TableRow({ cantSplit: true, children: r.map((c, j) => cell(c, w[j], {
    bottom: i === b.rows.length - 1 ? { ...BLACK, size: 12 } : NONE, align: al[j] })) })));
  children.push(new Paragraph({ children: [new TextRun({ text: b.caption, font: FONT, size: 20 })],
    spacing: { before: 200, after: 80, line: 260 }, keepNext: true, alignment: AlignmentType.LEFT }));
  children.push(new Table({ width: { size: tw, type: WidthType.DXA }, columnWidths: w, rows,
    alignment: AlignmentType.CENTER }));
  if (b.note) children.push(plain(b.note, { size: 18, line: 240 }));
  children.push(new Paragraph({ children: [], spacing: { after: 120 } }));
}
function figure(b) {
  const [pw, ph] = pngSize(b.path);
  const wpx = Math.round(b.width * 96);
  const hpx = Math.round(wpx * ph / pw);
  children.push(new Paragraph({ children: [new ImageRun({ type: 'png', data: fs.readFileSync(b.path),
    transformation: { width: wpx, height: hpx } })], alignment: AlignmentType.CENTER, keepNext: true,
    spacing: { before: 200, after: 60 } }));
  const n = ++figN;
  children.push(para([{ t: `Fig. ${n}. `, b: true }, ...b.caption], { size: 20, line: 260, align: AlignmentType.LEFT, after: 240 }));
}
function equation(b) {
  const [pw, ph] = pngSize(b.png);
  const scale = 0.16;           // 600-dpi render: 1 px -> 0.16 screen px  (=> ~ 12 pt math)
  const wpx = Math.round(pw * scale), hpx = Math.round(ph * scale);
  const row = new TableRow({ children: [
    new TableCell({ width: { size: 8360, type: WidthType.DXA }, borders: { top: NONE, bottom: NONE, left: NONE, right: NONE },
      verticalAlign: VerticalAlign.CENTER,
      children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new ImageRun({ type: 'png',
        data: fs.readFileSync(b.png), transformation: { width: wpx, height: hpx } })] })] }),
    new TableCell({ width: { size: 1000, type: WidthType.DXA }, borders: { top: NONE, bottom: NONE, left: NONE, right: NONE },
      verticalAlign: VerticalAlign.CENTER,
      children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [new TextRun({ text: `(${b.num})`, font: FONT, size: BODY })] })] }),
  ] });
  children.push(new Table({ width: { size: TEXTW, type: WidthType.DXA }, columnWidths: [8360, 1000], rows: [row] }));
}
function algorithm(b) {
  const lines = [];
  lines.push(new Paragraph({ children: [new TextRun({ text: b.caption, bold: true, font: FONT, size: 20 })],
    spacing: { after: 80 }, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: '000000', space: 2 } } }));
  b.lines.forEach(([k, v]) => {
    const isHead = k.endsWith(':') && isNaN(parseInt(k));
    lines.push(new Paragraph({ spacing: { line: 260, after: 0 }, children: [
      new TextRun({ text: (k + '    ').slice(0, Math.max(5, k.length + 1)), bold: isHead, font: 'Consolas', size: SMALL }),
      new TextRun({ text: v, font: 'Consolas', size: SMALL }),
    ] }));
  });
  const c = new TableCell({ width: { size: TEXTW, type: WidthType.DXA },
    borders: { top: { ...BLACK, size: 12 }, bottom: { ...BLACK, size: 12 }, left: NONE, right: NONE },
    margins: { top: 80, bottom: 80, left: 120, right: 120 }, children: lines });
  children.push(new Paragraph({ children: [], spacing: { after: 60 } }));
  children.push(new Table({ width: { size: TEXTW, type: WidthType.DXA }, columnWidths: [TEXTW], rows: [new TableRow({ cantSplit: true, children: [c] })] }));
  children.push(new Paragraph({ children: [], spacing: { after: 120 } }));
}

let figN = 0;
let afterHeading = true;
for (const b of M.blocks) {
  if (b.type === 'h1') { children.push(heading(b.runs.map(r => r.t).join(''), 1)); afterHeading = true; continue; }
  if (b.type === 'h2') { children.push(heading(b.runs.map(r => r.t).join(''), 2)); afterHeading = true; continue; }
  if (b.type === 'p') {
    const ind = b.indent === false ? false : !afterHeading;
    children.push(para(b.runs, { indent: ind }));
    afterHeading = false; continue;
  }
  if (b.type === 'list') {
    b.items.forEach(it => children.push(new Paragraph({ children: it.map(r => tr(r)), numbering: { reference: 'num', level: 0 },
      alignment: AlignmentType.JUSTIFIED, spacing: { line: LINE, after: 80 } })));
    afterHeading = false; continue;
  }
  if (b.type === 'fig') { figure(b); continue; }
  if (b.type === 'table') { table(b); continue; }
  if (b.type === 'eq') { equation(b); continue; }
  if (b.type === 'alg') { algorithm(b); continue; }
}
// declarations
M.decl.forEach(([h, t]) => { children.push(heading(h, 1)); children.push(plain(t)); });
children.push(heading('References', 1));
M.references.forEach(r => children.push(new Paragraph({ children: r.map(x => tr(x, 22)), alignment: AlignmentType.LEFT,
  spacing: { line: 300, after: 100 }, indent: { left: 360, hanging: 360 } })));

const doc = new Document({
  creator: M.author.name, title: M.title,
  styles: { default: { document: { run: { font: FONT, size: BODY } } },
    paragraphStyles: [
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { font: FONT, size: BODY, bold: true }, paragraph: { outlineLevel: 0 } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { font: FONT, size: BODY, bold: true, italics: true }, paragraph: { outlineLevel: 1 } }] },
  numbering: { config: [
    { reference: 'bul', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 360, hanging: 360 } } } }] },
    { reference: 'num', levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '(%1)', alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 500, hanging: 500 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1273, bottom: 1273, left: 1273, right: 1273 } },
      lineNumbers: { countBy: 1, restart: LineNumberRestartFormat.CONTINUOUS } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 20 })] })] }) },
    children,
  }],
});
Packer.toBuffer(doc).then(buf => { fs.writeFileSync(process.argv[2] || 'build/manuscript.docx', buf); console.log('written'); });
