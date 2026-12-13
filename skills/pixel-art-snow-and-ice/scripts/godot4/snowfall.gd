extends Node2D
## Add to a screen-space CanvasLayer for top-down snowfall at game-pixel scale.

const COUNTS := [150, 105, 40]
const SPEEDS := [24.0, 34.0, 48.0]
const STOP_TIMES := [14.5, 15.5, 16.2]
const INKS := [Color("#cdd6e8"), Color("#f0f4fc"), Color.WHITE]

@export var seed := 42
@export var autoplay := false
@export_range(0.0, 8.0) var density := 1.0
@export var wind_speed := 4.0

class Flake:
	var layer: int
	var speed: float
	var x: float
	var landing: float
	var launch: float
	var stop: float
	var phase: float
	var frequency: float
	var amplitude: float
	var fall: float
	var rest: float

var elapsed := 0.0
var _flakes: Array[Flake] = []
var _area := Vector2.ZERO
var _wind_down_at := INF
var _active := false


func _ready() -> void:
	set_process(false)
	if autoplay:
		start()


func start() -> void:
	elapsed = 0.0
	_wind_down_at = INF
	_active = true
	_build(get_viewport_rect().size)
	set_process(true)
	queue_redraw()


func stop() -> void:
	# In-flight flakes get to land; no new cycle can start after this point.
	_wind_down_at = elapsed


func clear() -> void:
	_active = false
	_flakes.clear()
	set_process(false)
	queue_redraw()


func _build(size: Vector2) -> void:
	_area = size
	_flakes.clear()
	if size.x <= 0.0 or size.y < 1.0:
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = seed
	for layer in range(COUNTS.size()):
		var count := roundi(COUNTS[layer] * maxf(density, 0.0) * size.x * size.y / 57600.0)
		for index in range(count):
			var flake := Flake.new()
			flake.layer = layer
			flake.speed = SPEEDS[layer] * rng.randf_range(0.85, 1.15)
			flake.x = rng.randf() * size.x
			flake.landing = rng.randf_range(minf(18.0, size.y - 1.0), size.y - 1.0)
			flake.launch = rng.randf() * 1.1 * (size.y + 4.0) / flake.speed
			flake.stop = STOP_TIMES[layer] + rng.randf_range(-1.5, 0.8)
			flake.phase = rng.randf() * TAU
			flake.frequency = rng.randf_range(0.3, 0.7)
			flake.amplitude = rng.randf_range(1.5, 4.0)
			flake.fall = (flake.landing + 2.0) / flake.speed
			flake.rest = 0.0 if rng.randi_range(0, 2) == 0 else 0.55
			_flakes.append(flake)


func _process(delta: float) -> void:
	elapsed += delta
	var size := get_viewport_rect().size
	if size != _area:
		_build(size)
	var pending := false
	for flake in _flakes:
		if _can_draw_again(flake):
			pending = true
			break
	if not pending:
		clear()
		return
	queue_redraw()


func _can_draw_again(flake: Flake) -> bool:
	var cutoff := minf(flake.stop, _wind_down_at)
	var cycle := flake.fall + flake.rest
	if cutoff < flake.launch:
		return false
	var final_cycle := floori((cutoff - flake.launch) / cycle)
	return elapsed < flake.launch + (final_cycle + 1) * cycle


func _draw() -> void:
	if not _active:
		return
	for flake in _flakes:
		var age := elapsed - flake.launch
		if age < 0.0:
			continue
		var cycle := flake.fall + flake.rest
		var index := floori(age / cycle)
		var phase_time := age - index * cycle
		if flake.launch + index * cycle > minf(flake.stop, _wind_down_at):
			continue

		var fall_time := minf(phase_time, flake.fall)
		var sway := flake.amplitude * sin(flake.phase + fall_time * flake.frequency * TAU)
		var x := fposmod(flake.x + 37.0 * index + wind_speed * fall_time + sway, _area.x)
		var y := -2.0 + flake.speed * fall_time
		var width := 2.0 if flake.layer == 2 and phase_time < flake.fall else 1.0
		draw_rect(Rect2(floorf(x), floorf(y), width, width), INKS[flake.layer])
