// The whole engine: text in, findings and SQL out. No network, no page code,
// so the same file runs in the browser and in the tests.

const FAKE_EMPTY = new Set(['n/a', 'na', 'null', 'none', 'nan', '-', '--', '?', 'unknown', 'n.a.']);

/* ---------- 1. Read the CSV ---------- */

// Pick the separator that splits the first lines most often and most evenly.
export function guessSeparator(text) {
  const lines = text.split(/\r?\n/).filter(Boolean).slice(0, 10);
  let best = ',', bestScore = 0;
  for (const sep of [',', ';', '\t', '|']) {
    const counts = lines.map(l => parseCsv(l, sep)[0].length);
    const same = counts.filter(c => c === counts[0]).length / counts.length;
    const score = (counts[0] - 1) * same;
    if (score > bestScore) { best = sep; bestScore = score; }
  }
  return best;
}

// Character by character, because a quoted field may contain separators and line breaks.
export function parseCsv(text, sep) {
  const rows = [];
  let row = [], cell = '', quoted = false;
  text = text.replace(/^\uFEFF/, '');
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (quoted) {
      if (ch === '"' && text[i + 1] === '"') { cell += '"'; i++; }
      else if (ch === '"') quoted = false;
      else cell += ch;
    } else if (ch === '"' && cell === '') quoted = true;
    else if (ch === sep) { row.push(cell); cell = ''; }
    else if (ch === '\n' || ch === '\r') {
      if (ch === '\r' && text[i + 1] === '\n') i++;
      row.push(cell); rows.push(row); row = []; cell = '';
    } else cell += ch;
  }
  if (cell !== '' || row.length) { row.push(cell); rows.push(row); }
  return rows.filter(r => r.length > 1 || r[0] !== '');
}

export function readTable(text) {
  const [head = [], ...body] = parseCsv(text, guessSeparator(text));
  const seen = {};
  const columns = head.map((h, i) => {
    const name = h.trim() || `column_${i + 1}`;
    seen[name] = (seen[name] || 0) + 1;
    return seen[name] > 1 ? `${name}_${seen[name]}` : name;
  });
  const uneven = body.filter(r => r.length !== columns.length).length;
  return { columns, rows: body.map(r => columns.map((_, i) => r[i] ?? '')), uneven };
}

/* ---------- 2. Understand one value ---------- */

export const isEmpty = v => v.trim() === '' || FAKE_EMPTY.has(v.trim().toLowerCase());

// "1 250,50", "1,250.50" and "1250.5" are the same number written three ways.
export function toNumber(v) {
  let s = v.trim().replace(/[\s\u00a0\u202f]/g, '');
  if (!/^[-+]?[\d.,]*\d$/.test(s)) return null;
  const comma = s.lastIndexOf(','), dot = s.lastIndexOf('.');
  if (comma >= 0 && dot >= 0) s = comma > dot ? s.replace(/\./g, '').replace(',', '.') : s.replace(/,/g, '');
  else if (comma !== s.indexOf(',')) s = s.replace(/,/g, '');      // 1,250,000
  else if (comma >= 0) s = s.replace(',', '.');                    // 24,500 is read as 24.5
  const n = Number(s);
  return Number.isFinite(n) ? n : null;
}

const DATE_SHAPES = [
  { name: 'YYYY-MM-DD', re: /^(\d{4})-(\d{2})-(\d{2})$/, order: [1, 2, 3] },
  { name: 'DD/MM/YYYY', re: /^(\d{2})\/(\d{2})\/(\d{4})$/, order: [3, 2, 1] },
  { name: 'DD-MM-YYYY', re: /^(\d{2})-(\d{2})-(\d{4})$/, order: [3, 2, 1] },
];

export function dateShape(v) {
  for (const shape of DATE_SHAPES) {
    const m = v.trim().match(shape.re);
    if (!m) continue;
    const [y, mo, d] = shape.order.map(i => +m[i]);
    const t = new Date(Date.UTC(y, mo - 1, d));
    if (t.getUTCMonth() === mo - 1 && t.getUTCDate() === d) return shape;   // rejects 31/02
  }
  return null;
}

/* ---------- 3. Profile a column ---------- */

function quantile(sorted, q) {
  const at = (sorted.length - 1) * q, low = Math.floor(at);
  return sorted[low] + (sorted[Math.min(low + 1, sorted.length - 1)] - sorted[low]) * (at - low);
}

