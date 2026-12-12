# The Fridge at 3 A.M.

[![Bounty](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![Rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/adheyusuf230801-ship-it/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d-codex/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![Reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/adheyusuf230801-ship-it/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d-codex/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

At three o'clock, the leftovers turn a green container lid into a poker table. A sly noodle box plays against peeking pickles while a bitten cake hides a stolen chip behind its back. Milk in a nightcap keeps watch with a flashlight. Above them, eggs and cheese sleep through it all; below, a carrot peeks from the crisper. A warm fridge bulb lights the game against the dark kitchen and the cool open door.

Run with Python 3.13, with no dependencies:

```sh
python3 main.py
```

Writes one deterministic 1024 × 1024 PNG to `/output/entry.png`. To choose a writable output directory:

```sh
MAKEFUN_OUTPUT_DIR=/tmp/fridge-out python3 main.py
```

For a separate review thumbnail at `/tmp/fridge-thumb.png`, add `--thumbnail`. The artwork is drawn by an original standard-library rasterizer at twice the final resolution, then box-filtered. PNG encoding uses RGB scanlines with filter 0 and zlib compression. No fonts, external assets, randomness, clock access, or network calls are used. The program checks image dimensions and the 1 MiB size limit before writing.

MIT licensed; see LICENSE.
