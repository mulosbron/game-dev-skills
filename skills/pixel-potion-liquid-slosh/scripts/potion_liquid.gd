extends Sprite2D
## Whole-pixel liquid that sloshes inside a pixel-art bottle.
##
## Call setup() once with the empty bottle image, the interior mask (white = liquid
## may be here), six colors and a fill fraction. Then just move this node: the
## liquid reacts to the node's own acceleration, so drag/inventory code needs no
## changes. Numbers and reasoning: reference/algorithm.md.

const TILT_HZ := 1.55
const TILT_DAMP := 0.11
const LEAN_ACCEL := 2600.0   ## px/s^2 of sideways acceleration for a 45 degree lean
const MAX_TILT := 0.85       ## rad, soft limit
const BOB_HZ := 3.1
const BOB_DAMP := 0.10
const BOB_PUSH := 0.2
const SUBSTEPS := 4
const FLAT_LEAN_PX := 0.55
const FLAT_BOB_PX := 0.5
const SEARCH_STEPS := 24
const BUBBLES := 6

@export var enabled := true
@export var art_scale := 1.0   ## world units per art pixel (positions are divided by this)

## Colors by role: body, dark, light, surface, back, bubble.
var colors := {
	"body": Color8(200, 40, 60), "dark": Color8(130, 20, 45), "light": Color8(240, 90, 100),
	"surface": Color8(255, 170, 170), "back": Color8(150, 30, 50), "bubble": Color8(255, 210, 210),
}

var lean := 0.0
var lean_speed := 0.0
var bob := 0.0
var bob_speed := 0.0

var _bottle: Image
var _canvas: Image
var _tex: ImageTexture
var _cells: PackedVector2Array = PackedVector2Array()  # mask pixel centers
var _in_mask := {}                                     # Vector2i -> true
var _target := 0
var _mid_x := 0.0
var _half_w := 0.0
var _height := 0
var _bubble_seed: Array = []
var _time := 0.0
var _prev_pos := Vector2.ZERO
var _prev_vel := Vector2.ZERO
var _fresh := true
var _highlight: Array[Vector2i] = []
var last_liquid: Array[Vector2i] = []


func setup(bottle: Image, mask: Image, palette: Dictionary = {}, fill := 0.6) -> void:
	_bottle = bottle.duplicate()
	_bottle.convert(Image.FORMAT_RGBA8)
	for k in palette:
		colors[k] = palette[k]
	_cells.clear()
	_in_mask.clear()
	var min_x := INF
	var max_x := -INF
	var sum_x := 0.0
	for y in mask.get_height():
		for x in mask.get_width():
			if mask.get_pixel(x, y).a > 0.5 and mask.get_pixel(x, y).v > 0.5:
				_cells.append(Vector2(x + 0.5, y + 0.5))
				_in_mask[Vector2i(x, y)] = true
				sum_x += x + 0.5
				min_x = minf(min_x, x)
				max_x = maxf(max_x, x + 1)
	_target = roundi(fill * _cells.size())
	_mid_x = sum_x / maxf(_cells.size(), 1.0)
	_half_w = (max_x - min_x) * 0.5
	_height = mask.get_height()
	# Pure white glass pixels are the highlight; they are repainted on top.
	_highlight.clear()
	for y in _bottle.get_height():
		for x in _bottle.get_width():
			var c := _bottle.get_pixel(x, y)
			if c.a > 0.5 and c.r > 0.97 and c.g > 0.97 and c.b > 0.97:
				_highlight.append(Vector2i(x, y))
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	_bubble_seed.clear()
	for i in BUBBLES:
		_bubble_seed.append({
			"x": _cells[rng.randi_range(0, _cells.size() - 1)].x if _cells.size() > 0 else 0.0,
			"speed": rng.randf_range(7.0, 12.0),
			"loop": rng.randf_range(2.5, 5.5),
			"phase": rng.randf(),
		})
	_canvas = _bottle.duplicate()
	_tex = ImageTexture.create_from_image(_canvas)
	texture = _tex
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_fresh = true
	_paint()


## Push the liquid, e.g. when another item lands on the same shelf.
func kick(tilt_speed: float, bounce_speed: float) -> void:
	lean_speed += tilt_speed
	bob_speed += bounce_speed


