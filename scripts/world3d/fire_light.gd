class_name FireLight
## How the light of a fire lives (owner, 2026-12-27: all light in the game comes from fire, and flickers like the torch of the reference
## GIF). Measured there: the light beats about two to four times a second and unevenly, all it falls on together; its strength is spread by
## 0.10 to 0.13 round its mean, with short peaks of a quarter more. The radius of the pool changes by 5% each way (the owner's number), and
## shadows move a little; nothing runs along the ground. One rule for every light of the 3D view, and the flames that belong to them.

const OPEN := 0.17  # (the grass, which takes strong light softly, then shows about 0.10) how far the strength of an open fire is spread: brazier, torch, hearth, campfire
const GLASS := 0.05  # a flame behind glass, a candle, a window: never further than this from its mean
const REACH := 0.05  # of the radius, either way


## The beat of one flame, spread by 1 round 0. `dice`: the flame's own number, each burns by itself.
static func beat(t: float, dice: float) -> float:
	var o := dice * 37.7
	return (noise(t * 7.4 + o) * 0.72 + noise(t * 2.7 + o * 1.7 + 11.0) * 0.52 + noise(t * 12.5 + o * 2.3 + 47.0) * 0.30) * 2.15


## The strength of a fire at the time `t` in seconds, about 1.
static func at(t: float, dice: float, open := true) -> float:
	var b := beat(t, dice)
	if not open:
		return 1.0 + GLASS * clampf(b * 0.6, -1.0, 1.0)
	return clampf(1.0 + OPEN * (b + 0.16 * (b * b - 1.0)), 0.68, 1.55)  # (peaks are higher than lows are deep)


## The radius of its pool, about 1.
static func size(t: float, dice: float) -> float:
	return 1.0 + REACH * clampf(beat(t, dice) * 0.6, -1.0, 1.0)


## What is no fire (magic) glows as calmly as the 2D game has it.
static func calm(t: float, dice: float, much: float) -> float:
	return 1.0 + much * clampf(beat(t * 0.6, dice) * 0.6, -1.0, 1.0)


## Where the flame stands now, -1 to 1 each way (LightGrid.SHAKE): only its shadows follow.
static func shake(t: float, dice: float) -> Vector2:
	return Vector2(noise(t * 2.1 + dice * 23.1) * 0.75 + noise(t * 4.7 + dice * 9.7 + 5.0) * 0.25, noise(t * 1.9 + dice * 41.3 + 19.0) * 0.75 + noise(t * 4.3 + dice * 13.9 + 31.0) * 0.25)


## Is a light with this colour a fire? (Magic glows as calmly as the 2D game has it.)
static func is_fire(colour: Color) -> bool:
	return colour.r >= colour.g and colour.g - colour.b >= 0.15


## Smooth, never the same again for hours, -1 to 1.
static func noise(x: float) -> float:
	var i := floorf(x)
	var f := x - i
	f = f * f * (3.0 - 2.0 * f)
	return lerpf(_dice(i), _dice(i + 1.0), f)


static func _dice(i: float) -> float:
	return fposmod(sin(i * 12.9898) * 43758.5453, 1.0) * 2.0 - 1.0
