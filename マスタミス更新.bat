@echo off
chcp 65001 >nul
rem 店舗マスタミスポータルの毎日の更新（デスクトップの「◯月マスタミス」フォルダ（10月・11月…）のExcelを集計して公開する）
cd /d "%~dp0"
echo [1/4] Excelを集計しています...
python scripts\master-miss\update_all.py || goto :error
echo [2/4] ポータルのページを作っています...
python scripts\master-miss\build_portal.py || goto :error
echo [3/4] 新しいデザインのページ（master-miss-v2）を作っています...
python scripts\master-miss\build_portal_v2.py || goto :error
echo [4/4] 公開しています...
git add site/master-miss/index.html site/master-miss-v2/index.html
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
