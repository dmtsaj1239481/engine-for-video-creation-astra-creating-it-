"""Fetch the optional CPU speech weights into a local, ignored folder."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = {
    "kokoro-v1.0.int8.onnx": "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}


def checksum(file):
    digest = hashlib.sha256()
    with file.open("rb") as f:
        while block := f.read(1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


def install(directory: Path):
    directory.mkdir(parents=True, exist_ok=True)
    for name, expected in FILES.items():
        dest = directory / name
        if dest.exists():
            if checksum(dest) != expected:
                raise ValueError(f"Checksum mismatch for existing {dest}. Move the file and retry.")
            print(f"Already verified {dest}")
            continue
        print(f"Downloading {name}...", flush=True)
        with NamedTemporaryFile(dir=directory, delete=False) as f:
            temp = Path(f.name)
        try:
            with urlopen(RELEASE + name, timeout=180) as src, temp.open("wb") as f:
                while block := src.read(1024 * 1024):
                    f.write(block)
            if checksum(temp) != expected:
                raise ValueError(f"Download checksum mismatch for {name}.")
            temp.replace(dest)
            print(f"Verified {dest}")
        finally:
            temp.unlink(missing_ok=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--dir", type=Path, default=Path(".venv/models/kokoro"))
    install(cli.parse_args().dir)
