"""Original rabbit rig. The floor is y=0, forward is +z. All angles in radians."""
from functools import lru_cache
from math import cos, sin, pi, exp

import numpy as np

from ..mesh import matrix

# y, horizontal radius, depth radius, forward shift. Catmull-Rom through silhouette controls.
PROFILES = {
    "mask": (
        (-.254,.006,.006,.07),(-.238,.106,.115,.069),(-.193,.223,.203,.035),
        (-.108,.292,.256,.037),(-.022,.284,.268,.029),(.088,.264,.24,.005),
        (.179,.21,.187,-.012),(.233,.135,.138,-.018),(.266,.005,.005,-.012)),
    "mantle": (
        (.06,.005,.005,-.08),(.082,.174,.28,-.11),(.173,.267,.386,-.088),
        (.319,.29,.43,-.1),(.463,.265,.369,-.074),(.561,.217,.295,-.004),
        (.682,.2,.22,.113),(.773,.165,.196,.177),(.85,.01,.01,.2)),
    "ear": (
        (0,.035,.035,0),(.095,.071,.043,-.01),(.254,.092,.05,-.019),
        (.41,.074,.041,-.01),(.509,.04,.03,.014),(.548,.004,.005,.031)),
    "thigh":((0,.015,.012,0),(.042,.118,.15,.025),(.153,.162,.227,0),
             (.294,.142,.213,-.03),(.41,.087,.139,-.071),(.452,.006,.006,-.07)),
    "sleeve":((.043,.012,.012,.04),(.098,.061,.067,.045),(.23,.067,.075,.013),
              (.347,.089,.099,-.012),(.456,.091,.12,-.044),(.523,.01,.01,-.05)),
    "toe":((0,.021,.05,.037),(.008,.07,.157,.048),(.043,.085,.186,.05),
           (.086,.074,.162,.038),(.122,.041,.095,.005),(.13,.003,.004,-.026)),
    "lock":((0,.015,.022,0),(.021,.032,.033,0),(.066,.026,.022,.007),(.1,.001,.002,.026)),
    "nose":((-.019,.002,.002,0),(-.011,.017,.01,0),(.006,.031,.017,0),(.017,.02,.012,0),(.018,.001,.001,0)),
}

@lru_cache(None)
def surface(name):
    points=np.array(PROFILES[name])
    n=32 if name in ("mask","mantle") else 18
    rings=[]
    for j in range(len(points)-1):
        a,b,c,d=points[np.clip([j-1,j,j+1,j+2],0,len(points)-1)]
        for u in (0.,.3333,.6667):
            rings.append(b+.5*u*((c-a)+u*((2*a-5*b+4*c-d)+u*(3*(b-c)+d-a))))
    y,w,l,z=np.asarray([*rings,points[-1]]).T[:,:,None]
    angle=np.linspace(0,2*pi,n,endpoint=False)
    # Sculpt a projecting muzzle and scooped ears rather than closed ellipses.
    front=np.maximum(0,np.sin(angle))
    relief=0
    if name=="mask":
        relief=.055*np.exp(-((y+.096)/.081)**2)*front**10
    if name=="ear":
        relief=-.033*np.sin(np.clip(y/.548,0,1)*pi)*front**5
    p=np.stack(np.broadcast_arrays(w*np.cos(angle),y,z+l*np.sin(angle)+relief),axis=2)
    normals=np.cross(np.gradient(p,axis=0),np.roll(p,-1,axis=1)-np.roll(p,1,axis=1))
    normals/=np.maximum(np.linalg.norm(normals,axis=2,keepdims=True),1e-12)
    values=np.concatenate((p,normals),axis=2)
    ids=np.arange(len(values)*n).reshape(-1,n)
    r=np.roll(ids,-1,axis=1)
    tris=np.stack([ids[:-1],ids[1:],r[1:],ids[:-1],r[1:],r[:-1]],axis=2)
    return np.ascontiguousarray(values.reshape(-1,6)[tris.ravel()],np.float32)

def part(m,name,c,pos=(0,0,0),rot=(0,0,0),scale=1):
    m._add("hare."+name,surface(name),matrix(pos,rot,scale),c)

def stroke(m,pts,r,c):
    # The first and last segments taper to give whiskers and brows a fine tip.
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        m.rod(a,b,r*(.62 if i in (0,len(pts)-2) else 1),c,n=6)

MILK="#fff4dc"
LINE="#512e2b"
COAT="#db915b"

