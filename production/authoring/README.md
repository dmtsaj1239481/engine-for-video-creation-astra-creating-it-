# Illustration and editorial sources

The master art is already in `films/PO-ANOYA/07_sources`. Use these scripts only to rebuild layout and timing cards from the existing drawings. These are different from the dubbed editions in `production/edits`. The 3D prop generators live under `films/PO-ANOYA/06_motion` and `production/crescent.py`.

To experiment without touching the originals, run these commands at repository root with Python 3.11+, Bash, ImageMagick 7, FFmpeg and Noto CJK fonts available.

```bash
scratch=$(mktemp -d)
cp -R production/authoring/. "$scratch/"
cp -R films/PO-ANOYA "$scratch/book"
cd "$scratch"
python -m pip install playwright
python -m playwright install chromium
bash rebuild.sh
```

The script overwrites the scratch copy, including shot lists and thumbnail proofs. Review before copying individual changes back. The packaged manual corrections, cast locks, homepage and checksums remain authoritative. The optional historic site template is preserved for layout reference. Its old ZIP button assumes a local archive alongside the site. For the current downloads use the repository README.
