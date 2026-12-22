# CLAUDE.md: how to make a scary 3D short with this repo

You are making a 10–30 second vertical (1080x1920) night horror short: one
unbroken take, filmed as if by somebody's phone, with one creature, one
clear action and one ending that involves the viewer. No text on screen, no
music, only the sounds of the scene.

## Ask or decide first

Get these from the user, or choose and say what you chose:

1. **Monster**: size, build, skin, hair, one odd detail (the giant has a
   railway signal stuck in his beard).
2. **Place**: somewhere ordinary at night (level crossing, yard, car park,
   corridor, petrol station).
3. **Action** in one sentence, and **the ending**: it notices us, reaches
   us, takes the camera.

Invent original creatures. Do not copy characters from films or games, and
do not copy another channel's monster. No real people, no gore with human
victims.

## Beat sheet that works

| Time | Beat |
|---|---|
| 0–2 s | the place, and the thing is already in it |
| to 40 % | it does something wrong with an everyday object |
| 40–60 % | the object breaks, with real physics |
| 60–75 % | it stops and looks at the camera (hold it) |
| to the end | it comes to us; the camera never cuts away |

## Workflow (cheap checks first)

1. `python make.py build --creature NAME` after any change to the creature.
2. `python make.py sheet 1,3,5,8,10` and look at every pose: feet on the
   ground, hands really touching what they hold, face visible at key
   moments, nothing blocking the lens.
3. `python make.py animatic` for timing.
4. `python make.py still 10.9` for light and materials. Check a close-up of
   every body part that comes near the camera.
5. `python make.py draft`, show it to the user, and fix what they say.
6. `python make.py film`. Tell the user how long it will take: render one
   still, multiply by the number of frames.

If a command cannot find Blender, set the `BLENDER` environment variable.

## New monster: `creatures/NAME.py`

Copy `giant.py` or `stalker.py`. Every value is a dial:

- `BASE`, `MORPHS`, `BOTH_SIDES`: MakeHuman targets. 0–1 is human, 1–1.6 is
  caricature. Names: the `makehuman/data/targets` folder in their repo.
- `SCALE`: head, hand and foot size, leg length. Big hands and a big head
  read as a giant; long arms and a small jaw read as wrong.
- `THICK`: how far limbs are pushed out from the bone.
- `SKIN`, `SKIN_RED`, `HAIR` colours (linear RGB), `HAIR_COUNT` per region.

It uses the same skeleton, so it can play any existing choreography at
once. For something that is not a body (a tree, a house, a car), start from
`examples/christmas_tree.py` instead:
`blender -b -P examples/christmas_tree.py -- out.png 1 32 50`.

## New action: `engine/act.py`

`state(t)` returns everything for one moment. Edit in this order:

- `T`: the time of each event. Picture, physics and sound all read it.
- `STEPS`: footsteps as (foot, start, end, from y, to y). Feet stay planted
  between steps.
- `key(t, [(time, value), ...])`: smooth keyframes. `okey` does the same for
  hand rotations.
- Hands are given as palm centre, finger direction, palm normal and elbow
  side; the arm is solved. Pass `wrist` limits (about 38 degrees) for any
  hand seen close up, or it will look like rubber.
- Head: `look(D, point)` turns it to a point. Jaw is an angle, 0–58.
- Camera: `camera(t)` is the hand-held phone, `aim` is what it looks at.
- An object in a fist moves with the wrist bone: see `car` and `HG`.

Units are metres and seconds, gravity is 9.81. The monster faces -Y, the
camera stands at negative Y. Big things move slowly: one step per second.

## New place: `engine/film.py`

The order in the file is: materials, helpers (`mesh`, `box`, `tube`,
`light`), trees, trunk, train, creature, props, ground, mouth, lights,
snowfall, fog, then `frame_(f)`, which moves everything for one frame.
Swap the train, rails and masts for your own props built from the same
helpers, and move them in `frame_`.

`engine/fx.py` has the reusable physics: `Snow` (ground that remembers
footprints and drag marks), `Bits` (thousands of pieces with flight and
bounce), `debris()` (what is thrown out, when and from where).

For a film that is not a variation of the example, copy `act.py`, `fx.py`,
`film.py` and `sound.py` under new names, and add them to `make.py`.

## What makes it scary instead of cheap

- **Dark, with light that has a source**: street lamps, train windows, the
  phone. Keep the face half lit until the look at the camera.
- **Fog hides and gives scale.** So do small ordinary things next to the
  monster: a lit window, a barrier, a fir.
- **Weight.** Slow steps, camera shake on landing, snow and debris that
  react.
- **Skin, not plastic**: folds, blotches, dirt, wet eyes, hair in clumps.
- **Eyes stay small and dull.** Glowing eyes look like a game.
- Never cut to black during the last move. The viewer should see the whole
  way.

## Known limits

- Hair does not collide with hands or props.
- Very thin or very small heads may need `lim` and the head ellipsoid in
  `film.py` `hair()` and `hairbake.py` tightened.
- The grey preview has no hair, light or debris.
