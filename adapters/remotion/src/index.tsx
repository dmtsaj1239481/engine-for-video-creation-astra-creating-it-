import React, {useLayoutEffect, useMemo, useState} from 'react';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import {
  AbsoluteFill, Composition, Html5Audio, registerRoot, staticFile,
  useCurrentFrame, useDelayRender, useVideoConfig,
} from 'remotion';
import * as T from 'three';

type Word = {s: number; e: number; w: string};
type Props = {sky: string[]; words: Word[]};
type Pose = {
  camera: {eye: number[]; target: number[]; up: number[]; fov: number};
  instances: [string, number[], number[]][];
};
type Shapes = {shapes: Record<string, string>; limits: Record<string, number>};

async function asset(name: string) {
  const response = await fetch(staticFile('astra/' + name));
  if (!response.ok || !response.body) {
    throw new Error('Missing ' + name + '. Run export.py with an Astra project first.');
  }
  return response;
}

async function unpack<A,>(name: string): Promise<A> {
  const source = await asset(name);
  const stream = source.body!.pipeThrough(new DecompressionStream('gzip'));
  return new Response(stream).json();
}

function createMeshes({shapes, limits}: Shapes) {
  const material = new T.MeshStandardMaterial({side: T.DoubleSide, roughness: 0.7});
  const group = new T.Group();
  const meshes = new Map<string, T.InstancedMesh>();
  for (const [id, encoded] of Object.entries(shapes)) {
    const bytes = Uint8Array.from(atob(encoded), (char) => char.charCodeAt(0));
    const buffer = new T.InterleavedBuffer(new Float32Array(bytes.buffer), 6);
    const geometry = new T.BufferGeometry();
    geometry.setAttribute('position', new T.InterleavedBufferAttribute(buffer, 3, 0));
    geometry.setAttribute('normal', new T.InterleavedBufferAttribute(buffer, 3, 3));
    const mesh = new T.InstancedMesh(geometry, material, limits[id]);
    mesh.frustumCulled = false;
    mesh.castShadow = mesh.receiveShadow = true;
    meshes.set(id, mesh);
    group.add(mesh);
  }
  const matrix = new T.Matrix4();
  const color = new T.Color();
  function update(pose: Pose) {
    for (const mesh of meshes.values()) mesh.count = 0;
    for (const [id, transform, [r, g, b]] of pose.instances) {
      const mesh = meshes.get(id)!;
      mesh.setMatrixAt(mesh.count, matrix.fromArray(transform).transpose());
      mesh.setColorAt(mesh.count++, color.setRGB(r / 255, g / 255, b / 255, T.SRGBColorSpace));
    }
    for (const mesh of meshes.values()) {
      mesh.instanceMatrix.needsUpdate = true;
      if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    }
  }
  function dispose() {
    for (const mesh of meshes.values()) {
      mesh.geometry.dispose();
      mesh.dispose();
    }
    material.dispose();
  }
  return {group, update, dispose};
}

function Scene() {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {camera, invalidate} = useThree();
  const second = Math.floor(frame / fps);
  const {delayRender, continueRender, cancelRender} = useDelayRender();
  const shapes = useMemo(() => unpack<Shapes>('shapes.bin'), []);
  const [data, setData] = useState<{shapes: Shapes; poses: Pose[]; second: number}>();

  const ready = data?.second === second;
  useLayoutEffect(() => {
    if (ready) return;
    const handle = delayRender('Reading scene at second ' + second);
    let current = true;
    Promise.all([shapes, unpack<Pose[]>('poses-' + second + '.bin')])
      .then(([shapes, poses]) => {
        if (current) setData({shapes, poses, second});
      })
      .catch(cancelRender);
    // Release the hold only when the new scene is committed, or the seek is superseded.
    return () => {
      current = false;
      continueRender(handle);
    };
  }, [second, shapes, delayRender, continueRender, cancelRender, ready]);

  const models = useMemo(() => data && createMeshes(data.shapes), [data?.shapes]);
  useLayoutEffect(() => models?.dispose, [models]);
  useLayoutEffect(() => {
    if (!models || data?.second !== second) return;
    const pose = data.poses[frame % fps];
    models.update(pose);
    const view = camera as T.PerspectiveCamera;
    view.position.fromArray(pose.camera.eye);
    view.up.fromArray(pose.camera.up);
    view.fov = pose.camera.fov;
    view.lookAt(new T.Vector3().fromArray(pose.camera.target));
    view.updateProjectionMatrix();
    invalidate();
  }, [models, data, frame, fps, camera, invalidate, second]);

  return models ? <primitive object={models.group} /> : null;
}

function Film({sky, words}: Props) {
  const {width, height, fps} = useVideoConfig();
  const time = useCurrentFrame() / fps;
  const active = words.findIndex((word, i) =>
    word.s <= time && time < Math.min(word.e + .15, words[i + 1]?.s ?? Infinity));
  const start = Math.floor(active / 4) * 4;
  const size = Math.min(width, height);
  return <AbsoluteFill style={{background: 'linear-gradient(' + sky.join(',') + ')'}}>
    <Html5Audio src={staticFile('astra/mix.wav')} />
    <ThreeCanvas width={width} height={height} shadows={{type: T.PCFShadowMap}} dpr={1}
      gl={{alpha: true, antialias: true}} camera={{near: 0.01, far: 10000}}>
      <hemisphereLight args={['#e4f5ff', '#ffdbbe', 1.6]} />
      <directionalLight position={[-7, 12, 8]} color="#ffebdd" intensity={3}
        castShadow shadow-mapSize={[1024, 1024]} shadow-normalBias={0.018}
        shadow-camera-left={-7} shadow-camera-right={7}
        shadow-camera-top={7} shadow-camera-bottom={-7} />
      <directionalLight position={[3, 5, -8]} color="#bedfff" intensity={1.8} />
      <Scene />
    </ThreeCanvas>
    {active >= 0 && <div style={{
      position: 'absolute', bottom: '9%', alignSelf: 'center', maxWidth: '86%',
      textAlign: 'center', background: '#091f35e0', color: 'white', overflowWrap: 'anywhere',
      borderRadius: size * .04, padding: '.34em .7em', font: 'bold ' + size * .057 + 'px sans-serif',
    }} dir="auto">
      {words.slice(start, start + 4).map((word, i) =>
        <span key={i} style={{color: i + start === active ? '#ffda69' : 'white'}}>{word.w} </span>)}
    </div>}
  </AbsoluteFill>;
}

function Root() {
  return <Composition id="Astra" component={Film}
    defaultProps={{sky: [] as string[], words: [] as Word[]}}
    calculateMetadata={async () => {
      const {width, height, fps, durationInFrames, sky, words} = await (await asset('manifest.json')).json();
      return {width, height, fps, durationInFrames, props: {sky, words}};
    }} />;
}

registerRoot(Root);
