set -eu
mkdir -p tmp
test -d book/07_sources || { echo "Run in a scratch copy containing book/"; exit 1; }
cp book/07_sources/*.png .
bash plates.sh
bash make_panels.sh
names=(A01 A02 A03 B01 B02 B04 B03 special)
for i in 0 1 2 3; do
 magick Duet$i.png -crop 2x1@ +repage +adjoin tmp/pair%d.png
 for j in 0 1;do id=${names[$((2*i+j))]}; if [[ $id = special ]]; then d=B03/WISH; else d=$id/OPEN; fi
 magick tmp/pair$j.png -shave 3x2 book/04_stories/$d.png
 done
done
sed -i 's/八歳なのに、九本。/八歳なのに、九つの火。/g' shorts.json
python timeline.py
ffmpeg -v error -y -i book/06_motion/birthday.mp4 -frames:v 1 book/04_stories/B03/COUNT.png
python - <<'PY'
from pathlib import Path
import json,csv
for path in Path('book/04_stories').glob('*/camera.json'):
 d=json.loads(path.read_text());id=path.parent.name
 rows=d['shots']
 for j,r in enumerate(rows):
    if not j or r['beat']==19 and id!='L':r['key']='OPEN.png'
    if id=='B03':
        if j==1:r['key']='COUNT.png'
        if j in (2,3):r['key']='OPEN.png'
        if j in (15,16,17):r['key']='WISH.png'
 path.write_text(json.dumps(d,indent=2,ensure_ascii=False))
 with (path.parent/'cut.csv').open('w',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
 p=path.parent/'SCRIPT.md'
 s=p.read_text().replace('![K01.png](K01.png)','![Opening](OPEN.png)\n\n![K01.png](K01.png)',1)
 if id!='L':s=s.replace('## Loop\n\n![K01.png](K01.png)','## Loop\n\n![Opening](OPEN.png)')
 p.write_text(s)
PY
python proof.py
bash anim.sh
