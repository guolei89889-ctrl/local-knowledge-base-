@echo off
chcp 65001 >nul
echo ========================================
echo  本地知识库文档处理工具
echo ========================================
echo.
echo 请选择操作:
echo.
echo 1. 一键处理文件夹 (推荐)
echo 2. 仅转换DOCX为MD
echo 3. 视频/音频归档
echo 4. 实时监控模式
echo 5. 手动扫描模式
echo 6. 查看使用说明
echo.
set /p choice=请输入选项 (1-6):

if "%choice%"=="1" goto process_folder
if "%choice%"=="2" goto convert_md
if "%choice%"=="3" goto archive_video
if "%choice%"=="4" goto daemon_mode
if "%choice%"=="5" goto manual_mode
if "%choice%"=="6" goto readme

echo 无效选项
goto end

:process_folder
echo.
set /p folder_path=请输入文件夹路径:
python tools\auto_process_folder.py "%folder_path%"
pause
goto end

:convert_md
echo.
python tools\convert_all_to_md.py
pause
goto end

:archive_video
echo.
python tools\archive_video.py
pause
goto end

:daemon_mode
echo.
set /p folder_path=请输入监控文件夹路径:
python tools\auto_processor_daemon.py "%folder_path%"
pause
goto end

:manual_mode
echo.
set /p folder_path=请输入扫描文件夹路径:
python tools\auto_processor.py "%folder_path%"
pause
goto end

:readme
notepad SKILL.md
goto end

:end
echo.
echo 操作完成
echo ========================================
