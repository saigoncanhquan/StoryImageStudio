@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ==========================================
echo   StoryImageStudio - Tai code tu GitHub
echo ==========================================
echo.

echo Dang tai cap nhat moi nhat (git pull --rebase --autostash)...
git pull --rebase --autostash
if errorlevel 1 goto :error

echo.
echo [OK] Da cap nhat code moi nhat thanh cong!
pause
exit /b 0

:error
echo.
echo [LOI] Qua trinh tai code gap su co (co the bi xung dot). Vui long kiem tra thong bao o tren.
pause
exit /b 1
