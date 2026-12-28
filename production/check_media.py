"""Check MP4 decoding, timelines, audio and GLB containers. Run at the repo root."""

import csv, hashlib, json, subprocess as sp, struct
from pathlib import Path


def inspect():
    paths = sorted(
        p
        for folder in ("films", "production", "showcase")
        for p in Path(folder).rglob("*")
        if p.suffix in {".glb", ".mp4"}
    )
    rows = []
    for f in paths:
        data = f.read_bytes()
        h = hashlib.sha256(data).hexdigest()
        if f.suffix == ".glb":
            magic, version, length, chunk, kind = struct.unpack_from("<4sIII4s", data)
            assert (magic, version, length, kind) == (b"glTF", 2, len(data), b"JSON"), f
            assert json.loads(data[20 : 20 + chunk])["meshes"]
            row = [str(f), len(data), h, "GLB 2.0", "", "", "", ""]
        else:
            d = json.loads(
                sp.check_output(
                    [
                        "ffprobe",
                        "-loglevel",
                        "error",
                        "-show_streams",
                        "-of",
                        "json",
                        str(f),
                    ]
                )
            )
            v = next(s for s in d["streams"] if s["codec_type"] == "video")
            a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
            if f.parent == Path("production/edits"):
                assert a and abs(float(a["duration"]) - float(v["duration"])) < 0.055
                assert int(v["nb_frames"]) == (
                    18720 if f.name.startswith("L-") else 1488
                )
            sp.run(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-v",
                    "error",
                    "-xerror",
                    "-threads",
                    "2",
                    "-i",
                    str(f),
                    "-f",
                    "null",
                    "-",
                ],
                check=True,
            )
            row = [
                str(f),
                len(data),
                h,
                v["codec_name"],
                v.get("nb_frames"),
                v["duration"],
                f"{v['width']}x{v['height']}",
                a["codec_name"] if a else "silent",
            ]
        print(f, flush=True)
        rows.append(row)
    return rows


if __name__ == "__main__":
    rows = inspect()
    with open("production/MEDIA.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(
            [
                "file",
                "bytes",
                "sha256",
                "format",
                "frames",
                "duration_s",
                "size",
                "audio",
            ]
        )
        w.writerows(rows)
