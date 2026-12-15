# -*- coding: utf-8 -*-
"""デスクトップの「◯月マスタミス」フォルダ（10月マスタミス、11月マスタミス…）にある
*_resultMMDD.xlsx を全自動検出して portal_json_data.json を再生成する。
各店舗データには month（例 2026-11）を付け、ポータルで月ごとに切り替えられるようにする。"""
import openpyxl, json, os, re, sys, datetime, ctypes, ctypes.wintypes
sys.stdout.reconfigure(encoding='utf-8')

# 12/15：KDDI版を追加。引数に kddi を付けると「◯月マスタミス_KDDI」フォルダを読み、portal_json_data_kddi.json を作る。
# 引数なし（これまでどおり）＝ドコモ。--desktop <フォルダ> は試し用（読む場所を変える）。
CARRIER = 'kddi' if 'kddi' in sys.argv[1:] else 'docomo'
DESKTOP = r'C:\Users\marum\OneDrive\デスクトップ'
if '--desktop' in sys.argv:
    DESKTOP = sys.argv[sys.argv.index('--desktop') + 1]
# 「10月マスタミス」「11月マスタミス」のような名前のフォルダを全部読む（12月以降もフォルダを作るだけでよい）
SRC_DIR_PATTERN = re.compile(r'^\d{1,2}月マスタミス_KDDI$' if CARRIER == 'kddi' else r'^\d{1,2}月マスタミス$')
# 一時ファイルと集計JSONは data/ に置く（Gitには入らない）
WORK_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'data')
JSON_NAME = 'portal_json_data_kddi.json' if CARRIER == 'kddi' else 'portal_json_data.json'
print('対象：', 'KDDI' if CARRIER == 'kddi' else 'ドコモ')

def safe_copy(src, dst):
    k = ctypes.windll.kernel32
    k.CreateFileW.restype = ctypes.wintypes.HANDLE
    h = k.CreateFileW(src, 0x80000000, 0x7, None, 3, 0x80, None)
    if h in (-1, 0xFFFFFFFFFFFFFFFF, None):
        raise PermissionError(src)
    o = k.CreateFileW(dst, 0x40000000, 0, None, 2, 0x80, None)
    buf = ctypes.create_string_buffer(65536)
    r = ctypes.wintypes.DWORD(); w = ctypes.wintypes.DWORD()
    while k.ReadFile(h, buf, 65536, ctypes.byref(r), None) and r.value:
        k.WriteFile(o, buf, r.value, ctypes.byref(w), None)
    k.CloseHandle(h); k.CloseHandle(o)

def parse_file(path, date_str):
    tmp = os.path.join(WORK_DIR, 'tmp_scan.xlsx')
    safe_copy(path, tmp)
    wb = openpyxl.load_workbook(tmp, data_only=True)
    sh = wb['店舗マスタ'] if '店舗マスタ' in wb.sheetnames else wb[wb.sheetnames[0]]
    headers = [str(sh.cell(row=1, column=c).value or f'Col{c}').strip() for c in range(1, sh.max_column + 1)]
    # 11/5: 列は見出しの名前で探す（11月から先頭に「店舗コード」列が増え、位置がずれたため）。
    # 見出しが無い古い形式は、これまでどおりの位置（1列目=店舗・4列目=最終更新スタッフ・5列目）を使う。
    def col_of(name, default):
        return headers.index(name) + 1 if name in headers else default
    c_shop = col_of('店舗', 1)
    c_staff = col_of('最終更新スタッフ', 4)
    c_sv = col_of('シフト稼働日', 5)
    c_code = col_of('店舗コード', None)
    shop_cols = {c_shop} | ({c_code} if c_code else set())  # 店舗名・店舗コードの赤＝「A列赤（マスタミス）」扱い
    shops = []
    for r in range(2, sh.max_row + 1):
        v = sh.cell(row=r, column=c_shop).value
        if not v or str(v).strip() == '店舗':
            continue
        staff = str(sh.cell(row=r, column=c_staff).value or '未設定').strip()
        sv = str(sh.cell(row=r, column=c_sv).value or '').strip()
        is_a_red, non_a = False, []
        for c in range(1, sh.max_column + 1):
            f = sh.cell(row=r, column=c).fill
            if f and f.fill_type and f.fill_type != 'none':
                fg = str(getattr(f.fgColor, 'rgb', '') or getattr(f.start_color, 'rgb', '') or '').upper()
                if 'FF0000' in fg or fg == 'RED':
                    if c in shop_cols:
                        is_a_red = True
                    else:
                        non_a.append(headers[c - 1])
        shops.append({'name': str(v).strip(), 'staff': staff, 'sv': sv, 'date': date_str,
                      'is_a_red': is_a_red, 'non_a_count': len(non_a), 'non_a_items': non_a})
    wb.close()
    os.remove(tmp)
    return shops

def month_key(fn, mm):
    """ファイル名の作成日時(shop_masters_YYYYMM...)から年を決め、データの月(mm)と合わせて 'YYYY-MM' を返す"""
    m = re.search(r'shop_masters_(\d{4})(\d{2})', fn)
    if m:
        year, file_mm = int(m.group(1)), int(m.group(2))
        if int(mm) > file_mm:  # 例: 1月に作られた12月分のファイル → 前の年
            year -= 1
    else:
        year = datetime.date.today().year
    return f'{year}-{mm}'

