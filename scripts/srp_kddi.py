"""SRP現場ナビ KDDI版（site/srp-kddi/index.html）を月次Excelから作る。

使い方:
  python scripts/srp_kddi.py "<Excelのパス>"            # ページを書き出す（pushはしない）
  python scripts/srp_kddi.py "<Excelのパス>" --dry-run  # 読み取った内容のレポートだけ
  ※ srp_update.py（ドコモ版）を動かすと、最後にこれも自動で動く（2026-12-12 CEO決定）

仕様（2026-12-12 CEO決定）:
  - Excelの「KDDI」を含むシート（【N月】SRP施策KDDI）を使う。代理店は全部のせる（エリアでしぼらない）
  - 「担当」列（個人名）は読み込まない・のせない（2026-11-02 のルール）
  - 「特別施策ヒアリング可否」シートは、同じ名前がドコモの段にもあるので、KDDIの段（後ろの行）を使う
  - 施策ガイド・ポイント一覧・報告フォーマットは scripts/srp_kddi_content.json（提案書が変わったらCEO確認のうえ直す）
  - 金額はのせない
  - 前回の内容は data/srp_kddi_last.json（gitignore対象）に保存し、差分をレポートする
"""
import datetime
import json
import re
import sys
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "site" / "srp-kddi" / "index.html"
TPL = Path(__file__).with_name("srp_kddi_template.html")
CONTENT = Path(__file__).with_name("srp_kddi_content.json")
SNAP = ROOT / "data" / "srp_kddi_last.json"


def to_md(v):
    if isinstance(v, (int, float)):
        v = datetime.datetime(1899, 12, 30) + datetime.timedelta(days=int(v))
    if isinstance(v, (datetime.datetime, datetime.date)):
        return f"{v.month}/{v.day}"
    return str(v).strip() if v is not None else ""


def header(ws, need):
    for r in ws.iter_rows(min_row=1, max_row=10):
        vals = {str(c.value).strip(): c.column for c in r if c.value is not None}
        if all(k in vals for k in need):
            return r[0].row, vals
    return None


def read_excel(path):
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = next((w for w in wb if "KDDI" in w.title), None)
    if ws is None:
        sys.exit("KDDIシートが見つかりません: " + ", ".join(w.title for w in wb))
    h = header(ws, ("代理店", "備考"))
    if not h:
        sys.exit("KDDIシートに「代理店」「備考」の見出し行がありません")
    hrow, cols = h
    c_kb, c_ag, c_dt, c_nt = cols.get("広域/地場"), cols["代理店"], cols.get("ヒアリング可否"), cols["備考"]
    c_ty = c_ag + 1  # 代理店の右隣が 直営/二次/-
    period = month = None
    for r in ws.iter_rows(min_row=1, max_row=2):
        for c in r:
            m = re.search(r"【(\d+)/(\d+)[～~〜-](\d+)/(\d+)】", str(c.value or ""))
            if m:
                month = int(m.group(1))
                period = f"{m.group(1)}/{m.group(2)}〜{m.group(3)}/{m.group(4)}"
    agencies, kb = [], ""
    for r in range(hrow + 1, ws.max_row + 1):
        g = lambda col: ws.cell(r, col).value if col else None
        if g(c_kb):
            kb = str(g(c_kb)).strip()
        if g(c_ag):
            agencies.append({"name": str(g(c_ag)).strip(), "area": kb, "rows": []})
        ty, dt = g(c_ty), g(c_dt)
        if not agencies or (ty is None and dt is None):
            continue
        t = str(ty or "-").strip()
        agencies[-1]["rows"].append({"kind": "全体" if t == "-" else t, "start": to_md(dt),
                                     "note": str(g(c_nt) or "").strip()})
    # 特別施策（KDDIの段＝同じ名前なら後ろの行を使う）
    sp = next((w for w in wb if "特別施策" in w.title), None)
    special = {}
    if sp is not None:
        h2 = header(sp, ("代理店",))
        if h2:
            hr, hv = h2
            ca = hv["代理店"]
            c_ni = next((v for k, v in hv.items() if "握り" in k), None)
            c_ot = hv.get("その他")
            a = ""
            for r in range(hr + 1, sp.max_row + 1):
                if sp.cell(r, ca).value:
                    a = str(sp.cell(r, ca).value).strip()
                    ni = str(sp.cell(r, c_ni).value or "").strip() if c_ni else ""
                    ot = str(sp.cell(r, c_ot).value or "").strip() if c_ot else ""
                    special[a] = {"nigiri": ni, "other": "" if ot in ("", "-") else ot}
    names = {x["name"] for x in agencies}
    for x in agencies:
        s = special.get(x["name"], {})
        x["nigiri"], x["other"] = s.get("nigiri", ""), s.get("other", "")
    return month, period, agencies, sorted(k for k in special if k in names)


def build(path, dry=False):
    month, period, agencies, sp_names = read_excel(path)
    content = json.loads(CONTENT.read_text("utf-8"))
    content.pop("_説明", None)
    extra = [e for e in content.pop("extra_notes", []) if e["month"] == month]
    # KPI報酬ガイドはドコモ版と同じもの（正本は srp_docomo_v2_content.json）（2026-12-12 CEO）
    content["kpi"] = json.loads(CONTENT.with_name("srp_docomo_v2_content.json").read_text("utf-8"))["kpi"]
    # Excelにない月限定の注記（extra_notes）はページだけに足す。基準データ（SNAP）には入れない
    shown = json.loads(json.dumps(agencies))
    for e in extra:
        hit = [x for x in shown if x["name"] == e["name"]]
        if not hit:
            print(f"【要確認】注記の代理店が見つかりません: {e['name']}")
        for x in hit:
            for row in x["rows"]:
                row["note"] = (e["note"] + "\n" + row["note"]).strip()
    data = {"month": month, "period": period, "agencies": shown, **content}
    prev = json.loads(SNAP.read_text("utf-8"))["agencies"] if SNAP.exists() else []
    pn = {x["name"]: x for x in prev}
    new = [x["name"] for x in agencies if x["name"] not in pn]
    changed = [x["name"] for x in agencies if x["name"] in pn and pn[x["name"]] != x]
    gone = [n for n in pn if n not in {x["name"] for x in agencies}]
    odd = [(x["name"], r["kind"], r["start"]) for x in agencies for r in x["rows"] if not re.fullmatch(r"\d+/\d+", r["start"])]
    print(f"== {month}月 KDDI（{period}）: {len(agencies)}社 / 握り施策〇: "
          + "・".join(x["name"] for x in agencies if x["nigiri"] == "〇")
          + " / 特別施策の行: " + "・".join(sp_names) + " ==")
    print(f"新規: {len(new)} {new}\n変更: {len(changed)} {changed}\n削除: {len(gone)} {gone}")
    for o in odd:
        print(f"【要確認】開始日が日付でない: {o}")
    if dry:
        print("(dry-run: KDDI版のファイルは変更していません)")
        return
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = TPL.read_text("utf-8").replace("__DATA__", payload)
    PAGE.parent.mkdir(exist_ok=True)
    PAGE.write_text(html, "utf-8", newline="")
    SNAP.parent.mkdir(exist_ok=True)
    SNAP.write_text(json.dumps({"month": month, "agencies": agencies}, ensure_ascii=False, indent=1), "utf-8")
    print(f"更新しました: {PAGE}\n基準データ更新: {SNAP}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    build(args[0], "--dry-run" in sys.argv)
