# KTV Studio 一鍵安裝腳本 (Windows PowerShell)
#
# 使用方式：
#   irm https://raw.githubusercontent.com/kennysu719/ktv-studio/main/install.ps1 | iex
#
# 或下載後執行：
#   powershell -ExecutionPolicy Bypass -File install.ps1

param(
    [string]$InstallDir = "$HOME\Claude\ktv-studio",
    [string]$RepoUrl    = "https://github.com/kennysu719/ktv-studio.git",
    [switch]$NoShortcut,
    [switch]$NoSkill
)

$ErrorActionPreference = "Stop"

function Step($msg)  { Write-Host "`n==> $msg" -ForegroundColor Cyan }
function Ok($msg)    { Write-Host "  [OK] $msg" -ForegroundColor Green }
function Warn($msg)  { Write-Host "  [!] $msg" -ForegroundColor Yellow }
function Fail($msg)  { Write-Host "  [X] $msg" -ForegroundColor Red; exit 1 }

function Have($cmd)  { return [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }

function Refresh-Path {
    $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" +
                [System.Environment]::GetEnvironmentVariable("Path","User")
}

Write-Host "🎤 KTV Studio Installer" -ForegroundColor Magenta

# ── 1. 檢查 / 安裝 Python ───────────────────────────────
Step "檢查 Python"
if (-not (Have python)) {
    Warn "找不到 python，嘗試用 winget 安裝 Python 3.12..."
    if (-not (Have winget)) { Fail "winget 不可用，請先手動安裝 Python 3.10+ (https://www.python.org/downloads/)" }
    winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements
    Refresh-Path
}
$pyver = (python --version) 2>&1
Ok "Python: $pyver"

# ── 2. 檢查 / 安裝 ffmpeg ───────────────────────────────
Step "檢查 FFmpeg"
if (-not (Have ffmpeg)) {
    Warn "找不到 ffmpeg，嘗試用 winget 安裝..."
    if (-not (Have winget)) { Fail "winget 不可用，請先手動安裝 FFmpeg (https://ffmpeg.org/download.html)" }
    winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements
    Refresh-Path
}
$ffver = (ffmpeg -version 2>&1 | Select-Object -First 1)
Ok "FFmpeg: $ffver"

# ── 3. 檢查 / 安裝 git ──────────────────────────────────
Step "檢查 git"
if (-not (Have git)) {
    Warn "找不到 git，嘗試用 winget 安裝..."
    if (-not (Have winget)) { Fail "winget 不可用，請先手動安裝 Git" }
    winget install --id Git.Git -e --accept-source-agreements --accept-package-agreements
    Refresh-Path
}
Ok "git: $((git --version))"

# ── 4. clone / pull repo ────────────────────────────────
Step "下載 KTV Studio 原始碼"
if (Test-Path $InstallDir) {
    Warn "$InstallDir 已存在，執行 git pull 更新"
    Push-Location $InstallDir
    git pull --ff-only
    Pop-Location
} else {
    git clone $RepoUrl $InstallDir
}
Ok "已部署於 $InstallDir"

# ── 5. 安裝 Python 套件 ─────────────────────────────────
Step "安裝 Python 套件 (yt-dlp / demucs / torch / mutagen ...)"
Push-Location $InstallDir
python -m pip install --upgrade pip --quiet
python -m pip install -r requirements.txt
python -m pip install Pillow pywin32 --quiet
Pop-Location
Ok "套件安裝完成"

# ── 6. 桌面捷徑 ─────────────────────────────────────────
if (-not $NoShortcut) {
    Step "建立桌面捷徑"
    Push-Location $InstallDir
    python scripts\make_shortcut.py
    Pop-Location
    Ok "桌面圖示已建立 (KTV Studio.lnk)"
}

# ── 7. 安裝 Claude Code Skill (可選) ────────────────────
if (-not $NoSkill) {
    Step "安裝 Claude Code Skill"
    $skillSrc = Join-Path $InstallDir "skill\SKILL.md"
    $skillDst = Join-Path $HOME ".claude\skills\ktv-studio"
    if (Test-Path $skillSrc) {
        New-Item -ItemType Directory -Force $skillDst | Out-Null
        Copy-Item $skillSrc (Join-Path $skillDst "SKILL.md") -Force
        Ok "Skill 安裝至 $skillDst"
    } else {
        Warn "找不到 $skillSrc，略過 Skill 安裝"
    }
}

Write-Host ""
Write-Host "🎉 安裝完成！" -ForegroundColor Green
Write-Host "  專案位置 : $InstallDir"
Write-Host "  桌面圖示 : KTV Studio (雙擊即可啟動)"
Write-Host "  指令啟動 : python `"$InstallDir\app.py`""
Write-Host ""
