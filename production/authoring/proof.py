from pathlib import Path
import json,base64,subprocess as sp,html,sys
from playwright.sync_api import sync_playwright
root=Path('book').resolve()
titles={'L':'傘を閉じるな','A01':'渡らないで！','A02':'誰の傘？','A03':'開けるな！','B01':'布団が浮いた','B02':'月が近い！','B03':'消えない火','B04':'触らないで'}
hooks={'L':'雨粒の中に、20年後の私。','A01':'雨が逆さまに。','A02':'後ろは無人。','A03':'明日の私だ。','B01':'布団が呼吸した。','B02':'月が低すぎる。','B03':'８歳なのに、火は９つ。','B04':'鏡のママだけ泣く。'}
def layout(id,row,im,k,total):
    wide=id=='L'; first=k==0 or (not wide and k==total-1)
    heading=hooks[id] if first else row['shot']+' &nbsp; / &nbsp; '+str(row['lens_mm'])+' MM'
    jp=row['line_ja'] if not first else json.loads((root/'04_stories'/id/'camera.json').read_text())['shots'][0]['line_ja']
    action=row['action'] if not first else 'PO ANOYA  •  '+id
    return f'''<!doctype html><html lang="ja"><meta charset="utf-8"><style>
    *{{box-sizing:border-box}}body{{margin:0;background:#080f14;color:#f4f3ec;font-family:"Noto Sans CJK JP",sans-serif}}
    .frame{{width:100vw;height:100vh;display:grid;grid-template-rows:{'84px 498px 90px 42px 6px' if wide else '125px 901px 152px 96px 6px'};overflow:hidden}}
    header,.line,.cue{{display:flex;align-items:center;justify-content:center;text-align:center;padding:0 27px}}
    header{{font-size:{'44' if first else '25'}px;font-weight:bold;letter-spacing:1px;color:{'#ffcf85' if first else '#88b8bf'}}}
    .panel{{background-image:url('{im}');background-size:cover;background-repeat:no-repeat;background-position:50% 46%;border-top:1px solid #344551;border-bottom:1px solid #344551}}
    .line{{font-weight:700;font-size:{'36' if wide else '37'}px;line-height:1.43;text-wrap:balance;line-break:strict;word-break:auto-phrase}}
    .cue{{font-family:Arial,sans-serif;font-size:{'21' if wide else '24'}px;color:#a4b8c0;letter-spacing:.03em;line-height:1.18;text-wrap:balance;align-items:flex-start}}
    .bar{{background:#df4033;width:{(1 if first else k+1)/total*100:.3f}%}}
    </style><div class="frame"><header>{heading}</header><div class="panel"></div><div class="line">{jp}</div><div class="cue">{action}</div><div class="bar"></div></div>'''
with sync_playwright() as pl:
    browser=pl.chromium.launch()
    page=browser.new_page(viewport={'width':1280,'height':720})
    for i,(id,title) in enumerate(titles.items()):
        p=root/'05_thumbnails'
        raw=base64.b64encode((p/(id+'.png')).read_bytes()).decode()
        px=109 if len(title)>=6 else 118 if len(title)==5 else 130
        y=128 if id not in ('B01','B02','L') else 665
        svg=f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1280" height="720" viewBox="0 0 1280 720">
<image width="1280" height="720" preserveAspectRatio="xMidYMid slice" xlink:href="data:image/png;base64,{raw}"/>
<g font-family="Noto Sans CJK JP, Yu Gothic, sans-serif" font-size="{px}" font-weight="900" stroke-linejoin="round" letter-spacing="-6">
<text x="29" y="{y+8}" fill="#671610" stroke="#150d12" stroke-width="21">{title}</text>
<text x="29" y="{y}" fill="#fff6df" stroke="#150d12" stroke-width="13" paint-order="stroke">{title}</text>
</g></svg>'''
        f=p/(id+'-title.svg');f.write_text(svg)
        page.set_content("<style>body{margin:0}</style>"+svg); page.evaluate('document.fonts.ready')
        page.screenshot(path=str(p/(id+'-title.jpg')),type="jpeg",quality=96)
    if len(sys.argv)==1:
        for id in [*titles.keys()][1:]+['L']:
            p=root/'04_stories'/id
            shots=json.loads((p/'camera.json').read_text())['shots']
            w,h=(1280,720) if id=='L' else (720,1280)
            page.set_viewport_size({'width':w,'height':h})
            folder=Path('tmp')/id;folder.mkdir(exist_ok=True)
            seq=[]
            for k,row in enumerate(shots):
                im='data:image/png;base64,'+base64.b64encode((p/row['key']).read_bytes()).decode()
                f=folder/f"s{k:03d}.jpg"
                scene=folder/'frame.html';scene.write_text(layout(id,row,im,k,len(shots)))
                page.set_content(scene.read_text());page.evaluate('document.fonts.ready')
                page.screenshot(path=str(f),type="jpeg",quality=94)
                seq.extend(["file "+f.name,'option framerate 24',f"duration {(row['frame_out']-row['frame_in'])/24:.7f}"])
            seq+=['file '+f.name,'option framerate 24']
            (folder/'frames.txt').write_text('\n'.join(seq)+'\n')
            print(id,flush=True)
    browser.close()
