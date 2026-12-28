from pathlib import Path
import csv,json,math
ROOT=Path("book/04_stories")
data=json.load(open("shorts.json"))
def clock(frame):
    ms=round(frame*1000/24)
    seconds,ms=divmod(ms,1000)
    minutes,seconds=divmod(seconds,60)
    return f"{minutes//60:02d}:{minutes%60:02d}:{seconds:02d},{ms:03d}"
def loc(d,yaw,elev):
    a,b=map(math.radians,(yaw,elev))
    return [round(v,4) for v in (d*math.cos(b)*math.sin(a),d*math.sin(b),d*math.cos(b)*math.cos(a))]
# fixed horizontal reference width, fixed vertical gate for a 9x16 or 16x9 crop
moves=[
 ("CU push",50,1.12,.83,-14,-8,3,1,0),
 ("ECU insert",80,.79,.65,13,9,18,12,0),
 ("OTS reveal",42,2.15,1.88,28,23,5,4,0),
 ("low CU",45,1.06,1.02,-16,-22,-14,-11,0),
 ("wide pull",30,1.9,3.5,15,18,7,13,0),
 ("CU hold",60,1.27,1.27,11,11,0,0,0),
 ("high insert",60,.93,.77,7,15,56,65,0),
 ("MCU track",50,1.78,1.78,-19,-6,1,2,0),
 ("Dutch CU",48,1.25,.98,-7,-3,3,-2,-7),
 ("CU drift",65,1.35,1.25,18,11,1,2,0),
 ("medium reframe",38,2.23,1.84,29,9,11,9,0),
 ("CU settle",58,1.19,1.08,-4,-5,-2,0,0),
]
# shot-specific rhythm. Each set of three is one key composition, then a change of information.
rhythms=[
 [0,1,2,3,0,5,1,9,6,7,1,9,0,4,11,9,1,6],
 [0,1,4,8,1,9,3,7,1,2,9,6,10,0,11,6,1,1],
 [0,1,5,8,6,2,0,1,11,3,9,1,4,6,1,9,0,1],
 [0,3,8,6,1,9,2,9,5,5,0,1,0,7,11,4,9,3],
 [0,1,4,7,2,9,6,4,1,6,1,9,10,0,5,2,8,4],
 [0,6,1,2,0,6,1,7,11,0,9,5,10,1,9,2,11,1],
 [0,9,7,1,5,8,4,3,1,0,1,5,6,1,9,2,11,0]]
def shotcue(i,n,lens_idx,panel,actor,jp,action,start,length,short):
    name,f,d1,d2,a,b,c,e,r=moves[lens_idx]
    if short: d1*=.87;d2*=.87
    return dict(beat=i+1,scene=n+1,frame_in=start,frame_out=start+length,seconds=round(length/24,4),key=panel+'.png',subject=actor,shot=name,lens_mm=f,eye_from=loc(d1,a,c),eye_to=loc(d2,b,e),roll_from=r,roll_to=r,focus_m_from=round(d1,3),focus_m_to=round(d2,3),action=action,line_ja=jp)
def write(name,title,rows,chapters):
    path=ROOT/name
    path.mkdir(exist_ok=True,parents=True)
    (path/'camera.json').write_text(json.dumps(dict(id=name,title=title,fps=24,ratio="16:9" if name=="L" else "9:16",gate_height_mm=24,origin="active feature specified by action, local coordinates, metres, aim at [0,0,0]",shots=rows),ensure_ascii=False,indent=2))
    with (path/'cut.csv').open("w",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
    (path/'ja.srt').write_text("".join(f"{i+1}\n{clock(s['frame_in'])} --> {clock(s['frame_out'])}\n{s['line_ja']}\n\n" for i,s in enumerate(rows) if s['line_ja']))
    md=[f'# {name} • {title}','',f"{rows[-1]['frame_out']/24:g} seconds • 24 fps • Japanese draft VO and performance plan",'']
    for s in rows:
        if s['scene']!=rows[s['beat']-2]['scene'] or s['beat']==1: md+=['','## '+chapters[s['scene']-1],'',f"![{s['key']}]({s['key']})",'']
        md.append(f"- **{s['frame_in']/24:.2f} s** · {s['shot']} · {s['action']}  \n  {s['line_ja']}")
    (path/'SCRIPT.md').write_text('\n'.join(md)+'\n')
    print(name,len(rows),rows[-1]['frame_out']/24)
lines=Path("shorts.txt").read_text().splitlines()
for n,(name,en,title,desc,cast,frm) in enumerate(data):
    where=lines.index(name)+1
    rows=[];t=0
    names=[['Hina','Hina54','Hina','Sora','Hina','Hina54'],['Hina','Hina','Sora','Hina54','Sora','mirror'],['Hina','canopy','Keiko','Hina54','Hina','Hina54'],['Sora','Sora','Keiko','Sora','Keiko','Sora'],['Sora','Sora','Sora','Sora','Sora','Hina'],['Sora','Sora','flame','Hina','Keiko','Sora'],['Hina','Sora','Hina54','Hina','Sora','Hina']][n]
    sec=[[54,84,102],[65,85,90],[74,82,84],[55,98,87],[70,83,87],[79,82,79]]
    for i,line in enumerate(lines[where:where+18]):
        jp,action=line.split('|'); k=i//3;dur=sec[k][i%3]
        rows.append(shotcue(i,k,rhythms[n][i],f"K{k+1:02}",names[k],jp,action,t,dur,True)); t+=dur
    rows.append(dict(rows[0],beat=19,scene=7,action="Return to first pose. Hold hook space clean.",frame_in=t,frame_out=t+48,seconds=2,line_ja='',eye_to=rows[0]['eye_from'],focus_m_to=rows[0]['focus_m_from']))
    write(name,en+' • '+title,rows,[f"{j+1:02} · {names[j]}" for j in range(6)]+['Loop'])
seg=Path('long.txt').read_text().strip().split('\n\n')
assert len(seg)==24
rows=[];t=0;chapters=[]
for i,s in enumerate(seg):
    top,*parts=s.splitlines()
    jp,en,who,sheet=top.split('|')
    assert len(parts)==6
    chapters.append(f"{i+1:02} · {jp} / {en}")
    for j,line in enumerate(parts):
        text,action=line.split('|');num=i*6+j
        pattern=[[0,1,9,5,11,4],[7,1,2,9,0,5],[6,9,1,7,5,11],[4,3,1,6,0,10]][i%4]
        dur=[93,142,138,126,139,142][j]
        rows.append(shotcue(num,i,pattern[j],f"K{i+1:02}",who,text,action,t,dur,False));t+=dur
write('L','雨を返す傘 • The Umbrella That Returned the Rain',rows,chapters)
