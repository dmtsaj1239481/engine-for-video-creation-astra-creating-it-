"""Bootstrap a private Python environment and launch the local dashboard."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import venv
import webbrowser

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".venv"
PYTHON = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(*args):
    subprocess.run([str(PYTHON), *args], check=True)


def show_studio():
    url = "http://127.0.0.1:8765/"
    for _ in range(80):
        try:
            with urllib.request.urlopen(url, timeout=0.5) as r:
                if b"Astra Studio" in r.read(500):
                    webbrowser.open(url)
                    return
        except OSError:
            pass
        time.sleep(0.25)


def main():
    os.chdir(ROOT)
    if sys.version_info < (3, 10):
        raise SystemExit("Use Python 3.10 or newer. 3.12 is recommended.")
    if not all(shutil.which(app) for app in ["ffmpeg", "ffprobe"]):
        raise SystemExit(
            "Install FFmpeg with ffprobe on PATH, reopen the terminal and try again. See README.md."
        )
    if not PYTHON.exists():
        venv.create(ENV, with_pip=True)
    installed = ENV / ".studio-version"
    if not installed.exists() or installed.stat().st_mtime < (ROOT / "pyproject.toml").stat().st_mtime:
        run("-m", "pip", "install", "-e", ".[audio,kokoro]")
        installed.touch()
    if "--kokoro" in sys.argv:
        run("scripts/get_kokoro.py")
    run("-m", "astra", "doctor")
    if "--check" in sys.argv:
        return
    print("Astra Studio opens at http://127.0.0.1:8765/  -  Ctrl+C stops it", flush=True)
    threading.Thread(target=show_studio, daemon=True).start()
    run("-m", "astra", "studio")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as err:
        sys.exit(err.returncode)
    except KeyboardInterrupt:
        pass
