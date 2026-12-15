# -*- coding: utf-8 -*-
"""店舗マスタミスポータル 新デザイン：ドコモ版 site/master-miss-v2/ ・KDDI版 site/master-miss-kddi/ を作る。
12/15 CEO決定：試作B（明るい画面を整えたもの）／数え方C（CEOの赤＋チェックツールの要対応一覧）。
データは update_all.py が作る data/portal_json_data.json（staff_data・todo・has_list）。
いまの公開ページ（build_portal.py → site/master-miss/）には手をつけない。"""
import json, os, sys, datetime
sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# 12/15：KDDI版を追加。引数に kddi を付けると portal_json_data_kddi.json → site/master-miss-kddi/ を作る（引数なし＝ドコモ）。
KDDI = 'kddi' in sys.argv[1:]
DATA_JSON = os.path.join(ROOT, 'data', 'portal_json_data_kddi.json' if KDDI else 'portal_json_data.json')
OUT = os.path.join(ROOT, 'site', 'master-miss-kddi' if KDDI else 'master-miss-v2', 'index.html')
NAME = 'KDDI版' if KDDI else 'ドコモ版'
ACCENT = '#C75500' if KDDI else '#C8102E'   # KDDI＝SRP現場ナビKDDI版と同じオレンジ系／ドコモ＝赤

src = json.load(open(DATA_JSON, encoding='utf-8')) if os.path.exists(DATA_JSON) else {'staff_data': {}}
data = {'shops': [s for info in src['staff_data'].values() for s in info['shops']],
        'todo': src.get('todo', []), 'has_list': src.get('has_list', {})}
DATA = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')

LOGIC = r"""
const D = __DATA__;
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const months = [...new Set(D.shops.map(s => s.month))].sort();
const mLabel = m => Number(m.split('-')[1]) + '月';
let M = months[months.length - 1], DAY = 'all';
const daysOf = m => [...new Set(D.shops.filter(s => s.month === m).map(s => s.date))].sort();
const hasList = (m, d) => d === 'all'
  ? Object.keys(D.has_list).some(k => k.startsWith(m + '|') && D.has_list[k])
  : !!D.has_list[m + '|' + d];
function calc(m, d) {
  const shops = D.shops.filter(s => s.month === m && (d === 'all' || s.date === d));
  const todo = D.todo.filter(t => t.month === m && (d === 'all' || t.date === d));
  const staff = {};
  const S = n => staff[n] ??= {name: n, shops: 0, miss: 0, item: 0, todo: 0, missShops: [], itemList: [], todoList: []};
  shops.forEach(s => { const x = S(s.staff); x.shops++;
    if (s.is_a_red) { x.miss++; x.missShops.push(s.date + ' ' + s.name); }
    if (s.non_a_count) { x.item += s.non_a_count; x.itemList.push({date: s.date, shop: s.name, items: s.non_a_items}); } });
  todo.forEach(t => { const x = S(t.staff || '未設定'); x.todo++; x.todoList.push(t); });
  const list = Object.values(staff).map(x => ({...x, rate: x.shops ? x.miss / x.shops * 100 : 0}));
  const rank = {};
  shops.forEach(s => s.non_a_items.forEach(i => { (rank[i] ??= {item: i, red: 0, tool: 0}).red++; }));
  todo.forEach(t => { (rank[t.item] ??= {item: t.item, red: 0, tool: 0}).tool++; });
  const miss = shops.filter(s => s.is_a_red).length;
  return {shops: shops.length, miss, rate: shops.length ? miss / shops.length * 100 : 0,
          item: shops.reduce((a, s) => a + s.non_a_count, 0), todo: todo.length, list: list,
          rank: Object.values(rank).sort((a, b) => (b.red + b.tool) - (a.red + a.tool)), has: hasList(m, d),
          staffN: new Set(shops.map(s => s.staff)).size};
}
const todoText = (c) => c.has ? c.todo + '件' : 'データなし';
function msg(x, c) {
  const span = DAY === 'all' ? mLabel(M) + '（月の合計）' : DAY + '分';
  let t = `【店舗マスタの確認と修正のお願い】\n${x.name} さん\n\nお疲れさまです。マスタチェックで、直してほしいところが見つかりました。確認と修正をお願いします。\n\n■ 対象：${span}\n■ 巡回した店舗：${x.shops}店舗\n■ マスタミス（店舗名が赤）：${x.miss}件\n■ 項目のミス（ほかのセルが赤）：${x.item}か所\n■ チェックツールの要対応：${c.has ? x.todo + '件' : 'データなし'}`;
  if (x.todoList.length) t += '\n\n▼ 要対応の中身\n' + x.todoList.map(t => `・${t.date} ${t.shop}：${t.item}（${t.reason}）`).join('\n');
  return t + '\n\nよろしくお願いします。';
}
function copy(text) {
  navigator.clipboard.writeText(text).then(() => toast('コピーしました')).catch(() => toast('コピーできませんでした'));
}
function toast(s) { const e = $('#toast'); e.textContent = s; e.classList.add('show'); setTimeout(() => e.classList.remove('show'), 1600); }
function monthRows() {
  return months.map(m => ({m, ...calc(m, 'all')}));
}
"""

