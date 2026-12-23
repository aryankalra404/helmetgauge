@echo off
rem Double-click to open HelmetGauge. The first time it sets itself up.
setlocal
cd /d "%~dp0"
set "HG=%USERPROFILE%\.helmetgauge"
if not exist "%HG%" mkdir "%HG%"
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
set "UV_PROJECT_ENVIRONMENT=%HG%\env"
where uv >nul 2>nul && goto ready
echo HelmetGauge needs a free tool called uv (docs.astral.sh/uv).
set /p "A=Install it now? [y/n] "
if /i not "%A%"=="y" exit /b 1
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
:ready
if exist "%HG%\camera" goto go
echo Reading your own pictures and video needs the camera part: about 3 GB to download, once.
set /p "B=Get it now? n = only look around, with the example. [y/n] "
if /i "%B%"=="y" echo yes> "%HG%\camera"
:go
set "EXTRA="
if exist "%HG%\camera" set "EXTRA=--extra vision"
echo Starting. Keep this window open while you use HelmetGauge.
uv run --no-dev %EXTRA% helmetgauge demo %*
if errorlevel 1 pause