func _physics_process(delta: float) -> void:
	step(delta, global_position / art_scale)


## One simulation tick from a position in art pixels (exposed for tests and other engines).
func step(dt: float, pos: Vector2) -> void:
	if _cells.is_empty():
		return
	_time += dt
	if _fresh:
		_prev_pos = pos
		_prev_vel = Vector2.ZERO
		_fresh = false
	var vel := (pos - _prev_pos) / dt
	var acc := (vel - _prev_vel) / dt
	_prev_pos = pos
	_prev_vel = vel
	if enabled:
		_integrate(acc, dt)
	_paint()


func _integrate(acc: Vector2, dt: float) -> void:
	var w_tilt := TAU * TILT_HZ
	var w_bob := TAU * BOB_HZ
	var lean_goal := acc.x / LEAN_ACCEL
	var h := dt / SUBSTEPS
	for i in SUBSTEPS:
		var lean_acc := w_tilt * w_tilt * (lean_goal - lean) - 2.0 * TILT_DAMP * w_tilt * lean_speed
		lean_speed += lean_acc * h
		lean += lean_speed * h
		var bob_acc := -w_bob * w_bob * bob - 2.0 * BOB_DAMP * w_bob * bob_speed - acc.y * BOB_PUSH
		bob_speed += bob_acc * h
		bob += bob_speed * h


## Surface slope actually drawn (0 when the lean is below one half pixel across the bottle).
func drawn_slope() -> float:
	if not enabled:
		return 0.0
	var k := tan(MAX_TILT * tanh(lean / MAX_TILT))
	return 0.0 if absf(k) * _half_w < FLAT_LEAN_PX else k


func drawn_bob() -> float:
	if not enabled:
		return 0.0
	return bob if absf(bob) >= FLAT_BOB_PX else 0.0


func _surface_offset(p: Vector2, k: float, b: float) -> float:
	var dx := p.x - _mid_x
	return k * dx + b * cos(PI * dx / (_half_w + 0.5))


func _count_below(level: float, k: float, b: float) -> int:
	var n := 0
	for p in _cells:
		if p.y > level + _surface_offset(p, k, b):
			n += 1
	return n


## Mask pixels that hold liquid this tick; the count stays at the target while the surface moves.
func liquid_cells() -> Array[Vector2i]:
	var k := drawn_slope()
	var b := drawn_bob()
	var lo := -2.0 * _height
	var hi := 3.0 * _height
	for i in SEARCH_STEPS:
		var mid := (lo + hi) * 0.5
		if _count_below(mid, k, b) > _target:
			lo = mid
		else:
			hi = mid
	var level := lo if absi(_count_below(lo, k, b) - _target) <= absi(_count_below(hi, k, b) - _target) else hi
	var out: Array[Vector2i] = []
	for p in _cells:
		if p.y > level + _surface_offset(p, k, b):
			out.append(Vector2i(int(p.x), int(p.y)))
	return out


func _paint() -> void:
	var wet := {}
	last_liquid = liquid_cells()
	for c in last_liquid:
		wet[c] = true
	_canvas.copy_from(_bottle)
	var role := {}
	for c in last_liquid:
		var r := "body"
		if not _in_mask.has(c + Vector2i(1, 0)) or not _in_mask.has(c + Vector2i(2, 0)) or not _in_mask.has(c + Vector2i(0, 1)):
			r = "dark"
		if not _in_mask.has(c + Vector2i(-1, 0)):
			r = "light"
		var above := c + Vector2i(0, -1)
		if _in_mask.has(above) and not wet.has(above):
			r = "surface"
			_canvas.set_pixelv(above, colors["back"])
		role[c] = r
	for c in role:
		_canvas.set_pixelv(c, colors[role[c]])
	_paint_bubbles(role)
	for c in _highlight:
		_canvas.set_pixelv(c, _bottle.get_pixelv(c))
	_tex.update(_canvas)


func _paint_bubbles(role: Dictionary) -> void:
	for bub in _bubble_seed:
		var t: float = fposmod(_time / bub["loop"] + bub["phase"], 1.0)
		var rise: float = t * bub["loop"] * bub["speed"]
		var cell := Vector2i(int(bub["x"]), int(_height - 1 - rise))
		if role.get(cell, "") == "body":
			_canvas.set_pixelv(cell, colors["bubble"])
