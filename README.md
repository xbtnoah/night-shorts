# night-shorts

Make short, cinematic **3D nightmare videos** with Claude and Blender.
You describe the monster and what it does. Claude sculpts it, animates it,
adds the physics and the sound. Your PC renders it.

![giant](docs/giant.jpg)

Everything is code: no modelling, no motion capture, no paid AI video.

## What you need

- [Blender](https://www.blender.org/download/) 5.x (tested on 5.3)
- Python 3.10+ and `pip install -r requirements.txt`
- a graphics card with ray tracing helps a lot (an NVIDIA card renders the
  example at about 23 seconds per 1080x1920 frame, so leave the full film
  running overnight)

## Quick start

```bash
python make.py build           # sculpt the example monster (about a minute)
python make.py animatic        # grey preview of the whole film
python make.py still 10.9      # one real frame
python make.py draft           # whole film, low quality
python make.py film            # 1080x1920, 24 fps, with sound
```

You can stop `film` at any time. Run it again and it carries on from the
last finished frame.

## Make your own with Claude

Open this folder in Claude Code and say, for example:

> Read CLAUDE.md. Make a 15 second short: a thin pale thing stands at the
> edge of a car park, notices the camera, drops to all fours and runs at us.
> Show me grey previews first, then two real stills, then a draft.

## What is inside

| | |
|---|---|
| `creatures/giant.py` | shaggy giant from the example film |
| `creatures/stalker.py` | thin pale thing; add `--creature stalker` to any command and it plays the same film |
| `engine/act.py` | choreography: steps, hands, head, jaw, camera, timing |
| `engine/fx.py` | snow that ploughs up, footprints, debris, sparks |
| `engine/film.py` | materials, hair, train, lights, fog, render |
| `engine/sound.py` | all sound, synthesised from the same timing |
| `examples/christmas_tree.py` | a different kind of monster, built from scratch: a fir on legs with eyes for baubles |

![stalker and tree](docs/stalker.jpg)

Bodies start from the [MakeHuman](https://github.com/makehumancommunity/makehuman)
base mesh (CC0), downloaded on the first build. Code: MIT.
