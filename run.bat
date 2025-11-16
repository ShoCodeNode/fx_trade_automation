@echo off
echo ===========================================
echo FX自動取引システム - セットアップと実行
echo ===========================================
echo.

:menu
echo 選択してください:
echo 1. システムテスト実行
echo 2. 機械学習モデル訓練
echo 3. システム開始（本実行）
echo 4. Azure Functions開始
echo 5. 終了
echo.
set /p choice="選択 (1-5): "

if "%choice%"=="1" goto test
if "%choice%"=="2" goto train
if "%choice%"=="3" goto run
if "%choice%"=="4" goto azure
if "%choice%"=="5" goto end

echo 無効な選択です。
goto menu

:test
echo システムテストを実行します...
python test_system.py --workflow
pause
goto menu

:train
echo 機械学習モデルを訓練します...
python train_models.py
pause
goto menu

:run
echo FX自動取引システムを開始します...
echo 停止するには Ctrl+C を押してください。
python main.py
pause
goto menu

:azure
echo Azure Functions を開始します...
cd azure_functions
func start
cd ..
pause
goto menu

:end
echo システムを終了します。
exit