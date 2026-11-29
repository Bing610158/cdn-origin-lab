@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion

REM ============================================================
REM  CDN 源站定位靶场 - hosts 一键配置脚本（Windows）
REM  作用：把 4 个 lab.example 域名解析到 127.0.0.1，模拟本机 DNS
REM  用法：在本文件上点右键 -> "以管理员身份运行"
REM  回滚：加参数  /remove  ，即  add_hosts.bat /remove
REM ============================================================

set "HOSTS=%SystemRoot%\System32\drivers\etc\hosts"
set "MARKER=# >>> cdn-origin-lab begin >>>"
set "MARKEND=# <<< cdn-origin-lab end <<<"

REM ---- 自检：是否已是管理员，否则自动重新提权 ----
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo [提示] 需要管理员权限，正在申请提权...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -ArgumentList '%*' -Verb RunAs"
    exit /b
)

REM ---- 备份现有 hosts（仅首次备份，避免覆盖回滚点）----
if not exist "%HOSTS%.bak" (
    copy /y "%HOSTS%" "%HOSTS%.bak" >nul
    echo [备份] 已将原 hosts 保存为 hosts.bak
)

if /i "%~1"=="/remove" goto REMOVE

REM ---- 去重：先删除旧的靶场段落，再重新写入 ----
goto ADD

:ADD
echo.
echo [配置] 正在写入靶场域名到 hosts ...

REM 用 PowerShell 做去重 + 追加，避免批处理特殊字符转义问题
powershell -NoProfile -Command ^
  "$h = '%HOSTS%';" ^
  "$lines = if (Test-Path $h) { Get-Content -LiteralPath $h } else { @() };" ^
  "$block = @('%MARKER%','127.0.0.1   lab.example','127.0.0.1   www.lab.example','127.0.0.1   admin.lab.example','127.0.0.1   test.lab.example','%MARKEND%');" ^
  "$keep = $lines | Where-Object { $_ -notmatch 'cdn-origin-lab' };" ^
  "Set-Content -LiteralPath $h -Value ($keep + $block) -Encoding ASCII"

echo [完成] 已写入：
type "%HOSTS%" | findstr /i "lab.example"
echo.
echo 现在可在浏览器或命令行用域名访问本机靶场。
echo 如需撤销，再次运行：  %~nx0 /remove
echo.
pause
exit /b 0

:REMOVE
echo.
echo [回滚] 正在移除靶场域名段落 ...
powershell -NoProfile -Command ^
  "$h = '%HOSTS%';" ^
  "$lines = if (Test-Path $h) { Get-Content -LiteralPath $h } else { @() };" ^
  "$keep = $lines | Where-Object { $_ -notmatch 'cdn-origin-lab' -and $_ -notmatch 'lab\.example' };" ^
  "Set-Content -LiteralPath $h -Value $keep -Encoding ASCII"
echo [完成] 已移除靶场条目（原备份仍保留在 hosts.bak）。
echo.
pause
exit /b 0
