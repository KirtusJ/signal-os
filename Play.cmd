@echo off
setlocal
cd /d "%~dp0"
if not defined QEMU set "QEMU=qemu-system-x86_64.exe"
if exist "%ProgramFiles%\qemu\qemu-system-x86_64.exe" set "QEMU=%ProgramFiles%\qemu\qemu-system-x86_64.exe"
"%QEMU%" -version >nul 2>nul
if errorlevel 1 (
  echo QEMU x86-64 was not found. See README.md for setup.
  pause
  exit /b 1
)
set "OPTS=-accel tcg -smp 1 -m 32 -drive file=out/breakwater.img,format=raw,if=ide -boot c -snapshot -nic none -serial none -no-reboot"
"%QEMU%" -machine pc,pcspk-audiodev=spk -audiodev dsound,id=spk %OPTS%
if errorlevel 1 (
  echo Retrying with default display and no explicit sound device...
  "%QEMU%" -machine pc %OPTS%
  if errorlevel 1 pause
)
