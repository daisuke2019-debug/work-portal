# work-portal

仕事用ツールの公開リポジトリ。GitHub Pages で公開されるのは `site/` フォルダだけ。

| フォルダ | 内容 | URL |
|---|---|---|
| `site/srp/` | DCM SRP現場ナビ（カード型・2026-12-12切りかえ。元の表の形は scripts/srp_docomo_source.html） | https://daisuke2019-debug.github.io/work-portal/srp/ |
| `site/srp-kddi/` | KDDI SRP現場ナビ（カード型・2026-12-12〜） | https://daisuke2019-debug.github.io/work-portal/srp-kddi/ |
| `site/master-miss/` | 店舗マスタミスポータル（いまの形） | https://daisuke2019-debug.github.io/work-portal/master-miss/ |
| `site/master-miss-v2/` | 店舗マスタミスポータル ドコモ版・新デザイン（2026-12-15〜。CEOのOK後に /master-miss/ を切りかえ予定） | https://daisuke2019-debug.github.io/work-portal/master-miss-v2/ |
| `site/master-miss-kddi/` | 店舗マスタミスポータル KDDI版（2026-12-15〜。データは2027年1月から） | https://daisuke2019-debug.github.io/work-portal/master-miss-kddi/ |
| `site/annotator/` | 画像注釈・手順書スタジオ | https://daisuke2019-debug.github.io/work-portal/annotator/ |

## ルール
- 公開するファイルは必ず `site/` の中に置く。
- Excel・CSV・集計JSONは `data/` に置く（Gitには入らない）。
- マスタミスポータルの更新: `マスタミス更新.bat` をダブルクリック（6手順でドコモとKDDIをまとめて更新して公開）。中身は次のとおり（どのフォルダから実行してもよい）。
  - ドコモ：`python scripts/master-miss/update_all.py` → `build_portal.py`（`site/master-miss/`）→ `build_portal_v2.py`（`site/master-miss-v2/`）。読む場所＝デスクトップの「◯月マスタミス」。
  - KDDI：`python scripts/master-miss/update_all.py kddi` → `build_portal_v2.py kddi`（`site/master-miss-kddi/`）。読む場所＝デスクトップの「◯月マスタミス_KDDI」。
  - 結果ファイルの名前は `…_result_MMDD.xlsx`（MMDD＝シフト稼働日）。数えるもの＝CEOが付けた真っ赤（FF0000。店舗名・店舗コードが赤＝マスタミス、ほかのセル＝項目のミス）と、チェックツールの「要対応一覧」シートの件数（2026-12-15 CEO決定C）。
  - チェックツールを動かすと真っ赤は消える。真っ赤は判定のあとに付ける。
  - `update_all.py --desktop <フォルダ>` で読む場所を変えられる（試し用。試しのデータは公開しない）。
