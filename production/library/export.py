from pathlib import Path
import json, zipfile, struct, hashlib, base64, shutil, io, collections

root = Path(__file__).resolve().parents[2]
out = root / "renders" / "library"
out.mkdir(parents=True, exist_ok=True)
src = out.parent / "PO-ANOYA.zip"
kit = root / "films" / "PO-ANOYA"
with zipfile.ZipFile(src, "w", zipfile.ZIP_DEFLATED, compresslevel=4) as archive:
    for item in (kit / "FILES.txt").read_text().splitlines():
        archive.write(kit / item, "PO-ANOYA/" + item)
full = src.read_bytes()
z = zipfile.ZipFile(src)
data = z.infolist()


def digest(d):
    return hashlib.sha256(d).hexdigest()


groups = collections.defaultdict(list)
meta = {}


def group(k, title):
    meta[k] = title
    return k


def key_for(f):
    p = f.split("/")
    if p[0] == "01_cast":
        return group("characters", "Character sheets")
    if p[0] == "02_places":
        return group("places", "Day & night backgrounds")
    if p[0] == "03_props":
        return group("props", "Props & vehicles")
    if p[0] == "04_stories" and len(p) > 2:
        k = p[1]
        if k == "L":
            if p[2] == "timing.mp4":
                return group("long-film", "13-minute storyboard MP4")
            if p[2].startswith("board-"):
                return group("long-boards", "Long film · boards")
            return group("long-keys", "Long film · keyframes & script")
        return group(
            k,
            {
                "A01": "Rain in Reverse",
                "A02": "The Empty Back Seat",
                "A03": "Twenty Years on Hold",
                "B01": "A Warm Hollow",
                "B02": "The Moon on the Way Home",
                "B03": "One Wish Left",
                "B04": "Behind the Glass",
            }[k],
        )
    if p[0] == "05_thumbnails":
        return group("covers", "8 thumbnails · JPG, SVG, PNG")
    if p[0] == "06_motion":
        if f.endswith("wide.mp4"):
            return group("wide", "Umbrella · landscape 3D")
        if f.endswith("portrait.mp4"):
            return group("portrait", "Umbrella · portrait 3D")
        return group("motion", "3D models, cake clip & code")
    if p[0] == "07_sources":
        j = (
            sorted(x.filename for x in data if "/07_sources/" in x.filename).index(
                "PO-ANOYA/" + f
            )
            // 5
            + 1
        )
        return group(f"sources-{j}", "Original art sheets · " + str(j))
    return group("guides", "File list, gallery & guides")


central = z.start_dir
for i, x in enumerate(data):
    off = x.header_offset
    finish = data[i + 1].header_offset if i + 1 < len(data) else z.start_dir
    assert full[central : central + 4] == b"PK\x01\x02"
    size = 46 + sum(struct.unpack_from("<HHH", full, central + 28))
    groups[key_for(x.filename[9:])].append(
        (i, off, finish, full[central : central + size])
    )
    central += size
assert len(data) == 248
info = {
    "full": digest(full),
    "total": len(full),
    "packs": [],
    "end": base64.b64encode(full[z.start_dir :]).decode(),
}
chunks = [None] * len(data)
for key, items in groups.items():
    buf = bytearray()
    cd = bytearray()
    parts = []
    for i, a, b, x in items:
        parts.append([i, len(buf), b - a])
        cd += x[:42] + struct.pack("<I", len(buf)) + x[46:]
        buf += full[a:b]
    header = struct.pack(
        "<4s4H2IH", b"PK\x05\x06", 0, 0, len(items), len(items), len(cd), len(buf), 0
    )
    buf += cd + header
    with zipfile.ZipFile(io.BytesIO(buf)) as check:
        assert not check.testzip()
        for f in check.namelist():
            assert check.read(f) == z.read(f)
    name = "PO-" + key + ".zip"
    files = [name] if len(buf) <= 24000000 else [name + ".001", name + ".002"]
    if len(files) == 1:
        (out / name).write_bytes(buf)
    else:
        (out / files[0]).write_bytes(buf[:14000000])
        (out / files[1]).write_bytes(buf[14000000:])
    restored = b"".join((out / f).read_bytes() for f in files)
    for i, a, n in parts:
        chunks[i] = restored[a : a + n]
    info["packs"].append(
        {
            "key": key,
            "title": meta[key],
            "name": name,
            "files": files,
            "size": len(buf),
            "hash": digest(buf),
            "entries": parts,
        }
    )
    print(name, len(items), round(len(buf) / 1e6, 2))
assert b"".join(chunks) + base64.b64decode(info["end"]) == full
for pack in info["packs"]:
    for entry in pack["entries"]:
        entry[0] = data[entry[0]].header_offset
(out / "package.json").write_text(json.dumps(info, separators=(",", ":")))
shutil.copyfile(kit / "05_thumbnails/L-title.jpg", out / "poster.jpg")
template = Path(__file__).with_name("template.html").read_text()
page = (
    template.replace(
        "8b9909daaa618b4e2e17baebcf1ff2128f8462940ff434939bef8c2199546565", info["full"]
    )
    .replace("260.6 MB", f"{len(full) / 1e6:.1f} MB")
    .replace("Private downloads", "Production library")
)
(out / "index.html").write_text(page)
print("Verified", len(data), digest(full))
