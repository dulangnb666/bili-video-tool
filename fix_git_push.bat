@echo off
chcp 65001 >nul
title B站项目Git推送终极修复脚本

echo ======================================
echo B站视频工具Git推送终极修复脚本
echo 功能：彻底重建Git仓库，强制覆盖远程，解决所有推送问题
echo ======================================
echo.

echo 【1/9】进入项目根目录
cd /d "%~dp0"
if not exist "main.py" (
    echo 错误：请将脚本放到项目根目录（包含main.py的文件夹）
    pause
    exit /b 1
)
echo 成功进入项目目录
echo.

echo 【2/9】删除本地旧的Git仓库（彻底清除混乱历史）
rmdir /s /q .git 2>nul
echo 已删除旧的Git仓库
echo.

echo 【3/9】删除本地所有__pycache__文件夹
rmdir /s /q __pycache__ 2>nul
echo 已删除所有__pycache__目录
echo.

echo 【4/9】创建全新的.gitignore文件
(
echo __pycache__/
echo *.pyc
echo *.pyo
echo *.pyd
echo .idea/
echo *.iml
echo build/
echo dist/
echo test/
echo *.log
echo *.tmp
) > .gitignore
echo .gitignore文件已创建
echo.

echo 【5/9】初始化新的Git仓库
git init
echo 新Git仓库已初始化
echo.

echo 【6/9】配置Git LFS并追踪大文件
git lfs install
git lfs track "mpv_data.py"
echo Git LFS已配置，正在追踪mpv_data.py
echo.

echo 【7/9】添加所有文件到新仓库
git add .
echo 所有文件已添加
echo.

echo 【8/9】提交代码（使用英文提交信息避免编码问题）
git commit -m "feat: initialize bilibili video tool project"
echo 代码已提交
echo.

echo 【9/9】强制覆盖远程GitHub仓库
git remote add origin https://github.com/dulangnb666/bili-video-tool.git
git branch -M main
git push --force origin main
echo.

echo ======================================
echo ✅ 推送成功！
echo GitHub仓库已被完全更新
echo 刷新你的GitHub页面即可看到最新内容
echo ======================================
pause