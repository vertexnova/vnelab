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

The first model is the SO-101 in `samples/08_sim/01_so101_model`, taken from the official SO-ARM100 repository (Apache-2.0) and pinned here so runs are reproducible offline. Joint names must match `configs/so101.yaml`. Parts you design in Onshape reach this folder through `onshape-to-robot`.
