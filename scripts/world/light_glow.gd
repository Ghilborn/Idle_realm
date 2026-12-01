class_name LightGlow
extends PointLight2D
## One light in the dark: a real 2D light (it brightens what it falls on, the ground, trees and
## walls round it, rather than painting a glow on top), warm and softly fading out, flickering
## for flames. A child of whatever gives the light. Lighting turns it up at night, down by day,
## and switches off those far from the camera.

var radius := 120.0
var base_energy := 1.0
var flicker := 0.0
## Glow kept even by day (0 = a plain night light): magical lights that read in daylight too.
var day_floor := 0.0
var _seed := 0.0
## Lights reach this much further than their nominal radius (and fade over the extra).
const RANGE := 1.6


func setup(r: float, c: Color, off: Vector2, flick: float, energy_at_night: float) -> void:
	radius = r
	color = c
	offset = off
	position = off
	offset = Vector2.ZERO
	flicker = flick
	base_energy = energy_at_night
	_seed = randf() * 10.0
	texture = Lighting.glow_texture()
	texture_scale = r * RANGE / 64.0  # the texture is 128 px across
	blend_mode = Light2D.BLEND_MODE_ADD
	shadow_enabled = false
	energy = 0.0
	enabled = false


func update_light(night: float, t: float) -> void:
	var n := maxf(night, day_floor)
	if n <= 0.02:
		enabled = false
		return
	enabled = true
	var wob := 1.0 + flicker * (0.6 * sin(t * 9.0 + _seed) + 0.4 * sin(t * 23.0 + _seed * 2.0))
	energy = base_energy * n * wob
