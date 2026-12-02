class_name BoidsFacing
extends RefCounted

## Hysteresis-stabilized horizontal facing and 3-angle pitch selector (-15, 0, +15 deg).
## Prevents mid-turn sprite flickering on small (10-11 px) pixel art sprites.

var facing: PackedInt32Array     # +1 = right, -1 = left
var hold_ticks: PackedInt32Array
var pitch: PackedInt32Array      # -15, 0, or +15 degrees
var flip_vx_threshold: float = 6.0
var min_hold_ticks: int = 12


func _init(n: int, vx_init: PackedFloat64Array, flip_threshold: float = 6.0, hold: int = 12) -> void:
	flip_vx_threshold = flip_threshold
	min_hold_ticks = hold
	facing.resize(n)
	hold_ticks.resize(n)
	pitch.resize(n)
	for i in n:
		facing[i] = 1 if vx_init[i] >= 0.0 else -1
		hold_ticks[i] = 0
		pitch[i] = 0


func update(vx: PackedFloat64Array, vy: PackedFloat64Array) -> int:
	var flips := 0
	var n := facing.size()
	for i in n:
		if hold_ticks[i] > 0:
			hold_ticks[i] -= 1
		if hold_ticks[i] == 0 and vx[i] * float(facing[i]) < -flip_vx_threshold:
			facing[i] = -facing[i]
			hold_ticks[i] = min_hold_ticks
			flips += 1

		# Heading angle relative to facing direction (y-down: positive = nose down)
		var theta := rad_to_deg(atan2(vy[i], maxf(absf(vx[i]), 1e-6)))
		var cur := pitch[i]
		# Halfway is +/- 7.5 deg; hysteresis is 4 deg past halfway (+/- 11.5 outward, +/- 3.5 inward)
		if cur == 0:
			if theta > 11.5:
				pitch[i] = 15
			elif theta < -11.5:
				pitch[i] = -15
		elif cur == 15:
			if theta < -11.5:
				pitch[i] = -15
			elif theta < 3.5:
				pitch[i] = 0
		else: # cur == -15
			if theta > 11.5:
				pitch[i] = 15
			elif theta > -3.5:
				pitch[i] = 0
	return flips
