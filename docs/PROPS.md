# Stage props

Each asset has a built-in animation driven by seconds since its start. Use its exact name in a project’s `assets` list. Position the ground pivot at the surface, with positive Y upward and positive Z toward the front. The dimensions below are approximate and include decorative parts and loose effects. Keep clearance around moving sails, propellers and smoke.

A wind-power demonstration can start with a turbine on the left, raise a solar panel on the right one second later and add a small flight path in the background. Save this array as `power.json` and pass `--assets power.json` when making a film. Coordinates are relative to world origin.

```json
[
  {"type":"turbine","pos":[-1,0,0]},
  {"type":"solar_panel","pos":[1,0,0],"motion":"pop","start":1,"duration":0.6},
  {"type":"plane","pos":[-2.5,2.3,-2],"to":[2.5,2.3,-2],"rot":[0,1.571,0],"scale":0.52,"motion":"move","duration":5,"end":5}
]
```

Vehicles face +Z. Drive the tractor, truck, train and plane at 0.9 units per second at scale 1 to match their wheel rotation. The boat and balloon already bob in place. Their paths can be animated with `move`. The arrow marks on `pipe` and `valve` flow along +X.

| Asset | Width × height × depth | Appearance |
| --- | --- | --- |
| `watermill` | 1.42×1.3×1.3 | mill house with a turning wooden waterwheel |
| `windmill` | 1.7×1.9×1.2 | Dutch tower mill with red sails |
| `turbine` | 1.6×2.2×0.64 | rotating wind turbine |
| `solar_panel` | 1.6×1.0×1.2 | tracking solar array |
| `boiler` | 1.2×1.9×0.9 | steam boiler with a pressure gauge |
| `pipe` | 1.4×0.5×0.5 | flanged horizontal pipe with moving flow chevrons |
| `valve` | 1.4×1.0×0.7 | red hand valve on a horizontal pipe |
| `fountain` | 1.5×1.1×1.5 | stone basin with animated fountain jets |
| `tractor` | 0.9×1.0×1.5 | green tractor with rolling tires |
| `truck` | 0.9×0.95×1.7 | red delivery truck on six wheels |
| `train` | 0.9×1.5×1.6 | steam locomotive with animated exhaust |
| `boat` | 0.9×1.3×1.6 | bobbing tugboat and fenders |
| `plane` | 1.9×0.8×1.6 | red propeller airplane on landing gear |
| `flower` | 0.7×1.1×0.4 | sunflower swaying in the breeze |
| `bamboo` | 1.5×1.5×0.6 | bamboo stand with fluttering leaves |
| `apple` | 0.91×1.1×0.86 | red apple with moving leaf |
| `lamp` | 0.64×1.45×0.64 | warm lamp on pedestal |
| `clock` | 1.2×1.2×0.52 | analog clock with sweeping second hand |
| `bench` | 1.5×0.95×0.57 | wooden park bench with perched bird |
| `table` | 1.3×1.4×1.0 | study table with steaming mug and books |
| `bridge` | 2.2×0.9×0.86 | timber footbridge with fluttering pennants |
| `arch` | 1.8×1.5×0.57 | stone arch with capstone and pennant |
| `lighthouse` | 0.98×1.83×0.98 | stripe lighthouse with revolving beacon |
| `balloon` | 1.2×1.8×1.2 | hot air balloon with basket, gentle sway |

For procedural scenes, import `PROPS` and `HINTS` from `astra.worlds.props`. Draw any registered asset with `PROPS[name](mesh, local_time)` inside a mesh transform group. Sampling in any order gives the same poses. No external meshes, textures or audio are needed.
