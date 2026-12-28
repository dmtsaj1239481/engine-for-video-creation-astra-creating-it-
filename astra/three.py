"""Single-file interactive scene exports. Three.js loads from a pinned CDN."""

from __future__ import annotations

import base64
import gzip
import json
from pathlib import Path
from tempfile import TemporaryFile

from .blender import _packet


def export_three(mesh, camera, output: Path) -> Path:
    """Export one live, orbitable 3D scene. Camera FOV is vertical in degrees."""
    return export_three_animation([(mesh, camera)], output)


def export_three_animation(frames, output: Path, fps: int = 12) -> Path:
    """Export a short animated sequence of (mesh, camera) pairs with scrubbing."""
    if not 1 <= fps <= 120:
        raise ValueError("FPS must be between 1 and 120")
    known: set[str] = set()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryFile() as tmp:
        with gzip.GzipFile(fileobj=tmp, mode="wb", compresslevel=4, mtime=0) as data:
            data.write(b"[")
            count = 0
            for mesh, camera in frames:
                frame = _packet(mesh, camera, known)
                if count:
                    data.write(b",")
                data.write(json.dumps(frame, separators=(",", ":"), allow_nan=False).encode())
                count += 1
            if not count:
                raise ValueError("A Three.js scene needs at least one frame")
            data.write(b"]")
        tmp.seek(0)
        header, footer = _VIEWER.replace("FPS_VALUE", str(int(fps))).split("ASTRA_FRAMES")
        with output.open("w", encoding="utf8") as html:
            html.write(header)
            while chunk := tmp.read(3 * 32768):
                html.write(base64.b64encode(chunk).decode("ascii"))
            html.write(footer)
    return output


