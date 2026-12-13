extends Node2D
## Draws one of the pixel-art overlays in its own sprite-relative layer.

var _bounds := Rect2()
var _tick := 0
var _bubble := false


func display(bounds: Rect2, tick: int, bubble: bool) -> void:
	_bounds = bounds
	_tick = tick
	_bubble = bubble
	show()
	queue_redraw()


func _draw() -> void:
	var middle := _bounds.get_center()
	if _bubble:
		var full := floori(maxf(_bounds.size.x, _bounds.size.y) / 2.0) + 3
		var radius := roundi(full * lerpf(0.6, 1.0, smoothstep(0.0, 7.0, _tick)))
		_draw_bubble(middle.round(), radius)
		return
	for index in 4:
		var angle := TAU * (_tick / 48.0 + index / 4.0)
		var height := sin(angle)
		if (height > 0.0) == show_behind_parent:
			continue
		var orbit := Vector2(cos(angle) * 25.0, height * 9.0)
		var reach := 4 if (floori(_tick / 6.0) + index) % 2 == 0 else 3
		_draw_star((middle + orbit).floor(), reach)


func _draw_bubble(origin: Vector2, radius: int) -> void:
	for y in range(-radius, radius + 1):
		for x in range(-radius, radius + 1):
			var unit := Vector2(x, y)
			var distance := unit.length()
			if distance >= radius + 0.5:
				continue
			var color := Color8(170, 230, 255, 45)
			if distance >= radius - 0.5:
				color = Color8(240, 252, 255, 235)
			elif distance >= radius - 1.5:
				color = Color8(150, 220, 255, 150)
			var angle := fposmod(rad_to_deg(unit.angle()), 360.0)
			if absf(distance - (radius - 4.0)) < 0.6 and (angle > 200 and angle < 250 or angle > 258 and angle < 266):
				color = Color8(255, 255, 255, 220)
			_pixel(origin + unit, color)


func _draw_star(origin: Vector2, reach: int) -> void:
	for y in range(-reach, reach + 1):
		for x in range(-reach, reach + 1):
			var major := maxi(absi(x), absi(y))
			var minor := mini(absi(x), absi(y))
			if major + 2 * minor > reach:
				continue
			var color := Color8(255, 214, 64)
			if major + 2 * minor == reach:
				color = Color8(60, 40, 20)
			elif major <= 1:
				color = Color8(255, 255, 235)
			_pixel(origin + Vector2(x, y), color)


func _pixel(point: Vector2, color: Color) -> void:
	draw_rect(Rect2(point, Vector2.ONE), color)
