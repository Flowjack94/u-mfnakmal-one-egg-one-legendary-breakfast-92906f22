# One Egg, One Legendary Breakfast

![rank](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/Flowjack94/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/rank.svg)
![reward](https://make.fun/badge/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/Flowjack94/u-mfnakmal-one-egg-one-legendary-breakfast-92906f22/reward.svg)

## The dish: "The Golden Nest"

One egg, stretched as far as a kitchen can stretch it. A single
sunny-side-up egg — glossy golden yolk, just-set white — crowns a crispy
potato-rosti nest shredded from the last potatoes in the cupboard. Two
crispy bacon strips drape over the nest, a roasted tomato wedge adds
colour and juice, and chopped parsley finishes it. Steam still rises.
Coffee waits, soft in the background, because a legendary breakfast
deserves a slow morning.

## How it works

`main.py` is pure Python stdlib (no PIL, no network, no external files).
It draws the whole photograph procedurally — radial gradients for the
yolk and plate, shredded-roti texture, gloss highlights, steam wisps,
warm morning light on a wooden table — and writes one PNG to
`$MAKEFUN_OUTPUT_DIR/entry.png` (1024x1024, under 1 MiB).

Run it:

```sh
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
```
