"""Build the desktop shortcut for KTV Studio.

Uses the bundled ktv_icon.ico in the repo root. Writes launch_ktv.vbs alongside
it and places `KTV Studio.lnk` on the user's Desktop.
"""
from __future__ import annotations

from pathlib import Path
import sys

import win32com.client

PROJECT = Path(__file__).resolve().parent.parent
ICO = PROJECT / "ktv_icon.ico"
LAUNCHER = PROJECT / "launch_ktv.vbs"
APP_PY = PROJECT / "app.py"


def main() -> None:
    if not ICO.exists():
        print(f"[!] icon not found: {ICO}", file=sys.stderr)
        sys.exit(1)
    if not APP_PY.exists():
        print(f"[!] app.py not found: {APP_PY}", file=sys.stderr)
        sys.exit(1)

    vbs = f'''Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "{PROJECT}"
WshShell.Run "pythonw.exe app.py", 0, False
'''
    LAUNCHER.write_text(vbs, encoding="utf-8")
    print(f"[OK] launcher -> {LAUNCHER}")

    desktop = Path.home() / "Desktop"
    if not desktop.exists():
        desktop = Path.home() / "OneDrive" / "Desktop"
    if not desktop.exists():
        desktop.mkdir(parents=True, exist_ok=True)
    shortcut_path = desktop / "KTV Studio.lnk"

    shell = win32com.client.Dispatch("WScript.Shell")
    sc = shell.CreateShortCut(str(shortcut_path))
    sc.TargetPath = "wscript.exe"
    sc.Arguments = f'"{LAUNCHER}"'
    sc.WorkingDirectory = str(PROJECT)
    sc.IconLocation = str(ICO)
    sc.Description = "YouTube → KTV 一鍵轉換"
    sc.save()
    print(f"[OK] shortcut -> {shortcut_path}")


if __name__ == "__main__":
    main()
