@echo off
chcp 65001 >nul
rem 店舗マスタミスポータルの毎日の更新（デスクトップの「◯月マスタミス」＝ドコモ、「◯月マスタミス_KDDI」＝KDDI のExcelを集計して公開する）
cd /d "%~dp0"
echo [1/6] ドコモのExcelを集計しています...
python scripts\master-miss\update_all.py || goto :error
echo [2/6] ポータルのページを作っています...
python scripts\master-miss\build_portal.py || goto :error
echo [3/6] 新しいデザインのページ（master-miss-v2）を作っています...
python scripts\master-miss\build_portal_v2.py || goto :error
echo [4/6] KDDIのExcelを集計しています（デスクトップの「◯月マスタミス_KDDI」）...
python scripts\master-miss\update_all.py kddi || goto :error
echo [5/6] KDDI版のページ（master-miss-kddi）を作っています...
python scripts\master-miss\build_portal_v2.py kddi || goto :error
echo [6/6] 公開しています...
git add site/master-miss/index.html site/master-miss-v2/index.html site/master-miss-kddi/index.html
git diff --cached --quiet
if errorlevel 1 (
  git commit -m "Update master-miss data" || goto :error
) else (
  echo 新しい変更はありませんでした。送れていない更新が残っていないか確認します...
)
rem 前回の送信に失敗していても、ここで必ず送り直す
git push || goto :error
echo 完了しました。1分ほどで https://daisuke2019-debug.github.io/work-portal/master-miss/ に反映されます。
pause
exit /b 0
:error
echo エラーが発生しました。画面の内容をタクトに見せてください。
pause
exit /b 1
