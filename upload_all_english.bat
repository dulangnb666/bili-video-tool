@echo off
chcp 65001 >nul
title Upload All Files

echo ======================================
echo Upload All Files and Folders
echo ======================================
echo.

cd /d "%~dp0"

echo [1/6] Restore README.md
git checkout HEAD -- README.md
echo README.md restored
echo.

echo [2/6] Delete all fix scripts
del fix_*.bat 2>nul
del upload_all.bat 2>nul
echo Fix scripts deleted
echo.

echo [3/6] Clear Git cache
git rm -r --cached .
echo Git cache cleared
echo.

echo [4/6] Add ALL files and folders
git add .
echo All files added
echo.

echo [5/6] Commit changes
git commit -m "feat: upload all project files and folders"
echo Changes committed
echo.

echo [6/6] Push to GitHub
git push origin main
echo.

echo ======================================
echo Upload completed successfully!
echo Refresh your GitHub page to see all files
echo ======================================
pause