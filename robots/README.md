# Robots

Robot descriptions: the kinematic tree, meshes, joint limits, and actuators a simulator or a viewer loads.

| Format | Used by |
|---|---|
| MJCF (`.xml`) | MuJoCo, mjlab |
| URDF (`.urdf`) | ROS 2, RViz, Isaac Sim import |
| USD (`.usd`) | Isaac Sim, Omniverse, vneusd |

## Layout, when the first model lands

```
robots/<robot>/
  README.md      source, license, and what was changed
  mjcf/          <robot>.xml and its meshes
  urdf/          <robot>.urdf and its meshes
```

Planned: the first model is the SO-101 in `samples/07_sim/01_so101_model`, taken from the official SO-ARM100 repository (Apache-2.0) and pinned here once that task runs, so runs are reproducible offline. No model is checked in yet. Joint names must match `configs/so101.yaml`. Parts you design in Onshape reach this folder through `onshape-to-robot`.
