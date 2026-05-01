"""KTV Studio — Tkinter GUI with four tabs.

Run:   python app.py
"""
from __future__ import annotations

import queue
import sys
import threading
import tkinter as tk
import traceback
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from core import batch_separate, config, downloader, ktv
from core.utils import iter_media_files


APP_TITLE = "KTV Studio — YouTube → KTV 一鍵轉換"


class LogPanel(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.text = tk.Text(self, height=14, wrap="word", state="disabled",
                            bg="#111", fg="#eee", insertbackground="#eee")
        sb = ttk.Scrollbar(self, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=sb.set)
        self.text.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def log(self, msg: str) -> None:
        self.text.configure(state="normal")
        self.text.insert("end", msg + "\n")
        self.text.see("end")
        self.text.configure(state="disabled")

    def clear(self) -> None:
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.configure(state="disabled")


class WorkerMixin:
    """Run a job in a thread; relay log lines back via a queue to the GUI."""
    def __init__(self):
        self._q: queue.Queue[tuple[str, str]] = queue.Queue()
        self._busy = False

    def _pump(self, log_panel: LogPanel, on_done):
        try:
            while True:
                kind, payload = self._q.get_nowait()
                if kind == "log":
                    log_panel.log(payload)
                elif kind == "done":
                    self._busy = False
                    on_done(payload)
                    return
        except queue.Empty:
            pass
        self.after(80, lambda: self._pump(log_panel, on_done))  # type: ignore[attr-defined]

    def run_job(self, fn, log_panel: LogPanel, on_done):
        if self._busy:
            messagebox.showwarning("處理中", "目前已有任務在執行，請稍候。")
            return
        self._busy = True
        log_panel.clear()

        def _log(line: str) -> None:
            self._q.put(("log", line))

        def _target():
            try:
                fn(_log)
                self._q.put(("done", "ok"))
            except Exception as e:
                _log("錯誤：" + str(e))
                _log(traceback.format_exc())
                self._q.put(("done", "error"))

        threading.Thread(target=_target, daemon=True).start()
        self._pump(log_panel, on_done)


class FolderPicker(ttk.Frame):
    def __init__(self, master, label: str, default: str):
        super().__init__(master)
        ttk.Label(self, text=label).pack(side="left")
        self.var = tk.StringVar(value=default)
        ttk.Entry(self, textvariable=self.var, width=60).pack(side="left", padx=4, fill="x", expand=True)
        ttk.Button(self, text="選擇…", command=self._pick).pack(side="left")

    def _pick(self):
        d = filedialog.askdirectory(initialdir=self.var.get() or str(Path.home()))
        if d:
            self.var.set(d)

    def get(self) -> str:
        return self.var.get()


class TabKTV(ttk.Frame, WorkerMixin):
    def __init__(self, master):
        ttk.Frame.__init__(self, master)
        WorkerMixin.__init__(self)
        ttk.Label(self, text="貼上 YouTube 網址，自動轉成 KTV MKV（去人聲）或 MP3 音樂檔。",
                  font=("", 10, "bold")).pack(anchor="w", padx=8, pady=(8, 4))

        row = ttk.Frame(self); row.pack(fill="x", padx=8, pady=4)
        ttk.Label(row, text="YouTube 網址：").pack(side="left")
        self.url = tk.StringVar()
        ttk.Entry(row, textvariable=self.url).pack(side="left", fill="x", expand=True, padx=4)

        mode = ttk.Frame(self); mode.pack(fill="x", padx=8, pady=4)
        ttk.Label(mode, text="輸出類型：").pack(side="left")
        self.mode = tk.StringVar(value="ktv")
        ttk.Radiobutton(mode, text="🎤 KTV MKV（去人聲、雙音軌）",
                        variable=self.mode, value="ktv",
                        command=self._refresh).pack(side="left", padx=4)
        ttk.Radiobutton(mode, text="🎵 MP3 純音樂",
                        variable=self.mode, value="mp3",
                        command=self._refresh).pack(side="left", padx=4)

        opts = ttk.Frame(self); opts.pack(fill="x", padx=8, pady=4)
        self.height_label = ttk.Label(opts, text="畫質上限：")
        self.height_label.pack(side="left")
        self.height = tk.StringVar(value="1080")
        self.height_box = ttk.Combobox(opts, textvariable=self.height,
                                       values=["720", "1080", "1440", "2160"],
                                       width=6, state="readonly")
        self.height_box.pack(side="left")

        ttk.Label(opts, text="    MP3 位元率：").pack(side="left")
        self.br = tk.StringVar(value="320")
        self.br_box = ttk.Combobox(opts, textvariable=self.br,
                                   values=["96", "128", "160", "192", "256", "320"],
                                   width=6, state="readonly")
        self.br_box.pack(side="left")

        ttk.Label(self, text="輸出至：使用全域預設資料夾下的 /KTV 或 /MP3 子資料夾（可在右上「設定」修改）。",
                  foreground="#666").pack(anchor="w", padx=8, pady=(0, 4))

        self.btn = ttk.Button(self, text="🎤 開始轉成 KTV MKV", command=self._go)
        self.btn.pack(padx=8, pady=6, anchor="e")

        self.log_panel = LogPanel(self)
        self.log_panel.pack(fill="both", expand=True, padx=8, pady=8)

    def _refresh(self):
        if self.mode.get() == "mp3":
            self.height_box.configure(state="disabled")
            self.br_box.configure(state="readonly")
            self.btn.configure(text="🎵 開始下載 MP3")
        else:
            self.height_box.configure(state="readonly")
            self.br_box.configure(state="disabled")
            self.btn.configure(text="🎤 開始轉成 KTV MKV")

    def _go(self):
        url = self.url.get().strip()
        if not url:
            messagebox.showwarning("提醒", "請先輸入 YouTube 網址")
            return
        mode = self.mode.get()
        try:
            height = int(self.height.get())
        except ValueError:
            height = 1080
        try:
            br = int(self.br.get())
        except ValueError:
            br = 320

        def job(log):
            if mode == "mp3":
                out_dir = config.sub("MP3")
                log(f"輸出資料夾：{out_dir}")
                downloader.download_audio(url, out_dir, fmt="mp3",
                                          bitrate_kbps=br, log=log)
            else:
                out_dir = config.sub("KTV")
                log(f"輸出資料夾：{out_dir}")
                ktv.youtube_to_ktv(url, out_dir, max_height=height, log=log)

        self.btn.configure(state="disabled")
        self.run_job(job, self.log_panel,
                     lambda _r: (self.btn.configure(state="normal"), self._refresh()))


class TabDownload(ttk.Frame, WorkerMixin):
    def __init__(self, master):
        ttk.Frame.__init__(self, master)
        WorkerMixin.__init__(self)

        ttk.Label(self, text="高品質 YouTube 下載（MP3 / MP4，預設 320kbps）",
                  font=("", 10, "bold")).pack(anchor="w", padx=8, pady=(8, 4))

        row = ttk.Frame(self); row.pack(fill="x", padx=8, pady=4)
        ttk.Label(row, text="YouTube 網址：").pack(side="left")
        self.url = tk.StringVar()
        ttk.Entry(row, textvariable=self.url).pack(side="left", fill="x", expand=True, padx=4)

        opts = ttk.Frame(self); opts.pack(fill="x", padx=8, pady=4)
        ttk.Label(opts, text="格式：").pack(side="left")
        self.fmt = tk.StringVar(value="MP3")
        ttk.Combobox(opts, textvariable=self.fmt, values=["MP3", "MP4"],
                     width=6, state="readonly").pack(side="left")
        ttk.Label(opts, text="    MP3 位元率：").pack(side="left")
        self.br = tk.StringVar(value="320")
        ttk.Combobox(opts, textvariable=self.br, values=["128", "192", "256", "320"],
                     width=6, state="readonly").pack(side="left")
        ttk.Label(opts, text="    MP4 畫質：").pack(side="left")
        self.height = tk.StringVar(value="1080")
        ttk.Combobox(opts, textvariable=self.height, values=["720", "1080", "1440", "2160"],
                     width=6, state="readonly").pack(side="left")

        ttk.Label(self, text="輸出至：使用全域預設資料夾下的 /MP3 或 /MP4 子資料夾。",
                  foreground="#666").pack(anchor="w", padx=8, pady=(0, 4))

        self.btn = ttk.Button(self, text="⬇️ 開始下載", command=self._go)
        self.btn.pack(padx=8, pady=6, anchor="e")

        self.log_panel = LogPanel(self)
        self.log_panel.pack(fill="both", expand=True, padx=8, pady=8)

    def _go(self):
        url = self.url.get().strip()
        if not url:
            messagebox.showwarning("提醒", "請先輸入 YouTube 網址")
            return
        fmt = self.fmt.get().lower()
        try:
            br = int(self.br.get())
        except ValueError:
            br = 320
        try:
            h = int(self.height.get())
        except ValueError:
            h = 1080

        def job(log):
            if fmt == "mp3":
                out_dir = config.sub("MP3")
                log(f"輸出資料夾：{out_dir}")
                downloader.download_audio(url, out_dir, fmt="mp3", bitrate_kbps=br, log=log)
            else:
                out_dir = config.sub("MP4")
                log(f"輸出資料夾：{out_dir}")
                downloader.download_video(url, out_dir, max_height=h, log=log)

        self.btn.configure(state="disabled")
        self.run_job(job, self.log_panel, lambda _r: self.btn.configure(state="normal"))


class FileListPicker(ttk.Frame):
    def __init__(self, master, audio_only: bool = False):
        super().__init__(master)
        self.audio_only = audio_only
        self.listbox = tk.Listbox(self, selectmode="extended", height=8)
        sb = ttk.Scrollbar(self, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=sb.set)
        self.listbox.grid(row=0, column=0, sticky="nsew")
        sb.grid(row=0, column=1, sticky="ns")
        btns = ttk.Frame(self); btns.grid(row=1, column=0, columnspan=2, sticky="ew", pady=4)
        ttk.Button(btns, text="加入檔案…", command=self._add_files).pack(side="left", padx=2)
        ttk.Button(btns, text="加入資料夾…", command=self._add_dir).pack(side="left", padx=2)
        ttk.Button(btns, text="移除選取", command=self._remove).pack(side="left", padx=2)
        ttk.Button(btns, text="清空", command=self._clear).pack(side="left", padx=2)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

    def _add_files(self):
        if self.audio_only:
            ft = [("音訊", "*.mp3 *.wav *.flac *.m4a *.aac *.ogg *.wma *.opus"),
                  ("所有檔案", "*.*")]
        else:
            ft = [("媒體", "*.mp4 *.mkv *.mov *.avi *.webm *.flv *.wmv *.mp3 *.wav *.flac *.m4a"),
                  ("所有檔案", "*.*")]
        files = filedialog.askopenfilenames(filetypes=ft)
        for f in files:
            self.listbox.insert("end", f)

    def _add_dir(self):
        d = filedialog.askdirectory()
        if not d:
            return
        for f in iter_media_files([d], audio_only=self.audio_only):
            self.listbox.insert("end", str(f))

    def _remove(self):
        for i in reversed(self.listbox.curselection()):
            self.listbox.delete(i)

    def _clear(self):
        self.listbox.delete(0, "end")

    def items(self) -> list[str]:
        return list(self.listbox.get(0, "end"))


class TabLocalKTV(ttk.Frame, WorkerMixin):
    def __init__(self, master):
        ttk.Frame.__init__(self, master)
        WorkerMixin.__init__(self)
        ttk.Label(self, text="本地影片批次轉 KTV：可加入多個檔案或整個資料夾。",
                  font=("", 10, "bold")).pack(anchor="w", padx=8, pady=(8, 4))

        self.picker = FileListPicker(self, audio_only=False)
        self.picker.pack(fill="both", expand=True, padx=8, pady=4)

        ttk.Label(self, text="輸出至：預設資料夾下的 /KTV 子資料夾。",
                  foreground="#666").pack(anchor="w", padx=8, pady=(0, 4))

        self.btn = ttk.Button(self, text="🎬 批次轉成 KTV MKV", command=self._go)
        self.btn.pack(padx=8, pady=6, anchor="e")

        self.log_panel = LogPanel(self)
        self.log_panel.pack(fill="both", expand=True, padx=8, pady=8)

    def _go(self):
        items = self.picker.items()
        if not items:
            messagebox.showwarning("提醒", "請先加入要轉檔的影片或音訊。")
            return
        out_dir = config.sub("KTV")

        def job(log):
            log(f"輸出資料夾：{out_dir}")
            total = len(items)
            for idx, m in enumerate(items, 1):
                log(f"\n=== ({idx}/{total}) {m} ===")
                try:
                    ktv.local_to_ktv(m, out_dir, log=log)
                except Exception as e:
                    log(f"略過：{m} — {e}")

        self.btn.configure(state="disabled")
        self.run_job(job, self.log_panel, lambda _r: self.btn.configure(state="normal"))


class TabSeparate(ttk.Frame, WorkerMixin):
    def __init__(self, master):
        ttk.Frame.__init__(self, master)
        WorkerMixin.__init__(self)
        ttk.Label(self, text="專業級音檔批量分離（人聲 / 伴奏）— 支援 MP3、WAV、FLAC。",
                  font=("", 10, "bold")).pack(anchor="w", padx=8, pady=(8, 4))

        self.picker = FileListPicker(self, audio_only=True)
        self.picker.pack(fill="both", expand=True, padx=8, pady=4)

        opts = ttk.Frame(self); opts.pack(fill="x", padx=8, pady=4)
        ttk.Label(opts, text="輸出格式：").pack(side="left")
        self.fmt = tk.StringVar(value="MP3")
        ttk.Combobox(opts, textvariable=self.fmt, values=["MP3", "WAV", "FLAC"],
                     width=8, state="readonly").pack(side="left")

        ttk.Label(self, text="輸出至：預設資料夾下的 /Separated 子資料夾。",
                  foreground="#666").pack(anchor="w", padx=8, pady=(0, 4))

        self.btn = ttk.Button(self, text="🎚️ 開始批次分離", command=self._go)
        self.btn.pack(padx=8, pady=6, anchor="e")

        self.log_panel = LogPanel(self)
        self.log_panel.pack(fill="both", expand=True, padx=8, pady=8)

    def _go(self):
        items = self.picker.items()
        if not items:
            messagebox.showwarning("提醒", "請先加入要分離的音訊檔。")
            return
        out_dir = config.sub("Separated")
        fmt = self.fmt.get().lower()

        def job(log):
            log(f"輸出資料夾：{out_dir}")
            total = len(items)
            for idx, m in enumerate(items, 1):
                log(f"\n=== ({idx}/{total}) {m} ===")
                try:
                    batch_separate.separate_one(m, out_dir, fmt=fmt, log=log)
                except Exception as e:
                    log(f"略過：{m} — {e}")

        self.btn.configure(state="disabled")
        self.run_job(job, self.log_panel, lambda _r: self.btn.configure(state="normal"))


def main():
    root = tk.Tk()
    root.title(APP_TITLE)
    root.geometry("960x720")
    try:
        style = ttk.Style()
        if "vista" in style.theme_names():
            style.theme_use("vista")
    except Exception:
        pass

    out_var = tk.StringVar(value=config.get_default_out())
    status = ttk.Label(root, text=f"預設輸出：{out_var.get()}",
                       anchor="w", relief="sunken")

    top = ttk.Frame(root); top.pack(fill="x")

    def _change_out():
        d = filedialog.askdirectory(initialdir=out_var.get(),
                                    title="選擇預設輸出資料夾")
        if d:
            config.set_default_out(d)
            out_var.set(d)
            status.configure(text=f"預設輸出：{d}")

    def _open_out():
        import os, subprocess
        d = config.get_default_out()
        Path(d).mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(d)
        else:
            subprocess.Popen(["xdg-open", d])

    ttk.Label(top, text="預設輸出：").pack(side="left", padx=(8, 2), pady=4)
    ttk.Label(top, textvariable=out_var, foreground="#06c").pack(side="left")
    ttk.Button(top, text="📁 開啟", command=_open_out).pack(side="right", padx=2, pady=2)
    ttk.Button(top, text="⚙️ 變更…", command=_change_out).pack(side="right", padx=2, pady=2)

    nb = ttk.Notebook(root)
    nb.pack(fill="both", expand=True)
    nb.add(TabKTV(nb), text="① YouTube → KTV / MP3")
    nb.add(TabDownload(nb), text="② YouTube 高品質下載")
    nb.add(TabLocalKTV(nb), text="③ 本地影片批次轉 KTV")
    nb.add(TabSeparate(nb), text="④ 音檔批量分離")

    status.pack(side="bottom", fill="x")

    root.mainloop()


if __name__ == "__main__":
    main()
