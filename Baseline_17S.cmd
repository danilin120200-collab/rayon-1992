@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
if not defined RAYON_UE_ENGINE set "RAYON_UE_ENGINE=D:\Epic Games\UE_5.9\Engine"
set "UEPY=%RAYON_UE_ENGINE%\Binaries\ThirdParty\Python3\3.13\Win64\python.exe"
set "TOOL=%~dp0Tools17\ui17s\build_live.py"
set "PROJECT=%USERPROFILE%\Documents\Codex\2026-12-20\new-chat-2\lab17\Rayon1992\Rayon1992.uproject"
if not "%~1"=="" set "PROJECT=%~f1"
if exist "%UEPY%" goto useue
where py.exe >nul 2>nul
if errorlevel 1 goto missing
py.exe -3 -I -B -X utf8 "%TOOL%" "%PROJECT%" --profile baseline --action test
goto done
:useue
"%UEPY%" -I -B -X utf8 "%TOOL%" "%PROJECT%" --profile baseline --action test
goto done
:missing
echo Не найден Python. Проверьте путь к UE 5.9 в RAYON_UE_ENGINE.
pause
exit /b 1
:done
set "RESULT=%ERRORLEVEL%"
if "%RESULT%"=="0" echo Проверки завершены. Папка результата указана в строке Output.
if "%RESULT%"=="2" echo Нужна проверка предупреждений или результатов в results.json.
if not "%RESULT%"=="0" if not "%RESULT%"=="2" echo Выполнение остановлено. Причина указана выше.
pause
exit /b %RESULT%
