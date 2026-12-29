# box3d

Rigid bodies in 3D in [Fledge](https://github.com/chromealex/fledge): a port of [Box3D](https://github.com/erincatto/box3d) by Erin Catto
(revision 5d6364d7) with the additions of the Nemi engine. MIT licence of the original, see LICENSE. The package requests no capabilities.

**Not ready.** Recording of worlds and the tests are missing. Everything else gives the same bits as the C library (no FMA) in random scenes.
It runs on one thread and is slower than the C library so far.

A world is an object that you keep, and every function takes it first:

```fdg
let world = worlds.create_world(worlds.default_world_def())
let def = defs.default_body_def()
def.type = types.DYNAMIC_BODY
let ball = bodies.create_body(world, def)
shapes.create_sphere_shape(world, ball, defs.default_shape_def(), types.Sphere { center: vec3(0.0, 0.0, 0.0), radius: 0.5 })
worlds.world_step(world, 1.0/60.0, 4)
```
