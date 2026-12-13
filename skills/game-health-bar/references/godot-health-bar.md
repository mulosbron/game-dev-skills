# Godot 4 Reference Implementation (`health_bar.gd`)

Attach this script to a `Control` node sized to your existing HUD bar, then call `damage(amount)` and `heal(amount)`. Every trick is exposed as an `@export` setting and can be disabled with `0.0` (or `false`).

```gdscript
extends Control
class_name JuicyHealthBar

## All seven stackable health bar tricks in one Control script.
## Set any timing or threshold to 0.0 (or false) to disable that trick.

@export_group("Health")
@export var max_hp: float = 100.0
@export var hp: float = 100.0

@export_group("Tricks")
@export var drain_time: float = 0.5        ## Ignored when trail_time > 0
@export var trail_hold: float = 0.2
@export var trail_time: float = 0.25
@export var shake_time: float = 0.3
@export var shake_px_at_1160: float = 28.0 ## Auto-scaled to control width
@export var flash_time: float = 0.07
@export var heal_delay: float = 0.15
@export var heal_time: float = 0.5
@export var use_health_color: bool = true
@export var low_hp_at: float = 0.25
@export var pulse_hz: float = 2.5
@export var sliver_hp: float = 40.0        ## Set to 0.0 if bar displays HP numbers
@export var sliver_width: float = 0.10     ## Set to 0.0 to disable sliver

@export_group("Appearance")
@export var frame_px_at_134: float = 8.0
@export var color_frame: Color = Color(22.0 / 255.0, 14.0 / 255.0, 26.0 / 255.0)
@export var color_empty: Color = Color(58.0 / 255.0, 28.0 / 255.0, 40.0 / 255.0)
@export var color_fill: Color = Color(228.0 / 255.0, 52.0 / 255.0, 60.0 / 255.0)
@export var color_green: Color = Color(84.0 / 255.0, 196.0 / 255.0, 84.0 / 255.0)
@export var color_yellow: Color = Color(242.0 / 255.0, 184.0 / 255.0, 52.0 / 255.0)
@export var color_trail: Color = Color(255.0 / 255.0, 236.0 / 255.0, 186.0 / 255.0)
@export var color_heal: Color = Color(250.0 / 255.0, 250.0 / 255.0, 246.0 / 255.0)
@export var color_pulse_frame: Color = Color(255.0 / 255.0, 64.0 / 255.0, 72.0 / 255.0)
@export var color_pulse_fill: Color = Color(255.0 / 255.0, 150.0 / 255.0, 150.0 / 255.0)

## Readable state (pulse is 0..1 for screen vignette or heartbeat audio)
var fill: float = 1.0
var trail: float = 1.0
var heal_to: float = 1.0
var shake: Vector2 = Vector2.ZERO
var pulse: float = 0.0

var _from: float = 1.0
var _trail_from: float = 1.0
var _since_hit: float = 999.0
var _since_heal: float = 999.0
var _low_time: float = -1.0


func _ready() -> void:
	reset_to_current_hp()


func reset_to_current_hp() -> void:
	var f := bar_fraction(hp)
	fill = f
	trail = f
	heal_to = f
	_from = f
	_trail_from = f
	_since_hit = 999.0
	_since_heal = 999.0
	_low_time = -1.0
	shake = Vector2.ZERO
	pulse = 0.0
	queue_redraw()


func bar_fraction(value: float) -> float:
	var h := clampf(value, 0.0, max_hp)
	if max_hp <= 0.0:
		return 0.0
	if sliver_width <= 0.0 or sliver_hp <= 0.0 or sliver_hp >= max_hp:
		return h / max_hp
	# The last sliver_hp points keep a visible stub; the rest share the remaining width.
	var stub := minf(h, sliver_hp) / sliver_hp
	var rest := maxf(h - sliver_hp, 0.0) / (max_hp - sliver_hp)
	return stub * sliver_width + rest * (1.0 - sliver_width)


func damage(amount: float) -> void:
	if amount <= 0.0 or hp <= 0.0:
		return
	hp = clampf(hp - amount, 0.0, max_hp)
	_trail_from = trail if trail_time > 0.0 else fill
	_from = fill
	heal_to = minf(heal_to, bar_fraction(hp))
	_since_hit = 0.0


func heal(amount: float) -> void:
	hp = minf(hp + amount, max_hp)
	_from = fill
	heal_to = bar_fraction(hp)
	_since_heal = 0.0


func _process(delta: float) -> void:
	advance(delta)
	queue_redraw()


func advance(delta: float) -> void:
	_since_hit += delta
	_since_heal += delta
	var target := bar_fraction(hp)

	if _since_heal < _since_hit and heal_time > 0.0:
		var h := smoothstep(0.0, 1.0, (_since_heal - heal_delay) / heal_time)
		fill = lerpf(_from, target, h)
	elif target < fill and drain_time > 0.0 and trail_time <= 0.0:
		var u := minf(_since_hit / drain_time, 1.0)
		fill = lerpf(_from, target, 1.0 - pow(1.0 - u, 1.4))
	else:
		fill = target

	var caught_up := 1.0
	if trail_time > 0.0:
		caught_up = smoothstep(0.0, 1.0, (_since_hit - trail_hold) / trail_time)
	trail = maxf(lerpf(_trail_from, fill, caught_up), fill)
	heal_to = maxf(heal_to, fill)

	shake = Vector2.ZERO
	if shake_time > 0.0 and shake_px_at_1160 > 0.0 and _since_hit < shake_time:
		var scale_x := (size.x / 1160.0) if size.x > 0.0 else 1.0
		var amp := shake_px_at_1160 * scale_x
		var d := pow(1.0 - _since_hit / shake_time, 1.5)
		var t := _since_hit * TAU
		shake = Vector2(amp * d * cos(t * 12.0), (amp / 3.0) * d * sin(t * 9.0))

	if low_hp_at > 0.0 and pulse_hz > 0.0 and fill < low_hp_at and hp > 0.0:
		_low_time = 0.0 if _low_time < 0.0 else _low_time + delta
		pulse = smoothstep(0.0, 1.0, _low_time / 0.15) * (0.5 - 0.5 * cos(_low_time * TAU * pulse_hz))
	else:
		_low_time = -1.0
		pulse = 0.0


func current_fill_color() -> Color:
	if flash_time > 0.0 and _since_hit < flash_time:
		return Color.WHITE
	var base := color_fill
	if use_health_color:
		var p := fill * 100.0
		if p >= 50.0:
			base = color_green
		elif p >= 25.0:
			var t := smoothstep(0.0, 1.0, (50.0 - p) / 6.0)
			base = color_green.lerp(color_yellow, t)
		else:
			var t := smoothstep(0.0, 1.0, (25.0 - p) / 6.0)
			base = color_yellow.lerp(color_fill, t)
	return base.lerp(color_pulse_fill, 0.35 * pulse)


func _draw() -> void:
	var outer := Rect2(shake, size)
	var border := maxf(1.0, roundf(frame_px_at_134 * (size.y / 134.0))) if size.y > 0.0 else 2.0
	var inner := outer.grow(-border)

	var frame_col := color_frame.lerp(color_pulse_frame, pulse)
	draw_rect(outer, frame_col)
	draw_rect(inner, color_empty)

	if trail > 0.0:
		draw_rect(Rect2(inner.position, Vector2(inner.size.x * trail, inner.size.y)), color_trail)
	if heal_to > 0.0:
		draw_rect(Rect2(inner.position, Vector2(inner.size.x * heal_to, inner.size.y)), color_heal)
	if fill > 0.0:
		draw_rect(Rect2(inner.position, Vector2(inner.size.x * fill, inner.size.y)), current_fill_color())
```
