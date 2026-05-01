---
name: ktv-studio
description: 安裝、啟動或使用 KTV Studio 桌面軟體（YouTube → KTV / MP3 一鍵轉換工具）。當使用者說「安裝 KTV Studio」「裝這個 KTV 軟體」「YouTube 轉 KTV」「YouTube 轉 MP3 含封面」「人聲分離」「伴唱版本」時觸發。
version: 1.0.0
---

# KTV Studio Skill (v1.0.0)

KTV Studio 是 Windows 桌面 GUI 應用，可：
1. YouTube → KTV 雙音軌 MKV（伴唱預設、導唱可切換）
2. YouTube → 高品質 MP3 (96–320 kbps，自動 ID3 + 真實專輯封面 + 重新命名)
3. YouTube → 高品質 MP4
4. 本地影片批次轉 KTV
5. 音檔批量人聲/伴奏分離

GitHub：https://github.com/kennysu719/ktv-studio

## 何時使用此 skill

當使用者：
- 要「**安裝**」KTV Studio／這個 KTV 軟體
- 要「**啟動**」KTV Studio
- 詢問如何使用、如何切換音軌、出錯怎麼辦
- 想把 YouTube 轉 KTV / MP3 / MP4
- 想做人聲分離

## 一鍵安裝（Windows）

當使用者要求安裝時，請在 PowerShell 執行：

```powershell
irm https://raw.githubusercontent.com/kennysu719/ktv-studio/main/install.ps1 | iex
```

腳本會自動：
1. 用 winget 安裝缺少的 Python / FFmpeg / Git
2. `git clone` 到 `~/Claude/ktv-studio/`
3. `pip install -r requirements.txt`
4. 建立桌面捷徑（金色麥克風圖示）
5. 把這份 SKILL.md 複製到 `~/.claude/skills/ktv-studio/`

可選參數：
- `-InstallDir <path>`：指定安裝路徑
- `-NoShortcut`：不建立桌面捷徑
- `-NoSkill`：不安裝 Claude Code Skill

## 啟動

- 雙擊桌面 **KTV Studio** 圖示，或
- `python ~/Claude/ktv-studio/app.py`

## 預設輸出資料夾

```
D:\Kenny\Videos\KTV_Output\
├── KTV\         ← KTV MKV
├── MP3\         ← MP3 (含 ID3 + 專輯封面)
├── MP4\         ← MP4
└── Separated\   ← 人聲/伴奏分離結果
```

可在 GUI 頂端「⚙️ 變更…」修改，會持久化到 `settings.json`。

## 雙音軌 MKV 切換

預設第 1 軌 = **伴唱（去人聲）**，第 2 軌 = 導唱（原音）。
- VLC：選單 → 音訊 → 音軌
- PotPlayer：右鍵 → 聲音 → 選擇音軌
- KMPlayer：快捷鍵 `L`，或右鍵 → 聲音 → 選取音訊串流
- MPV：按 `#`

## 故障排除

| 症狀 | 解法 |
|---|---|
| `找不到 ffmpeg` | `winget install Gyan.FFmpeg`，重開終端 |
| `No module named yt_dlp` | `pip install -r requirements.txt` |
| 切到第 2 軌仍有人聲 | 確認音軌索引；少數歌曲分離不乾淨可改 `htdemucs_ft` 模型 |
| 找不到專輯封面 | 非 iTunes 收錄歌曲會保留 YouTube 縮圖 |

## 變更歷史

請見 GitHub repo 的 [CHANGELOG.md](https://github.com/kennysu719/ktv-studio/blob/main/CHANGELOG.md)。

當前版本：**1.0.0**（2026-05-01）