_VIEWER = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Astra / Scene viewer</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<script type="importmap">
{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js",
"three/addons/":"https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/"}}
</script>
<style>
* {box-sizing:border-box} body {margin:0;color:#183849;font:14px system-ui,sans-serif;
background:radial-gradient(ellipse at 48% 58%,#fff9e7 0%,#ebf4f0 33%,#bfdfec 70%,#9ac5df 100%)}
main {height:100dvh} canvas {display:block;width:100%;height:100%}
header,nav {position:fixed;left:50%;transform:translateX(-50%);display:flex;align-items:center;gap:.45rem;
padding:.45rem;border-radius:1.4rem;background:#ffffffcc;box-shadow:0 4px 20px #193b4e1c;backdrop-filter:blur(14px)}
header {top:1rem;font-weight:600;padding:.6rem 1rem;pointer-events:none;white-space:nowrap}
nav {bottom:1rem;max-width:96%;flex-wrap:wrap;justify-content:center;width:max-content}
button {padding:.55rem .88rem;border:0;background:transparent;color:inherit;border-radius:1.2rem;
font:bold 13px system-ui;cursor:pointer}
button:hover{background:#deedec} button[aria-pressed=true],button.primary{color:white;background:#12384a}
input {accent-color:#12384a} #error {padding:1rem;position:fixed;top:42%;width:100%;text-align:center}
</style>
</head>
<body>
<main></main>
<header>Astra &nbsp; / &nbsp; <span id="info">Loading scene…</span></header>
<nav aria-label="Viewer controls">
  <button id="play" class="primary" hidden>Play</button>
  <input type="range" id="seek" aria-label="Frame" min="0" value="0" hidden>
  <button aria-pressed="false" id="spin">Orbit</button>
  <button aria-pressed="false" id="wire">Wireframe</button>
  <button id="reset">Reset</button><button id="save">Save PNG</button>
</nav>
<div role="alert" id="error" hidden></div>
<script type="module">
const $=id=>document.getElementById(id);
async function start() {
  const T=await import('three');
  const {OrbitControls}=await import('three/addons/controls/OrbitControls.js');
  const compressed=Uint8Array.from(atob("ASTRA_FRAMES"),c=>c.charCodeAt(0));
  const unpacked=new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip'));
  const frames=await new Response(unpacked).json();
  const fps=FPS_VALUE;
  const stage=new T.Scene(),view=new T.PerspectiveCamera(38,1,.01,10000);
  const gl=new T.WebGLRenderer({alpha:true,antialias:true});
  gl.setPixelRatio(Math.min(2,devicePixelRatio));
  gl.shadowMap.enabled=true;
  gl.shadowMap.type=T.PCFSoftShadowMap;
  gl.toneMapping=T.ACESFilmicToneMapping;
  gl.toneMappingExposure=1.05;
  document.querySelector("main").append(gl.domElement);
  const controls=new OrbitControls(view,gl.domElement);
  controls.autoRotateSpeed=1.35;
  controls.maxPolarAngle=Math.PI*.95;
  const fill=new T.HemisphereLight(0xe2f5ff,0xffd59c,1.55);
  const key=new T.DirectionalLight(0xffe5cf,2.95);
  key.castShadow=true;
  key.shadow.mapSize.set(2048,2048);
  const rim=new T.DirectionalLight(0xaddfff,1.5);
  rim.position.set(4,6,-6);
  stage.add(fill,key,key.target,rim);
  const material=new T.MeshStandardMaterial({roughness:.66,side:T.DoubleSide});
  const buffers=new Map(),counts=new Map();
  for (const frame of frames) {
    for (const [id,data] of Object.entries(frame.geometries)) {
      const bytes=Uint8Array.from(atob(data), c=>c.charCodeAt(0));
      const geom=new T.BufferGeometry();
      const buf=new T.InterleavedBuffer(new Float32Array(bytes.buffer),6);
      geom.setAttribute('position',new T.InterleavedBufferAttribute(buf,3,0));
      geom.setAttribute('normal',new T.InterleavedBufferAttribute(buf,3,3));
      buffers.set(id,geom);
    }
    const occurrences=new Map();
    for (const [id] of frame.instances) occurrences.set(id,(occurrences.get(id)||0)+1);
    for (const [id,n] of occurrences) counts.set(id,Math.max(counts.get(id)||0,n));
  }
  const groups=new Map();
  for (const [id,n] of counts) {
    const obj=new T.InstancedMesh(buffers.get(id),material,n);
    obj.castShadow=obj.receiveShadow=true;
    obj.frustumCulled=false;
    groups.set(id,obj);
    stage.add(obj);
  }
  let index=0, playing=false,epoch=0;
  function pose() {
    const c=frames[index].camera;
    view.position.fromArray(c.eye); view.up.fromArray(c.up);
    controls.target.fromArray(c.target);
    view.fov=c.fov;
    view.updateProjectionMatrix();
    controls.update();
  }
  function show(i) {
    index=i;
    $('seek').value=String(i);
    const frame=frames[index];
    for(const obj of groups.values()) obj.count=0;
    const mat=new T.Matrix4(), ink=new T.Color();
    for(const [id,m,c] of frame.instances) {
      const obj=groups.get(id);
      obj.setMatrixAt(obj.count,mat.fromArray(m).transpose());
      obj.setColorAt(obj.count,ink.setRGB(c[0]/255,c[1]/255,c[2]/255,T.SRGBColorSpace));
      obj.count++;
    }
    for(const obj of groups.values()) {
      obj.instanceMatrix.needsUpdate=true;
      if(obj.instanceColor) obj.instanceColor.needsUpdate=true;
    }
    $('info').textContent=frames.length===1? frame.instances.length+' parts':
        ((index+1)/fps).toFixed(2)+'s / '+(frames.length/fps).toFixed(2)+'s';
    pose();
  }
  function resize() {
    const parent=gl.domElement.parentNode;
    view.aspect=parent.clientWidth/Math.max(1,parent.clientHeight);
    view.updateProjectionMatrix();
    gl.setSize(parent.clientWidth,parent.clientHeight,false);
  }
  window.addEventListener("resize",resize);resize();
  show(0);
  const bounds=new T.Box3().setFromObject(stage);
  const focus=bounds.getCenter(new T.Vector3());
  const size=Math.max(1,bounds.getSize(new T.Vector3()).length()*.75);
  key.position.copy(focus).addScaledVector(new T.Vector3(-1,2,1.5),size);
  key.target.position.copy(focus);
  Object.assign(key.shadow.camera,{left:-size,right:size,bottom:-size,top:size,far:6*size});
  key.shadow.camera.updateProjectionMatrix();
  key.shadow.bias=-.0002;
  key.shadow.normalBias=size*.001;
  function spin(active) {
    controls.autoRotate=active;
    $('spin').setAttribute('aria-pressed',String(active));
  }
  function play(active) {
    if (active) {spin(false);epoch=performance.now()-index*1000/fps;}
    playing=active;
    $('play').textContent=active?'Pause':'Play';
  }
  if (frames.length>1) {
    $('seek').max=String(frames.length-1);
    $('seek').hidden=$('play').hidden=false;
    $('seek').oninput=()=>{play(false);spin(false);show(+$('seek').value)};
    $('play').onclick=()=>play(!playing);
  }
  controls.addEventListener('start',()=>{play(false);spin(false)});
  $('spin').onclick=()=>{play(false);spin(!controls.autoRotate)};
  $('wire').onclick=()=>{
    material.wireframe=!material.wireframe;
    $('wire').setAttribute('aria-pressed',String(material.wireframe));
  };
  $('reset').onclick=()=>{play(false);spin(false);pose()};
  $('save').onclick=()=>{
    gl.render(stage,view);
    const link=document.createElement('a');
    link.download='astra-'+index+'.png';
    link.href=gl.domElement.toDataURL('image/png');
    link.click();
  };
  let last=performance.now();
  gl.setAnimationLoop(now=>{
    if(playing) {
      const i=Math.floor(Math.max(0,now-epoch)*fps/1000)%frames.length;
      if (i!==index) show(i);
    }
    controls.update(Math.min(.1,(now-last)/1000));
    last=now;
    gl.render(stage,view);
  });
}
start().catch(err=>{
  $('error').hidden=false;
  $('error').textContent='This viewer needs WebGL 2 and access to jsDelivr. '+err.message;
  $('info').textContent='Viewer unavailable';
});
</script>
</body>
</html>"""
