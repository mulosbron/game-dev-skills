extends Node2D
## Six 2D enemy death styles on one tick clock. Node origin = the enemy's feet.
## Child Sprite2D (given in `sprite`) uses enemy_death.gdshader.
## Numbers come from references/timing-and-math.md (60 ticks/s, 32 px sprite).

signal finished

enum Style { ANIMATION, POOF, KNOCKDOWN, DISSOLVE, SINK, GHOST }

const EPS := 1.0e-6
const TIP_DEG := [15.0, 35.0, 60.0, 90.0]

@export var style: Style = Style.POOF
@export var sprite: Sprite2D
@export var sprite_height := 32.0       ## visible height in px; all distances scale with it
@export var direction := 1.0            ## +1 falls to the right, -1 to the left
@export var hit_point := Vector2.ZERO   ## dissolve origin, texture pixels
@export var death_frames := Vector2i(0, 0)  ## ANIMATION: first and last sheet frame

var age := 0.0
var done := false
var dust: Array = []      # [position, birth]
var embers: Array = []    # [position, velocity, birth, life]

var _running := false
var _rest := Vector2.ZERO
var _size := Vector2.ZERO
var _fx: Node2D
var _pixels: Array = []   # dissolve: [position in texture, value]
var _next_ember := 0
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_fx = Node2D.new()
	_fx.z_index = 1
	add_child(_fx)
	_fx.draw.connect(_draw_fx)


static func tick(t: float) -> int:
	return int(t * 60.0 + EPS)


static func steps(t: float, size: float) -> int:
	return int(t / size + EPS)


func unit() -> float:
	return sprite_height / 32.0


func start(seed_value: int = 1) -> void:
	if _running:
		return
	_running = true
	done = false
	age = 0.0
	dust.clear()
	embers.clear()
	_next_ember = 0
	_rng.seed = seed_value
	_size = sprite.texture.get_size() / Vector2(sprite.hframes, sprite.vframes)
	_rest = sprite.position
	sprite.material = sprite.material.duplicate()   # never share uniforms between enemies
	_param("floor_y", global_position.y)
	_param("clip_floor", style == Style.SINK)
	if style == Style.DISSOLVE:
		_prepare_dissolve()
	apply(0.0)


func _physics_process(delta: float) -> void:
	if _running and not done:
		advance(delta)


func advance(delta: float) -> void:
	age += delta
	apply(age)
	if done:
		finished.emit()


## Pose everything for a given time. Safe to call directly from tests.
func apply(t: float) -> void:
	age = t
	match style:
		Style.ANIMATION: _animation(t)
		Style.POOF: _poof(t)
		Style.KNOCKDOWN: _knockdown(t)
		Style.DISSOLVE: _dissolve(t)
		Style.SINK: _sink(t)
		Style.GHOST: _ghost(t)
	if _fx != null:
		_fx.queue_redraw()


func _animation(t: float) -> void:
	var frame := mini(death_frames.x + steps(t, 0.075), death_frames.y)
	sprite.frame = frame
	if frame == death_frames.y and dust.is_empty():
		_add_dust(t, Vector2(direction * _size.x * 0.25, 0.0))
	var alpha := 1.0 - clampf((t - 0.92) / 0.26, 0.0, 1.0)
	_param("opacity", alpha)
	done = t >= 0.92 + 0.26 - EPS


func _poof(t: float) -> void:
	sprite.visible = t < 0.36 - EPS
	_param("flash", 1.0 if sprite.visible and (tick(t) / 4) % 2 == 0 else 0.0)
	done = t >= 0.36 + 0.62 - EPS


func _knockdown(t: float) -> void:
	var step := mini(steps(t, 0.05), TIP_DEG.size() - 1)
	var angle := deg_to_rad(TIP_DEG[step])
	var half_y := absf(_size.x / 2.0 * sin(angle)) + absf(_size.y / 2.0 * cos(angle))
	var flat := step == TIP_DEG.size() - 1
	var lift := 1.0 * unit() if flat and tick(t) < 12 else 0.0
	var sink := 3.0 * unit() if flat else 0.0
	sprite.rotation = angle * direction
	sprite.position = Vector2(_rest.x, -half_y + sink - lift)
	if flat and dust.is_empty():
		_add_dust(t, Vector2(direction * _size.y * 0.5, 0.0))
	var blink_off := t >= 0.60 - EPS and (tick(t - 0.60) / 4) % 2 == 1
	sprite.visible = t < 1.04 - EPS and not blink_off
	done = t >= 1.04 - EPS and _dust_over(t)


