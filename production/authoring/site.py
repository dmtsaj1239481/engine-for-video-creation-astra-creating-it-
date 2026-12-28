from pathlib import Path
import json
root=Path('book')
short=json.loads(Path('shorts.json').read_text())
titles=[['L','The Umbrella That Returned the Rain','雨を返す傘','Twenty years separate a warning from the woman who records it.']]+[a[:4] for a in short]
def link(path,label,download=False):
    return f'<a href="{path}"'+(' download' if download else '')+f'>{label}</a>'
def pics(paths):
    return ''.join(f'<a class="item" href="{p}"><img loading="lazy" src="{p}" alt="{Path(p).stem}"><span>{Path(p).stem.replace("-"," ")}</span></a>' for p in paths)
def row(title,links):
    return f'<div class="nav"><h2>{title}</h2><nav>{links}</nav></div>'
s='''<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>PO ANOYA | Rain stories</title>
<style>
:root{color-scheme:dark;--paper:#fff5e7;--soft:#b9b9ba;--line:#30363b;--amber:#ffbd79;--red:#de4035}*{box-sizing:border-box}body{margin:0 auto;max-width:1300px;padding:0 4% 60px;background:#090e12;color:var(--paper);font:16px/1.55 system-ui,sans-serif}a{color:var(--amber);text-decoration:none}a:hover{color:white;text-decoration:underline}nav,header,.nav{display:flex;align-items:center;flex-wrap:wrap;gap:12px 18px}header{justify-content:space-between;padding:20px 0;border-bottom:1px solid var(--line)}header b{font-size:19px;letter-spacing:3.8px}header b:before{content:"";background:var(--red);display:inline-block;border-radius:50%;height:13px;width:13px;margin-right:11px}nav{font-size:14px}img,video{width:100%;display:block;border-radius:5px}h1,h2,h3,p{margin:0}h1{font:600 clamp(34px,5vw,74px)/1.12 "Noto Serif CJK JP",serif;letter-spacing:-2px;margin:16px 0 10px}h2{font-size:25px;letter-spacing:-.7px;font-weight:600}h3{font-size:19px;letter-spacing:-.3px;margin:8px 0 2px}p{color:var(--soft);margin:8px 0 15px;max-width:73ch}small{color:var(--amber);letter-spacing:1.8px;font-size:11px;font-weight:bold;text-transform:uppercase}section{margin-top:46px}.hero{display:grid;grid-template-columns:1.43fr 1fr;gap:4%;align-items:center;margin:36px 0 42px}.hero img{aspect-ratio:16/10;object-fit:cover}.hero p{font-size:15px}.primary{background:#ef4f42;color:white;border-radius:4px;padding:12px 19px;font-weight:650}.nav{border-top:1px solid var(--line);padding:22px 0 16px;justify-content:space-between}.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:22px 13px}.item span{display:block;margin-top:6px;text-transform:capitalize;color:#e8dfd7;font-size:14px}.grid img{background:#191f22}.chapters{display:grid;grid-template-columns:1fr 1fr;gap:30px 21px}.chapter{border-bottom:1px solid var(--line);padding-bottom:21px;min-width:0}.chapter p{font-size:14px;margin:0 0 12px}.chapter img{aspect-ratio:16/9;object-fit:cover}.chapter nav{font-size:13px;gap:7px 13px}.chapter summary{cursor:pointer;font-size:13px;color:#f6e1c8;padding:12px 0 0}.reel{display:grid;grid-template-columns:.76fr 1.55fr .76fr;gap:15px}.reel video{background:#151b20;height:clamp(220px,30vw,380px);object-fit:contain}.reel a{display:block;font-size:14px;margin-top:7px}.bar{display:flex;gap:8px;overflow-x:auto;padding:15px 0}.bar img{height:170px;width:auto;flex-shrink:0;object-fit:contain;aspect-ratio:auto}.bar a{flex-shrink:0;font-size:12px}footer{border-top:1px solid var(--line);margin-top:30px;padding-top:14px;font-size:14px}#motion p{font-size:14px} .resp{display:none}
@media(max-width:870px){.grid{grid-template-columns:1fr 1fr}.hero{grid-template-columns:1fr;gap:16px}.hero img{aspect-ratio:16/9}.hero p{max-width:none}.chapters{gap:20px}.reel{grid-template-columns:1fr 1fr}.reel div:nth-child(2){grid-column:1/-1;grid-row:2}.reel video{height:auto;max-height:63vh}.chapter h3{font-size:16px}}
@media(max-width:600px){.chapters{grid-template-columns:1fr}section{margin-top:32px}.nav{gap:8px}.hero{margin:20px 0}h2{font-size:21px}header{padding:15px 0}header nav{gap:13px}nav{font-size:13px}.hero nav{gap:13px}}
</style></head><body>
<header><b>PO ANOYA</b><nav><a href="#stories">Stories</a><a href="#cast">Cast</a><a href="#sets">Sets</a><a href="#motion">3D inserts</a><a href="MUSE.md">Muse notes</a></nav></header>
<div class="hero"><a href="04_stories/L/OPEN.png"><img src="04_stories/L/OPEN.png" alt="Hina finds her older face in a raindrop"></a><div><small>Family suspense &nbsp; / &nbsp; Visual production book</small>
<h1 lang="ja">雨を返す傘</h1><h3>The Umbrella That Returned the Rain</h3><p>Sora needs three sounds for a school project. One recording already contains a warning in her mother's voice. Hina hasn't said the words yet.</p><nav><a href="PO-ANOYA.zip" download class="primary" id="pack">Download full kit ↓</a><a href="START.md">Read first</a></nav></div></div>
<section id="motion"><div class="nav"><h2>Rendered 3D inserts</h2><nav><a href="06_motion/red-umbrella.glb" download>Umbrella mesh</a><a href="06_motion/cake.glb" download>Cake mesh</a><a href="06_motion/README.md">Render notes</a></nav></div><div class="reel">'''
for name,desc in [('portrait','Rising umbrella'),('wide','Crossing from above'),('birthday','Eight candles, nine flames')]:
    s+=f'<div><video playsinline controls preload="none" poster="06_motion/{name}.jpg" src="06_motion/{name}.mp4"></video><a href="06_motion/{name}.mp4" download>{desc} ↓</a></div>'
