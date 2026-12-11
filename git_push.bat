@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ==========================================
echo   StoryImageStudio - Day code len GitHub
echo ==========================================
echo.

git status --short
echo.

for /f "delims=" %%i in ('git status --porcelain') do set HAS_CHANGES=1
if not defined HAS_CHANGES (
    echo Khong co thay doi nao de commit.
    echo Dang thu push cac commit chua day len remote...
    git push -u origin HEAD
    echo.
    pause
    exit /b %ERRORLEVEL%
)

set /p COMMIT_MSG="Nhap noi dung commit (bo trong de dung mac dinh): "
if "%COMMIT_MSG%"=="" (
    for /f "tokens=1-3 delims=/ " %%a in ("%date%") do set D=%%c-%%b-%%a
    set COMMIT_MSG=Update StoryImageStudio %date% %time:~0,5%
)

echo.
echo [1/3] Dang them file (git add -A)...
git add -A
if errorlevel 1 goto :error

echo [2/3] Dang commit...
git commit -m "%COMMIT_MSG%"
if errorlevel 1 goto :error

echo [3/3] Dang day len GitHub (git push -u origin HEAD)...
git push -u origin HEAD
if errorlevel 1 goto :error

echo.
echo [OK] Da day len GitHub thanh cong!
pause
exit /b 0

:error
echo.
echo [LOI] Qua trinh day code gap su co. Vui long kiem tra thong bao o tren.
pause
exit /b 1