export function profileColumn(name, values) {
  const full = [];
  values.forEach((v, row) => { if (!isEmpty(v)) full.push({ v, row }); });
  const numbers = full.filter(x => toNumber(x.v) !== null).length;
  const dates = full.filter(x => dateShape(x.v)).length;
  const need = full.length * 0.8;                         // 80% agreement decides the type
  // A leading zero (postcode, phone) means a code: turning it into a number would destroy it.
  const isCode = full.some(x => /^0\d+$/.test(x.v.trim()));
  const type = !full.length ? 'empty' : dates >= need ? 'date' : numbers >= need && !isCode ? 'number' : 'text';

  const findings = [];
  const add = (kind, rows, one, many) => {
    if (rows.length) findings.push({ column: name, kind, rows, text: rows.length === 1 ? one : many });
  };
  const rowsOf = list => list.map(x => x.row);

  const blank = [], fake = [];
  values.forEach((v, r) => { if (v.trim() === '') blank.push(r); else if (isEmpty(v)) fake.push(r); });
  add('missing', blank, 'empty cell', 'empty cells');
  add('fake-empty', fake, 'cell says something like "N/A" instead of being empty', 'cells say things like "N/A" instead of being empty');
  add('spaces', rowsOf(full.filter(x => x.v !== x.v.trim())), 'value has extra spaces around it', 'values have extra spaces around them');

  if (type === 'number') {
    add('wrong-type', rowsOf(full.filter(x => toNumber(x.v) === null)), 'value is not a number', 'values are not numbers');
    add('number-format', rowsOf(full.filter(x => toNumber(x.v) !== null && Number.isNaN(Number(x.v.trim())))),
      'number is written in a format a database cannot read', 'numbers are written in a format a database cannot read');
    const nums = full.map(x => ({ n: toNumber(x.v), row: x.row })).filter(x => x.n !== null);
    const sorted = nums.map(x => x.n).sort((a, b) => a - b);
    if (sorted.length >= 8) {
      const q1 = quantile(sorted, 0.25), q3 = quantile(sorted, 0.75), reach = 3 * (q3 - q1);
      if (reach > 0) add('outlier', rowsOf(nums.filter(x => x.n < q1 - reach || x.n > q3 + reach)),
        `value is far outside the usual range (${q1} to ${q3})`, `values are far outside the usual range (${q1} to ${q3})`);
    }
  }
  if (type === 'date') {
    add('wrong-type', rowsOf(full.filter(x => !dateShape(x.v))), 'value is not a valid date', 'values are not valid dates');
    const byShape = {};
    full.forEach(x => { const s = dateShape(x.v); if (s) (byShape[s.name] ||= []).push(x.row); });
    const shapes = Object.entries(byShape).sort((a, b) => b[1].length - a[1].length);
    if (shapes.length > 1) add('date-format', shapes.slice(1).flatMap(s => s[1]),
      `date does not use the main format (${shapes[0][0]})`, `dates do not use the main format (${shapes[0][0]})`);
  }
  if (type === 'text') {
    // Same word, different capitals: "Tunis", "tunis", "TUNIS". Keep the most common spelling.
    const groups = new Map();
    full.forEach(x => {
      const key = x.v.trim().toLowerCase();
      if (!groups.has(key)) groups.set(key, {});
      (groups.get(key)[x.v.trim()] ||= []).push(x.row);
    });
    const minority = [];
    for (const spellings of groups.values()) {
      const list = Object.entries(spellings).sort((a, b) => b[1].length - a[1].length);
      list.slice(1).forEach(s => minority.push(...s[1]));
    }
    add('spelling', minority, 'value differs only by capital letters', 'values differ only by capital letters');
  }
  const distinct = new Set(full.map(x => x.v.trim())).size;
  return { name, type, filled: full.length, distinct, findings };
}

/* ---------- 4. Profile the table ---------- */

export function checkTable({ columns, rows }) {
  const profiles = columns.map((c, i) => profileColumn(c, rows.map(r => r[i])));
  const seen = new Set(), repeated = [];
  rows.forEach((r, i) => {
    const key = JSON.stringify(r.map(v => v.trim()));
    if (seen.has(key)) repeated.push(i); else seen.add(key);
  });
  const findings = profiles.flatMap(p => p.findings);
  if (repeated.length) findings.unshift({ column: null, kind: 'duplicate', rows: repeated, 
    text: repeated.length === 1 ? 'row is an exact copy of an earlier row' : 'rows are exact copies of an earlier row' });

  const cells = new Set();
  findings.forEach(f => f.rows.forEach(r => cells.add(`${r}|${f.column ?? '*'}`)));
  const total = rows.length * columns.length || 1;
  return { profiles, findings, repeated, clean: Math.max(0, 1 - cells.size / total) };
}

/* ---------- 5. Suggest the cleaning, as SQL you can read first ---------- */

const ident = s => '"' + s.replace(/"/g, '""') + '"';
const literal = s => "'" + s.replace(/'/g, "''") + "'";
export const safeName = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
  .replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '') || 'column';

// PostgreSQL 16 or newer. The raw table holds text only. Values that cannot be converted become NULL, never an error.
export function cleaningSql({ columns }, report, source = 'raw_data') {
  const fakes = [...FAKE_EMPTY].map(literal).join(', ');
  const used = {};
  const lines = report.profiles.map((p, i) => {
    const raw = `trim(${ident(columns[i])})`;
    const base = `case when lower(${raw}) in ('', ${fakes}) then null else ${raw} end`;
    let sql = base;
    if (p.type === 'number') {
      const s = `regexp_replace(${raw}, '\\s', '', 'g')`;
      sql = `case\n      when ${s} ~ '^[-+]?[0-9.]*,[0-9]+$' then replace(replace(${s}, '.', ''), ',', '.')::numeric\n`
          + `      when ${s} ~ '^[-+]?([0-9]+|[0-9]{1,3}(,[0-9]{3})+)(\\.[0-9]+)?$' then replace(${s}, ',', '')::numeric\n    end`;
    }
    if (p.type === 'date') {
      // Turn DD/MM/YYYY into YYYY-MM-DD, then let PostgreSQL say if that day exists (31/02 does not).
      const iso = `regexp_replace(${raw}, '^(\\d{2})[/-](\\d{2})[/-](\\d{4})$', '\\3-\\2-\\1')`;
      sql = `case when ${iso} ~ '^\\d{4}-\\d{2}-\\d{2}$'\n       and pg_input_is_valid(${iso}, 'date')\n      then (${iso})::date end`;
    }
    if (p.type === 'text' && p.findings.some(f => f.kind === 'spelling')) {
      sql = `initcap(${base})`;
    }
    let name = safeName(p.name);
    used[name] = (used[name] || 0) + 1;
    if (used[name] > 1) name += '_' + used[name];
    return `    ${sql} as ${ident(name)}`;
  });
  const distinct = report.repeated.length ? 'select distinct' : 'select';
  return `create view clean_data as\n${distinct}\n${lines.join(',\n')}\nfrom ${ident(source)};`;
}
