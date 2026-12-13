extends Node2D
class_name GrassTuftReader
## Reads trail canvas image on CPU for grass pressure, lean slope, and spring recovery.

@export var spring_hz: float = 1.6
@export var damping_ratio: float = 0.28
@export var drop_time: float = 0.08
@export var max_lean_px: float = 7.0
@export var flat_height_ratio: float = 0.55

var press: float = 0.0
var press_vel: float = 0.0
var lean_px: float = 0.0

func update_from_canvas(img: Image, origin: Vector2i, dt: float) -> void:
	var base := Vector2i(global_position) - origin
	var w := img.get_width()
	var h := img.get_height()

	# Sample max over 11 px wide x 8 rows (base_y - 6 to base_y + 1)
	var max_val: float = 0.0
	for dy in range(-6, 2):
		var py := base.y + dy
		if py < 0 or py >= h:
			continue
		for dx in range(-5, 6):
			var px := base.x + dx
			if px >= 0 and px < w:
				max_val = max(max_val, img.get_pixel(px, py).r)

	var target_press := smoothstep(0.02, 0.17, max_val) # level 5 -> 44

	if target_press > press:
		press = min(target_press, press + dt / drop_time)
		press_vel = 0.0
	else:
		# Damped spring recovery
		var omega := TAU * spring_hz
		var accel := -omega * omega * (press - target_press) - 2.0 * damping_ratio * omega * press_vel
		press_vel += accel * dt
		press = max(-0.18, press + press_vel * dt)

	# Horizontal slope for lean direction
	var left_v := _sample_blur(img, base.x - 2, base.y, w, h)
	var right_v := _sample_blur(img, base.x + 2, base.y, w, h)
	var slope := (right_v - left_v) / 4.0
	var lean_target := clampf(slope * 140.0, -max_lean_px, max_lean_px)
	lean_px = lerpf(lean_px, lean_target, min(1.0, dt * 12.0))

	# Apply simple visual transform (replace with row-shift shader for pixel-art fidelity)
	scale.y = lerpf(1.0, flat_height_ratio, clampf(press, -0.18, 1.0))
	skew = deg_to_rad(lean_px * 4.0 * max(0.0, press))
	modulate = Color(0.85, 0.85, 0.85) if press > 0.5 else Color.WHITE

func _sample_blur(img: Image, cx: int, cy: int, w: int, h: int) -> float:
	var sum := 0.0
	var count := 0
	for dy in range(-1, 2):
		var py := cy + dy
		if py < 0 or py >= h:
			continue
		for dx in range(-3, 4):
			var px := cx + dx
			if px >= 0 and px < w:
				sum += img.get_pixel(px, py).r
				count += 1
	return sum / max(1, count)
