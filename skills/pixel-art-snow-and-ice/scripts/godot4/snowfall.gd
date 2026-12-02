extends Node2D
class_name PixelSnowfall
## 3-depth top-down landing snowfall for 2D pixel art (Godot 4.x).
## Flakes enter from above the screen, land on individual depth rows, rest 0.55 s,
## and stop spawning after their stop time so the sky clears cleanly.

@export var screen_size := Vector2i(320, 180)
@export var seed_value: int = 42
@export var t: float = 0.0:
	set(value):
		t = value
		queue_redraw()

const LAYERS := [
	{"count": 150, "speed": 24.0, "size": 1, "color": Color("#cdd6e8"), "stop": 14.5},
	{"count": 105, "speed": 34.0, "size": 1, "color": Color("#f0f4fc"), "stop": 15.5},
	{"count": 40,  "speed": 48.0, "size": 2, "color": Color("#ffffff"), "stop": 16.2},
]

var _flakes: Array[Dictionary] = []

func _ready() -> void:
	rebuild()

func rebuild() -> void:
	_flakes.clear()
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value + 909
	var w := float(screen_size.x)
	var h := float(screen_size.y)

	for layer in LAYERS:
		var base_speed: float = layer["speed"]
		var sz: int = layer["size"]
		var col: Color = layer["color"]
		var base_stop: float = layer["stop"]
		for _i in range(layer["count"]):
			var spd := base_speed * rng.randf_range(0.85, 1.15)
			_flakes.append({
				"speed": spd,
				"size": sz,
				"color": col,
				"sway_amp": rng.randf_range(1.5, 4.0),
				"sway_freq": rng.randf_range(0.3, 0.7),
				"phase": rng.randf_range(0.0, TAU),
				"base_x": rng.randf_range(0.0, w),
				"land_y": rng.randf_range(18.0, maxf(19.0, h - 1.0)),
				"start": rng.randf_range(0.0, 1.1 * (h + 4.0) / spd),
				"stop": base_stop + rng.randf_range(-1.5, 0.8),
				"vanishes": rng.randf() < (1.0 / 3.0),
			})

func _draw() -> void:
	if t <= 0.0:
		return
	var w := float(screen_size.x)
	var h := float(screen_size.y)
	for f in _flakes:
		var start: float = f["start"]
		if t < start:
			continue
		var spd: float = f["speed"]
		var land_y: float = f["land_y"]
		var fall_time := (land_y + 2.0) / spd
		var rest_time := 0.0 if f["vanishes"] else 0.55
		var cycle := fall_time + rest_time
		var k := int(floor((t - start) / cycle))
		var t0 := start + float(k) * cycle
		if t0 > f["stop"]:
			continue
		var dt := t - t0
		var x0 := fposmod(float(f["base_x"]) + 37.0 * float(k), w)
		if dt < fall_time:
			var fx := fposmod(x0 + 4.0 * dt + float(f["sway_amp"]) * sin(TAU * float(f["sway_freq"]) * dt + float(f["phase"])), w)
			var fy := -2.0 + spd * dt
			if fy >= 0.0 and fy < h:
				var sz: int = f["size"]
				draw_rect(Rect2(floor(fx), floor(fy), sz, sz), f["color"])
		elif rest_time > 0.0:
			var fx := fposmod(x0 + 4.0 * fall_time + float(f["sway_amp"]) * sin(TAU * float(f["sway_freq"]) * fall_time + float(f["phase"])), w)
			if land_y >= 0.0 and land_y < h:
				draw_rect(Rect2(floor(fx), floor(land_y), 1, 1), f["color"])
