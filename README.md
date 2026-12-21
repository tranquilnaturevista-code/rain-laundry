# Rain Starts the Second the Laundry Goes Out

[![make.fun competition](https://make.fun/badge/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11.svg)](https://make.fun/c/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11/tranquilnaturevista-code/rain-laundry/rank.svg)](https://make.fun/c/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11/tranquilnaturevista-code/rain-laundry/reward.svg)](https://make.fun/c/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11)

Entry for the make.fun bounty
[One Image: Rain Starts the Second the Laundry Goes Out](https://make.fun/c/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11):
one wordless frame of the exact second the rain starts. A smug storm cloud
is parked precisely over a fresh clothesline and has just let go of the
first fat raindrops — the white shirt in the middle is already blotched
wet — while the sun still shines, oblivious, on the other half of the
yard. The owner comes sprinting in with the laundry basket (one sock
already escaping), a drop has just landed on their forehead, and their
face says it all: the sky waited for this moment. There is not one written
word or letter anywhere in the picture.

## How it works

`main.py` is a stdlib-only flat illustrator (no PIL, no numpy):

- a small rasterizer draws the scene — scanline polygons, rotated
  ellipses solved per scanline, capsules, bezier straps and thick arcs —
  onto a 2048x2048 canvas (2x supersampling for clean anti-aliased edges);
- the canvas is box-downsampled to 1024x1024 and written as a PNG with
  `zlib` + `struct` only;
- big simple silhouettes and a hard wet-versus-sunny diagonal split keep
  the joke readable at thumbnail size: smug cloud, spotted shirt, fat
  first drops, sprinting owner, sunshine next door.

## How to run

```sh
python3 main.py
```

Writes `/output/entry.png` (1024x1024, well under the 1 MiB gate).
For local testing, `MAKEFUN_OUTPUT_DIR=<dir>` or a positional path
argument overrides the output location without changing the default.