func _prepare_dissolve() -> void:
	var image := sprite.texture.get_image()
	var opaque: Array[Vector2] = []
	var low := INF
	var high := 0.0
	for y in image.get_height():
		for x in image.get_width():
			if image.get_pixel(x, y).a > 0.0:
				var p := Vector2(x, y)
				opaque.append(p)
				low = minf(low, p.distance_to(hit_point))
				high = maxf(high, p.distance_to(hit_point))
	_pixels.clear()
	for p in opaque:
		var noise := 0.85 * _hash(Vector2i(p / 3.0) + Vector2i(17, 31)) + 0.15 * _hash(Vector2i(p))
		var reach := (p.distance_to(hit_point) - low) / maxf(high - low, 1.0e-5)
		if _rng.randi_range(1, 14) == 1:
			_pixels.append([p, 0.3 * noise + 0.7 * reach])
	_pixels.sort_custom(func(a, b): return a[1] < b[1])
	_param("hit_point", hit_point)
	_param("dist_min", low)
	_param("dist_max", high)


func _dissolve(t: float) -> void:
	var threshold := t / 0.38 * 1.24 - 0.12
	_param("threshold", threshold)
	while _next_ember < _pixels.size() and _pixels[_next_ember][1] <= threshold:
		var at: Vector2 = _pixels[_next_ember][0] - _size / 2.0 + sprite.position
		var velocity := Vector2(_rng.randf_range(-4.0, 4.0), -_rng.randf_range(12.0, 24.0)) * unit()
		embers.append([at, velocity, t, _rng.randf_range(0.30, 0.55)])
		_next_ember += 1
	var alive := embers.any(func(e): return t - e[2] < e[3])
	done = threshold >= 1.12 - EPS and _next_ember >= _pixels.size() and not alive


func _sink(t: float) -> void:
	var k := unit()
	var drop := roundf(-150.0 * k * t + 0.5 * 1400.0 * k * t * t)
	sprite.position = _rest + Vector2(0.0, drop)
	if t >= 2.0 * 150.0 / 1400.0 - EPS and dust.is_empty():
		_add_dust(t, Vector2(-_size.x / 2.0, 0.0))
		_add_dust(t, Vector2(_size.x / 2.0, 0.0))
	sprite.visible = drop < sprite_height
	done = not sprite.visible and _dust_over(t)


func _ghost(t: float) -> void:
	var k := minf(t / 0.06, 1.0)
	var v := clampf((t - 0.06) / 0.42, 0.0, 1.0)
	_param("ghost", k)
	_param("opacity", (1.0 - 0.4 * k) * (1.0 - pow(v, 1.3)))
	sprite.position = _rest + Vector2(0.0, -roundf(34.0 * unit() * pow(v, 1.6)))
	done = v >= 1.0 - EPS


func _add_dust(t: float, at: Vector2) -> void:
	dust.append([at, t])


func _dust_over(t: float) -> bool:
	return not dust.is_empty() and dust.all(func(d): return t - d[1] >= 0.25 - EPS)


func _draw_fx() -> void:
	var k := unit()
	for d in dust:
		var p: float = (age - d[1]) / 0.25
		if p >= 0.0 and p < 1.0:
			for side in [-1.0, 1.0]:
				_fx.draw_circle(d[0] + Vector2(side * (2.0 + 6.0 * p) * k, -3.0 * p * k),
						2.0 * k * (1.0 - p), Color(0.82, 0.78, 0.70))
	for e in embers:
		var lived: float = age - e[2]
		if lived >= 0.0 and lived < e[3]:
			_fx.draw_rect(Rect2((e[0] + e[1] * lived).floor(), Vector2.ONE), Color.WHITE)
	if style == Style.POOF:
		_draw_smoke(age - 0.36)


## Seven lumps that pop in, drift up and shrink away one after another.
func _draw_smoke(t: float) -> void:
	if t < 0.0 or t >= 0.62:
		return
	var k := unit()
	var p := t / 0.62
	var grow := minf(p / 0.18, 1.0)
	var centre := Vector2(0.0, -sprite_height / 2.0 - 7.0 * k * p)
	for i in 7:
		var angle := TAU * i / 6.0
		var offset := Vector2.ZERO if i == 6 else Vector2(cos(angle), sin(angle)) * 8.0 * k
		var from := 0.35 + 0.08 * ((i * 3) % 7)
		var keep := 1.0 - clampf((p - from) / maxf(1.0 - from, 0.01), 0.0, 1.0)
		var radius := (9.0 if i == 6 else 7.0) * k * grow * keep
		if radius >= 0.5:
			_fx.draw_circle(centre + offset, radius + roundf(k), Color(0.25, 0.22, 0.28))
			_fx.draw_circle(centre + offset, radius, Color(0.93, 0.92, 0.95))


static func _hash(p: Vector2i) -> float:
	var h := (p.x * 374761393 + p.y * 668265263) & 0x7fffffff
	h = ((h ^ (h >> 13)) * 1274126177) & 0x7fffffff
	return float(h % 100000) / 100000.0


func _param(key: String, value: Variant) -> void:
	(sprite.material as ShaderMaterial).set_shader_parameter(key, value)
