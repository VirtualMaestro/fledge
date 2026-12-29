# box3d

Rigid bodies in 3D in [Fledge](https://github.com/chromealex/fledge): a port of [Box3D](https://github.com/erincatto/box3d) by Erin Catto
(revision 5d6364d7) with the additions of the Nemi engine. MIT licence of the original, see LICENSE. The package requests no capabilities.

```fdg
use box3d/bodies
use box3d/defs
use box3d/shapes
use box3d/types
use box3d/worlds

fn main() {
	let world = worlds.create_world(worlds.default_world_def())
	let def = defs.default_body_def()
	def.type = types.DYNAMIC_BODY
	def.position = vec3(0.0, 4.0, 0.0)
	let ball = bodies.create_body(world, def)
	shapes.create_sphere_shape(world, ball, defs.default_shape_def(), types.Sphere { center: vec3(0.0, 0.0, 0.0), radius: 0.5 })
	for _i in 0..60 { worlds.world_step(world, 1.0/60.0, 4) }
	print(bodies.body_get_position(world, ball).y)
}
```

A world is an object that you keep; there is no list of worlds. Every function takes the world first, then the id. The names are those of
the C library: `b3World_Step` is `worlds.world_step`, `b3Body_GetPosition` is `bodies.body_get_position`.

| Module | For |
|---|---|
| `worlds` | make and step a world, events, rays, casts, overlaps, a mover for characters, explosions, debug drawing |
| `bodies`, `shapes` | make, change and ask bodies and shapes |
| `joints` | make joints; `distance_joints`, `revolute_joints`, `spherical_joints`, `prismatic_joints`, `weld_joints`, `wheel_joints`, `motor_joints`, `mover_joints`, `parallel_joints`, `pogo_joints` change one kind |
| `hulls`, `meshes`, `height_fields`, `compounds` | the solids that shapes are made of |
| `defs`, `types` | what the functions take and give, with defaults |
| `distances`, `movers`, `trees` | distance, casts and time of impact of two shapes, planes for a mover, the tree of boxes, all without a world |
| `snapshots` | the whole world as bytes and back, for going back in time |
| `recordings`, `replays` | write down all that is done to a world, play it again, seek, find where it goes another way; the hash of a world |

The other modules are parts of the solver.

## Same numbers

Every step gives the same bits as the C library built without joined multiply and add (`-ffp-contract=off`), scalar or SSE. That was checked in 29
scenes with random calls between the steps, all events, queries and drawing included. The numbers in the tests of `box3d.fdg` come from
the C library.

- Bytes of recordings and snapshots have a form of their own: files of the C library cannot be read. They belong to one version of the package.
- A replay needs the same functions for filters and pre-solve that the recorded program had: set them on `replays.player_get_world`.
- Like in the original, extreme forces can lead to positions that are not numbers. The world is of no use then, and a step may stop with an error.

Everything runs on one thread; the count of workers is taken but changes nothing. So far it is about 1.4 to 3 times slower than the scalar C
library.