files = {}  # 'YYYY-MM-DD' -> (ファイルの場所, 'MM/DD', 'YYYY-MM')
for folder in sorted(os.listdir(DESKTOP)):
    src = os.path.join(DESKTOP, folder)
    if not (SRC_DIR_PATTERN.match(folder) and os.path.isdir(src)):
        continue
    for fn in os.listdir(src):
        # 12月から名前が「_result_1201.xlsx」（resultの後ろに _）になったので、_ があってもなくても読む
        m = re.search(r'_result_?(\d{2})(\d{2})\.xlsx$', fn, re.I)
        if m:
            mk = month_key(fn, m.group(1))
            files[f'{mk}-{m.group(2)}'] = (os.path.join(src, fn), f'{m.group(1)}/{m.group(2)}', mk)

# 11/5: 毎回読み直すのは「いちばん新しい月」だけ。終わった月（例：10月）は前回の集計結果をそのまま使う。
# 前回の結果にその月が無いとき（初回・別のPCなど）だけ、その月のファイルも読む。
json_path = os.path.join(WORK_DIR, JSON_NAME)
latest_month = max(v[2] for v in files.values()) if files else None
prev_shops = {}  # 'YYYY-MM' -> [店舗データ]
if os.path.exists(json_path):
    try:
        with open(json_path, encoding='utf-8') as f:
            for info in json.load(f).get('staff_data', {}).values():
                for it in info.get('shops', []):
                    prev_shops.setdefault(it.get('month'), []).append(it)
    except Exception as e:
        print('前回の集計結果を読めなかったため、全部の月を読み直します:', e)
        prev_shops = {}

all_shops, reused = [], set()
for key in sorted(files):
    path, d, mk = files[key]
    if mk != latest_month and mk in prev_shops:
        if mk not in reused:
            reused.add(mk)
            all_shops.extend(prev_shops[mk])
            print(f'{mk}: 前回の集計結果を使用（{len(prev_shops[mk])}店舗・読み直しなし）')
        continue
    shops = parse_file(path, d)
    print(f'{d}: {len(shops)}店舗 ({os.path.basename(os.path.dirname(path))}/{os.path.basename(path)})')
    for it in shops:
        it['month'] = mk
    all_shops.extend(shops)

staff_data, col_ranking = {}, {}
for it in all_shops:
    s = staff_data.setdefault(it['staff'], {'a_count': 0, 'non_a_red_total': 0, 'shops': []})
    s['a_count'] += it['is_a_red']
    s['non_a_red_total'] += it['non_a_count']
    for col in it['non_a_items']:
        col_ranking[col] = col_ranking.get(col, 0) + 1
    s['shops'].append(it)

for info in staff_data.values():
    t = len(info['shops'])
    info['miss_rate'] = round(info['a_count'] / t * 100, 1) if t else 0.0

# 12/15 CEO決定C：チェックツールの「要対応一覧」シートも読む（新しいポータル master-miss-v2 用）。
# 一覧があるかどうかも残す（10月はツールに一覧がなかった →「データなし」と表示する）。
def parse_todo(path, d, mk):
    tmp = os.path.join(WORK_DIR, 'tmp_todo.xlsx')
    safe_copy(path, tmp)
    wb = openpyxl.load_workbook(tmp, read_only=True, data_only=True)
    try:
        if '要対応一覧' not in wb.sheetnames:
            return None, ''
        rows = list(wb['要対応一覧'].iter_rows(values_only=True))
    finally:
        wb.close()
        os.remove(tmp)
    note = str(rows[1][0] or '') if len(rows) > 1 and rows[1] else ''
    hi = next((i for i, r in enumerate(rows) if r and r[0] == '店舗'), None)
    if hi is None:
        return [], note
    head, out = list(rows[hi]), []
    for r in rows[hi + 1:]:
        if not r or not r[0] or not r[1]:
            continue  # 「要対応はありませんでした」の行・空行
        rec = dict(zip(head, r))
        out.append({'month': mk, 'date': d, 'shop': str(rec.get('店舗') or '').strip(),
                    'item': str(rec.get('項目') or '').strip(), 'reason': str(rec.get('理由') or '').strip(),
                    'staff': str(rec.get('最終更新者') or '').strip() or '未設定'})
    return out, note

# 12/16 CEO OK：古いチェックツールで作った結果ファイルを見つけて知らせる（止めはしない）。
# v3（ドコモ・12/15〜）と KDDI v2 の「要対応一覧」の説明には必ず「翌朝6時より前も含む」が入る。
# 12/15 6:00 より後に引いたマスタの結果なのに、この言葉がない・一覧がない → 古い版で作った可能性が高い。
NEW_TOOL_WORD = '翌朝6時より前も含む'
NEW_TOOL_FROM = '202612150600'
def pulled_of(path):
    m = re.search(r'shop_masters_(\d{12})', os.path.basename(path))
    return m.group(1) if m else ''

todo, has_list, old_tool = [], {}, []
for key in sorted(files):
    path, d, mk = files[key]
    items, note = parse_todo(path, d, mk)
    has_list[f'{mk}|{d}'] = items is not None
    todo.extend(items or [])
    if pulled_of(path) >= NEW_TOOL_FROM and NEW_TOOL_WORD not in note:
        old_tool.append(f'{d}（{os.path.basename(path)}）')
print('要対応一覧:', len(todo), '件')
if old_tool:
    print('')
    print('⚠️ 古いチェックツールで作られた結果ファイルがあります。共有ドライブの新しい版で作り直してください：')
    for x in old_tool:
        print('   -', x)
    print('')

with open(json_path, 'w', encoding='utf-8') as f:
    json.dump({'staff_data': staff_data, 'col_ranking': col_ranking, 'todo': todo, 'has_list': has_list,
               'available_dates': [files[k][1] for k in sorted(files)],
               'months': sorted({v[2] for v in files.values()})}, f, ensure_ascii=False, indent=2, default=str)
print('合計:', sum(len(v['shops']) for v in staff_data.values()), '店舗')