def face(m,t,fur,alert,turn,blink,nose,kit):
    part(m,"mask",fur)
    for s in (-1,1):
        # Each pinna pivots at its root. One swivels toward the sound ahead of the other.
        sway=sin(4*t+s)*.035+sin(2*t)*.061
        flex=turn*(.86 if s==1 else .28)
        with m.group((s*.103,.187,-.06),(-.43+.33*alert+sway-flex*.32,
                      s*(.2+flex),-s*(.25+sway+.37*flex-.14*alert)),(.95,.62 if kit else 1,1)):
            part(m,"ear",fur)
            part(m,"ear","#f19086",(.0,.047,.025),(0,0,0),(.68,.85,.68))
            part(m,"ear","#ffb7a0",(s*.008,.06,.036),scale=(.33,.68,.39))
        with m.group((s*.163,.018,.236),(0,s*.65,-s*.08)):
            # Eye, warm iris, eyelid, reflected sky and tiny secondary glint.
            open_y=max(.018,1-blink)
            if open_y>.10:
                with m.group(scale=(1+(kit*.09),open_y*(1+.14*alert),1)):
                    m.ball((0,0,0),(.069,.088,.033),"#381d24",n=24)
                    m.ball((0,-.004,.006),(.063,.078,.032),"#6f3530",n=24)
                    m.ball((0,-.021,.014),(.054,.058,.026),"#ad5830",n=24)
                    m.ball((-.008,.009,.018),(.054,.066,.029),"#231728",n=24)
                    m.ball((-.023,.039,.044),(.019,.021,.007),"#fffcf0",n=16)
                    m.ball((.018,-.025,.043),(.009,.01,.004),"#fff3ce")
            else:
                stroke(m,[(s*x,y,.027) for x,y in [(-.058,-.005),(-.02,.003),(.02,.006),(.051,.014),(.072,.024)]],.007,LINE)
            brow=.128+.015*alert
            stroke(m,[(s*x,brow+y,z) for x,y,z in [(-.044,-.005,-.052),(-.022,.005,-.055),(.003,.004,-.056),(.034,-.012,-.053)]],.006,"#895138")
            if not kit:
                for i in range(2):
                    m.rod((s*.048,(.04-i*.021)*open_y,.006),(s*(.088-i*.001),(.062-i*.027)*open_y,.009),.005,LINE)
        # Little tufts along the changes in direction of the fur.
        for i in range(3):
            part(m,"lock",fur,(s*(.235+.007*i),-.145+.04*i,.095),(-.4,0,-s*(2.17-.16*i)),(.75,.84,1))
        for i in range(3):
            y=-.112-.022*i
            x=s*(.082+.024*(i%2))
            m.ball((x,y,.324-.01*i-.016*(i%2)),.0045,"#bc8866",n=8)
            if not kit or i==0:
                stroke(m,[(s*.105,y,.307),(s*.185,y+.02-i*.012,.316),(s*.28,y+.039-i*.03,.30),(s*(.43-.026*i),y+.033-i*.057,.265)],.00185,"#693d35")
    for i in range(3):
        part(m,"lock",fur,(.02-.03*i,.227,.053),(-.23,.15,.87-i*.48),(.86,.85+.26*(i==1),1))
    with m.group((0,-.092+.005*nose,.352+.004*nose)):
        part(m,"nose","#ad5452")
        m.ball((-.01,.01,.015),(.009,.004,.003),"#ffb49d")
        m.rod((0,-.013,0),(0,-.032,-.002),.003,LINE)
        for s in (-1,1):
            stroke(m,[(0,-.03,.002),(s*.015,-.038,-.003),(s*.035,-.04,-.011),(s*.055,-.029,-.017)],.0038,LINE)

def rabbit(m,t,*,fur=COAT,kit=False,alert=0,turn=0,look=0,nod=0,tilt=0,
           blink=0,lift=0,breath=1,crouch=0):
    """Layer gaze, listening, eyelid, breathing and paw action over the seated pose."""
    puff=breath*(.009*sin(t*5.7)+.004*sin(t*8.3))
    head_y=.8+puff-.19*crouch+.043*alert
    part(m,"mantle",fur,scale=(1+puff,1+puff-.2*crouch+.03*alert,1))
    for s in (-1,1):
        h=lift if s==1 else 0.
        part(m,"thigh",fur,(s*.205,.052+.076*h,-.123),(-.13*h,0,s*.05),(1,1-.12*crouch,1))
        with m.group((s*.30,.175*h,-.045),(-.24*h,s*.34,0)):
            part(m,"toe",MILK,scale=(1.05,1,1.26))
            for i in (-1,1):
                m.rod((i*.022,.075,.265),(i*.022,.04,.295),.0035,"#bb8771")
        part(m,"sleeve",fur,(s*.115,0,.196),(.0,0,-s*.045),(1,1-.17*crouch,1))
        part(m,"toe",MILK,(s*.118,0,.28),(0,s*.16,0),(.8,.75,.62))
        for i in (-1,1):
            m.rod((s*.134+i*.017,.057,.407),(s*.14+i*.017,.027,.422),.0035,"#bc856a")
    m.ball((0,.296+puff,-.51),(.139,.149,.132),MILK,n=20)
    for i in range(3):
        part(m,"lock",MILK,(0,.387,-.51),(-.55-.27*i,0,.36-.36*i))
    with m.group((0,head_y,.216+.105*crouch),(nod,look,tilt),1.065 if kit else 1):
        face(m,t,fur,alert,turn,blink,breath*sin(t*24),kit)
