# KTV Studio 🎤 v1.0.0

只要貼上 YouTube 網址，就能轉成具備「導唱／伴唱」雙音軌切換功能的 KTV 專用 MKV 檔。

## 四大功能

1. **YouTube 一鍵轉 KTV MKV** — 自動下載 1080P 影片，AI 分離人聲與伴奏，合成雙音軌 MKV。
2. **高品質 YouTube 下載** — MP3 (最高 320 kbps) 或 MP4 (最高 4K)。
3. **本地影片批次轉 KTV** — 支援多檔案、資料夾匯入。
4. **音檔批量分離** — MP3 / WAV / FLAC 批次處理。

## 安裝

需要 **Python 3.10+** 與 **FFmpeg**（請先安裝並加入 PATH）：
- Windows: `winget install ffmpeg` 或下載 https://ffmpeg.org/download.html
- 確認：`ffmpeg -version`

安裝 Python 套件：

```bash
pip install -r requirements.txt
```

> 第一次執行 AI 人聲分離時，Demucs 會自動下載模型（~80 MB），請保持網路暢通。
> 若有 NVIDIA GPU，建議改安裝 CUDA 版的 PyTorch（https://pytorch.org/get-started/locally/）以大幅加速。

## 啟動

```bash
python app.py
```

四個分頁分別對應四大功能。輸出檔預設存至 `~/Videos/KTV_Output/`。

## 雙音軌 MKV 在播放器中切換

- **VLC / PotPlayer / KMPlayer / MPV** 等：右鍵 → 音訊 → 音軌 → 切換「導唱 Guide Vocal」或「伴唱 Instrumental」。
- 多數 KTV 點歌機 / 智慧電視支援多音軌切換按鈕。

## 專案結構

```
app.py                  # Tkinter GUI 入口
core/
  utils.py              # ffmpeg / 共用工具
  downloader.py         # yt-dlp 下載
  separator.py          # Demucs 人聲分離
  ktv.py                # KTV MKV 合成
  batch_separate.py     # 批次音軌分離
requirements.txt
```
