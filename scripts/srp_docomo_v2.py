"""ドコモ版 SRP現場ナビ（カード型）site/srp/index.html を作る。（2026-12-12 CEO決定で /srp/ をカード型に切りかえ）

使い方:
  python scripts/srp_docomo_v2.py      # 今のドコモ版（site/srp/index.html）から読み取って書き出す
  ※ srp_update.py（ドコモ版の月次更新）を動かすと、最後にこれも自動で動く

しくみ（2026-12-12 CEO決定：別のURLで作って見比べ、OKなら /srp/ を切りかえる）:
  - 代理店の行（誰に聞く？・注意事項の手で整えた表記）と報告フォーマットの文は、scripts/srp_docomo_source.html（もとの表の形のページ）から毎回読み取る
    → 文を直すときは srp_docomo_source.html を直してから、これを動かす
  - 固定の中身（3大ルール・報酬ガイド・MXM18法人など）は scripts/srp_docomo_v2_content.json
  - 「担当」（個人名）はもともと今のページにないので、のらない
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "scripts" / "srp_docomo_source.html"  # 表の形の元ページ（公開しない。srp_update.py が毎月直す）
PAGE = ROOT / "site" / "srp" / "index.html"
NAMES = {"TGAIA": "ティーガイア", "MXM": "MXモバイリング", "KCS": "兼松コミュニケーションズ", "ITX": "アイ・ティ・エックス"}  # 表示は正式名（2026-12-12 CEO）
TPL = Path(__file__).with_name("srp_docomo_v2_template.html")
CONTENT = Path(__file__).with_name("srp_docomo_v2_content.json")
DARK = {"#B91C1C": "#FF8A80", "#C2410C": "#FFB066", "#15803D": "#5BE39A"}  # 黒い背景で読める色に


def copy_text(s, i):
    m = re.search(r'<div class="copy-text" id="%s">(.*?)</div>' % i, s, re.S)
    if not m:
        sys.exit(f"今のドコモ版に {i} が見つかりません")
    t = re.sub(r"<br\s*/?>", "\n", m.group(1))
    return html.unescape(re.sub(r"<[^>]+>", "", t)).strip("\n")


def strip_top(t):
    """1行目の先頭にある【〇〇】だけを取る。残りが空ならその行ごと消す。"""
    first, _, rest = t.partition("\n")
    first = re.sub(r"^【[^】]*】", "", first).strip()
    return (first + "\n" + rest) if first else rest


def recolor(h):
    for a, b in DARK.items():
        h = h.replace(a, b).replace(a.lower(), b)
    return h


def build():
    s = SRC.read_text("utf-8")
    i = s.index('id="agencyTable"')
    b = s.index("<tbody>", i)
    e = s.index("</tbody>", b)
    agencies, idx = [], {}
    for tr in re.findall(r"<tr>(.*?)</tr>", s[b:e], re.S):
        c = re.findall(r"<td>(.*?)</td>", tr, re.S)
        if len(c) < 6:
            continue
        name = html.unescape(re.sub(r"<.*?>", "", c[1])).strip()
        if name not in idx:
            idx[name] = len(agencies)
            agencies.append({"name": NAMES.get(name, name), "area": c[0].strip(), "rows": []})
        kind = c[2].strip()
        agencies[idx[name]]["rows"].append({"kind": "全体" if kind == "-" else kind, "start": c[3].strip(),
                                             "who": recolor(c[4].strip()), "note": recolor(c[5].strip())})
    mm = re.search(r"📋 (\d+)月SRP ドコモ代理店", s)
    content = json.loads(CONTENT.read_text("utf-8"))
    content.pop("_説明", None)
    texts = {k: copy_text(s, "txt-" + k) for k in
             ("detail-full", "sec-jisya", "sec-tasha", "sec-tr", "sec-free", "detail-sample",
              "srp-ok", "srp-ok-fmt", "srp-ng", "srp-ng-fmt", "fff8-ok", "fff8-ok-fmt", "fff8-ng", "fff8-ng-fmt")}
    for k in ("sec-jisya", "sec-tasha", "sec-tr", "sec-free"):  # 各フォーマットのいちばん上の【】は不要（2026-12-12 CEO）
        texts[k] = strip_top(texts[k])
    data = {"month": int(mm.group(1)) if mm else None, "agencies": agencies, "texts": texts, **content}
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    PAGE.parent.mkdir(exist_ok=True)
    PAGE.write_text(TPL.read_text("utf-8").replace("__DATA__", payload), "utf-8", newline="")
    rows = sum(len(a["rows"]) for a in agencies)
    print(f"== ドコモ版（カード型）: {data['month']}月 {len(agencies)}法人 / {rows}行 → {PAGE}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    build()