s+='''</div><p>Six seconds apiece. Original prop animation, 24 fps, silent. The kit includes the render code and geometry.</p></section>
<section id="stories"><div class="nav"><h2>One feature story and seven Shorts</h2><nav><a href="04_stories/CAMERA.md">Camera guide</a></nav></div>
<p>Open a timing MP4 for a silent board review with Japanese lines and English camera notes. The same illustration covers several planned beats. Open each separate first frame for the higher-resolution shot proposal.</p><div class="chapters">'''
for id,en,jp,sub in titles:
    d=f'04_stories/{id}'
    p=f'05_thumbnails/{id}'
    s+=f'<article class="chapter" id="{id}"><a href="{d}/timing.mp4"><img loading="lazy" alt="{en}" src="{p}-title.jpg"></a><h3 lang="ja">{jp}</h3><p>{id} &nbsp;·&nbsp; '+('13m 00s' if id=='L' else '62s')+f' &nbsp;·&nbsp; {en}</p><nav>'
    for f,n in [('timing.mp4','Timing MP4'),('OPEN.png','First frame'),('SCRIPT.md','Script'),('ja.srt','SRT'),('cut.csv','Cut list'),('camera.json','Camera JSON')]:
        s+=link(d+'/'+f,n,n in ['Cut list','SRT'])
    s+='</nav><details><summary>Keyframes and cover art</summary><div class="bar">'
    s+=pics([d+'/'+a.name for a in sorted((root/d).glob('K*.png'))])
    s+='</div><nav>'+link(p+'.png','Clean cover')+link(p+'-title.svg','Editable SVG',True)+link(p+'-title.jpg','Title JPG',True)
    for f in sorted((root/d).glob('board-*.png')):s+=link(d+'/'+f.name,'Sheet '+f.stem[6:])
    s+='</nav></details></article>'
s+='</div></section><section id="cast">'+row('The family',link('01_cast/LOCK.md','Color and rig guide'))+'<div class="grid">'+pics(['01_cast/'+a+'.png' for a in ['Hina','Sora','Keiko','Hina54']])+'</div></section>'
s+='<section id="sets">'+row('Day and night plates',link('02_places/MAP.md','Set map'))+'<div class="grid">'+pics(['02_places/'+a+'-'+b+'.png' for a in ['crossing','lane','house','tatami','konbini','school','car','cabin'] for b in ['day','night']])+'</div></section>'
s+='<section>'+row('Prop studies',link('03_props/BUILD.md','Dimensions')+link('03_props/Props0.png','Sheet 1')+link('03_props/Props1.png','Sheet 2'))+'<div class="chapters">'+pics(['03_props/'+a+'.png' for a in ['umbrella','car','bicycle','randoseru','intercom','futon','cake','recorder']])+'</div></section>'
s+='''<footer><nav><a href="MUSE.md">Quality comparison and production workflow</a><a href="START.md">Continuity log</a><a href="FILES.txt">All file names</a></nav><p>Visual development for @POANOYA. Concept art, camera plans and silent storyboards. Character rigging, acted animation, sound and release editing remain with production.</p></footer><script>if(location.protocol==='file:')document.getElementById('pack').style.display='none'</script></body></html>'''
(root/'index.html').write_text(s)
