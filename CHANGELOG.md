# Changelog

All notable changes to **KTV Studio** are documented here.
Versioning follows [Semantic Versioning](https://semver.org/).

## [1.1.0] - 2026-05-01

### 新增
- 🚀 **一鍵安裝腳本** [install.ps1](./install.ps1)：自動安裝 Python / FFmpeg / Git、clone repo、pip install、建立桌面捷徑、安裝 Claude Code Skill
- 📦 **Claude Code Skill** [skill/SKILL.md](./skill/SKILL.md)：可在 Claude Code 中用自然語言觸發安裝與使用
- 🔁 安裝腳本支援 `-InstallDir / -NoShortcut / -NoSkill` 參數
- 🎨 ICON 與 `scripts/make_shortcut.py` 一併放入 repo，安裝即附帶桌面圖示

## [1.0.0] - 2026-05-01

### 新增
- 🎤 **YouTube → KTV MKV**：貼網址自動下載 1080P 影片，AI 分離人聲，產出雙音軌 MKV
  - 預設音軌 = **伴唱（去人聲）**，第二音軌 = 導唱（原音）
  - 電視/車載/KTV 點歌機可直接播放，不需手動切軌
- 🎵 **YouTube → MP3**：第一頁直接切換 MP3 模式，96/128/160/192/256/320 kbps 任選
- 📥 **YouTube 高品質下載**：MP3 / MP4 (720p–4K)
- 🎬 **本地影片批次轉 KTV**：多檔案、整資料夾匯入
- 🎚️ **音檔批量分離**：MP3 / WAV / FLAC 雙軌輸出
- ⚙️ **預設輸出資料夾**：可在頂端工具列變更，存於 `settings.json`
- 📁 **自動分流子資料夾**：`KTV/` `MP3/` `MP4/` `Separated/`
- 🏷️ **MP3 ID3 標籤自動寫入**：標題、演出者、專輯、年份
- 🖼️ **iTunes Search API 自動換上真實專輯封面**（1000×1000 高解析度）
- 📛 **檔案自動重新命名**為 `歌手 - 歌名.mp3`
- 🖥️ 桌面圖示 + VBS 啟動器（無黑色命令列視窗）

### 技術細節
- AI 模型：Demucs `htdemucs`（two-stems vocals）
- 下載引擎：yt-dlp + FFmpeg
- GUI：Python tkinter
- 標籤：mutagen
- 封面 API：iTunes Search（免授權、免金鑰）