PAGE = r"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex, nofollow">
<title>店舗マスタミスポータル｜__NAME__</title>
<style>
:root{--bg:#F5F6F8;--panel:#FFF;--ink:#1F2933;--muted:#6B7280;--accent:__ACCENT__;--line:#E3E6EA;--ok:#15803D;--warn:#B45309;--tool:#1D4ED8}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"Noto Sans JP","Meiryo UI","Meiryo",sans-serif;background:var(--bg);color:var(--ink);font-size:15px;line-height:1.6}
header{background:var(--accent);color:#fff;padding:14px 16px}
header .k{font-size:11px;opacity:.85;font-weight:700}header h1{font-size:20px}
.wrap{max-width:960px;margin:0 auto;padding:12px 16px 40px}
.filters{position:sticky;top:0;background:var(--bg);padding:8px 0;z-index:2;border-bottom:1px solid var(--line)}
.filters .row{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:3px 0}.filters .lab{font-size:12px;color:var(--muted);width:3em}
.chip{border:1px solid var(--line);background:#fff;color:var(--ink);border-radius:8px;padding:3px 10px;font:inherit;font-size:13px}
.chip.on{background:var(--ink);border-color:var(--ink);color:#fff;font-weight:700}
.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:12px}
@media(max-width:700px){.tiles{grid-template-columns:1fr 1fr}}
.tile{background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px;border-top:4px solid var(--line)}
.tile .l{font-size:12px;color:var(--muted);font-weight:700}.tile .v{font-size:32px;font-weight:800;line-height:1.2}.tile .s{font-size:12px;color:var(--muted)}
.t-red{border-top-color:var(--accent)}.t-red .v{color:var(--accent)}.t-tool{border-top-color:var(--tool)}.t-tool .v{color:var(--tool)}.t-warn{border-top-color:var(--warn)}.t-warn .v{color:var(--warn)}
section{background:#fff;border:1px solid var(--line);border-radius:12px;padding:14px;margin-top:14px}
section h2{font-size:17px;margin-bottom:4px}.hint{font-size:12px;color:var(--muted);margin-bottom:8px}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:8px 6px;border-bottom:1px solid var(--line);text-align:right;vertical-align:top}
th:first-child,td:first-child{text-align:left}th{font-size:12px;color:var(--muted);font-weight:700;background:#FAFBFC}
td.red{color:var(--accent);font-weight:800}td.tool{color:var(--tool);font-weight:800}td.warn{color:var(--warn);font-weight:800}
.mini{font-size:12px;color:var(--muted);text-align:left}
.btn{border:1px solid var(--ink);background:#fff;border-radius:8px;font:inherit;font-size:12px;font-weight:700;padding:4px 8px;white-space:nowrap}
.need{border-left:4px solid var(--accent);padding:8px 10px;margin:8px 0;background:#FFF7F7;border-radius:6px}
.need b{font-size:15px}.need .d{font-size:13px;color:var(--muted)}
.rk{display:grid;grid-template-columns:12em 1fr 3em;gap:8px;align-items:center;padding:5px 0;font-size:14px}
@media(max-width:600px){.rk{grid-template-columns:8em 1fr 2.5em}}
.rk .bar{height:12px;border-radius:3px;background:#EEF0F3;display:flex;overflow:hidden}.rk .bar i{display:block;height:100%}
.leg{display:inline-block;width:10px;height:10px;border-radius:2px;margin:0 3px 0 8px}
.ok{color:var(--ok);font-weight:700}
#toast{position:fixed;left:50%;bottom:24px;transform:translateX(-50%);background:var(--ink);color:#fff;font-weight:700;padding:8px 16px;border-radius:999px;font-size:13px;opacity:0;transition:.2s}#toast.show{opacity:1}
</style></head><body>
<header><div class="k">更新：__UPDATED__</div><h1>店舗マスタミスポータル（__NAME__）</h1></header>
<div class="wrap">
  <div class="filters">
    <div class="row"><span class="lab">月</span><span id="mChips"></span></div>
    <div class="row"><span class="lab">日</span><span id="dChips"></span></div>
  </div>
  <div class="tiles" id="tiles"></div>
  <section id="need"></section>
  <section id="staff"></section>
  <section id="rank"></section>
  <section id="month"></section>
</div>
<div id="toast"></div>
<script>
__LOGIC__
let C;
function render() {
  $('#mChips').innerHTML = months.map(m => `<button class="chip ${m === M ? 'on' : ''}" data-m="${m}">${mLabel(m)}</button>`).join(' ');
  $('#dChips').innerHTML = `<button class="chip ${DAY === 'all' ? 'on' : ''}" data-d="all">月の合計</button> ` +
    daysOf(M).map(d => `<button class="chip ${d === DAY ? 'on' : ''}" data-d="${d}">${d.slice(3)}</button>`).join(' ');
  C = calc(M, DAY);
  const span = DAY === 'all' ? mLabel(M) + 'の合計' : DAY + 'の分';
  $('#tiles').innerHTML = `
    <div class="tile t-red"><div class="l">マスタミス（店舗名が赤）</div><div class="v">${C.miss}</div><div class="s">ミス率 ${C.rate.toFixed(1)}%</div></div>
    <div class="tile t-tool"><div class="l">チェックツールの要対応</div><div class="v">${C.has ? C.todo : '<span style="font-size:18px">データなし</span>'}</div><div class="s">要対応一覧の件数</div></div>
    <div class="tile t-warn"><div class="l">項目のミス（ほかのセルが赤）</div><div class="v">${C.item}</div><div class="s">か所</div></div>
    <div class="tile"><div class="l">巡回した店舗</div><div class="v">${C.shops}</div><div class="s">スタッフ ${C.staffN}名</div></div>`;
  const need = C.list.filter(x => x.miss || x.todo).sort((a, b) => (b.miss * 2 + b.todo) - (a.miss * 2 + a.todo));
  $('#need').innerHTML = `<h2>📌 声をかける人（${span}）</h2><div class="hint">マスタミスか要対応がある人だけを出しています。</div>` +
    (need.length ? need.map(x => `<div class="need"><b>${esc(x.name)}</b>　<span class="d">マスタミス ${x.miss}件・要対応 ${C.has ? x.todo + '件' : 'データなし'}</span>
      <div class="d">${x.missShops.map(s => 'マスタミス：' + esc(s)).concat(x.todoList.map(t => `要対応：${esc(t.date)} ${esc(t.shop)} ${esc(t.item)}（${esc(t.reason)}）`)).join('<br>')}</div></div>`).join('')
      : '<div class="ok">声をかける人はいません 🎉</div>');
  const sorted = C.list.slice().sort((a, b) => b.rate - a.rate || b.todo - a.todo || b.item - a.item);
  $('#staff').innerHTML = `<h2>👥 スタッフごと</h2><div class="hint">ミス率（マスタミス ÷ 巡回した店舗）が高い順。</div>
    <div style="overflow-x:auto"><table><tr><th>スタッフ</th><th>巡回</th><th>マスタミス</th><th>ミス率</th><th>項目のミス</th><th>要対応</th><th></th></tr>` +
    sorted.map(x => `<tr><td>${esc(x.name)}</td><td>${x.shops}</td><td class="${x.miss ? 'red' : ''}">${x.miss}</td><td>${x.rate.toFixed(1)}%</td><td class="${x.item ? 'warn' : ''}">${x.item}</td><td class="${x.todo ? 'tool' : ''}">${C.has ? x.todo : '－'}</td>
      <td>${(x.miss || x.item || x.todo) ? `<button class="btn" data-copy="${C.list.indexOf(x)}">連絡文をコピー</button>` : ''}</td></tr>`).join('') + '</table></div>';
  const mx = Math.max(1, ...C.rank.map(r => r.red + r.tool));
  $('#rank').innerHTML = `<h2>📊 ミスが多い項目</h2><div class="hint"><span class="leg" style="background:var(--warn)"></span>CEOが赤をつけた数<span class="leg" style="background:var(--tool)"></span>チェックツールの要対応</div>` +
    (C.rank.length ? C.rank.slice(0, 10).map(r => `<div class="rk"><div>${esc(r.item)}</div><div class="bar"><i style="width:${r.red / mx * 100}%;background:var(--warn)"></i><i style="width:${r.tool / mx * 100}%;background:var(--tool)"></i></div><div><b>${r.red + r.tool}</b></div></div>`).join('') : '<div class="ok">ありません 🎉</div>');
  const rows = monthRows();
  $('#month').innerHTML = `<h2>📅 月の比較</h2><div class="hint">要対応は、チェックツールに「要対応一覧」ができた11月からです。</div><table><tr><th>月</th><th>巡回</th><th>マスタミス</th><th>ミス率</th><th>前の月から</th><th>項目のミス</th><th>要対応</th></tr>` +
    rows.map((r, i) => { const p = rows[i - 1]; const diff = p ? r.rate - p.rate : null;
      return `<tr><td>${mLabel(r.m)}</td><td>${r.shops}</td><td>${r.miss}</td><td>${r.rate.toFixed(1)}%</td><td>${diff === null ? '－' : `<span style="color:${diff > 0 ? 'var(--accent)' : 'var(--ok)'};font-weight:700">${diff > 0 ? '↑悪化' : '↓改善'} ${Math.abs(diff).toFixed(1)}</span>`}</td><td>${r.item}</td><td>${todoText(r)}</td></tr>`; }).join('') + '</table>';
}
document.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.m) { M = b.dataset.m; DAY = 'all'; render(); }
  else if (b.dataset.d) { DAY = b.dataset.d; render(); }
  else if (b.dataset.copy !== undefined) copy(msg(C.list[b.dataset.copy], C));
});
if (months.length) render();
else document.querySelector('.wrap').innerHTML = '<section><h2>まだデータがありません</h2><div class="hint">デスクトップに「◯月マスタミス_KDDI」フォルダを作り、チェック結果（…_result_MMDD.xlsx）を入れて、マスタミス更新.bat を動かすと表示されます。</div></section>';
</script></body></html>"""

html = PAGE.replace('__LOGIC__', LOGIC.replace('__DATA__', DATA)).replace(
    '__UPDATED__', datetime.datetime.now().strftime('%Y/%m/%d %H:%M')).replace('__NAME__', NAME).replace('__ACCENT__', ACCENT)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8', newline='\n').write(html)
print('作成:', OUT, len(data['shops']), '店舗データ / 要対応', len(data['todo']), '件')
