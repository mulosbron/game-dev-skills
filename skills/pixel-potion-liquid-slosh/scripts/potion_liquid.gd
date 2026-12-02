extends Sprite2D
## Pixel-art potion liquid that leans, sloshes, swings and settles.
##
## Usage (Godot 4.6):
##   var potion := PotionLiquid.new()          # or attach this script to a Sprite2D
##   potion.setup(bottle_img, mask_img, colors, fill)   # once
##   add_child(potion)                          # then move it like any sprite
## It updates itself in _physics_process from its own position (art pixels)
## and repaints its texture every physics tick. A potion is tiny — CPU repaint
## per tick is cheap.
##
## colors = { body, dark, light, surface, back, bubble } (Color values)
## fill   = 0..1 fraction of the mask.
##
## Reconstructed from the published SpriteCook algorithm ("Pixel art potion
## liquid slosh", 2026-11-26). Verified against reference/testing.md.

const TILT_HZ := 1.55        # lean spring frequency
const TILT_DAMP := 0.11      # lean damping ratio
const BOB_HZ := 3.1          # landing-bounce spring frequency
const BOB_DAMP := 0.10       # bounce damping ratio
const LEAN_ACCEL := 2600.0   # px/s^2 of sideways accel -> 45 deg lean; scale with sprite size
const MAX_TILT := 0.85       # soft limit in radians (~49 deg)
const FLAT_LEAN_PX := 0.55   # |slope| * half_w below this -> draw flat
const FLAT_BOB_PX := 0.5     # |bounce| below this -> drop bounce
const SUBSTEPS := 4          # spring substeps per physics tick
const SEARCH_STEPS := 24     # binary-search halvings for the fill height
const BOB_PUSH := 0.2        # vertical accel -> bounce push (y down)
const BUBBLE_COUNT := 6

var enabled := true

# --- spring state (64-bit floats) ---
var tilt := 0.0
var tilt_speed := 0.0
var bob := 0.0
var bob_speed := 0.0

# --- mask data ---
var _px := PackedFloat64Array()   # mask pixel centers, x + 0.5
var _py := PackedFloat64Array()   # mask pixel centers, y + 0.5
var _mask := PackedByteArray()    # _w * _h, 1 = liquid can be here
var _amount := 0                  # target liquid pixel count
var _mid_x := 0.0
var _half_w := 0.0
var _w := 0
var _h := 0

var _bottle: Image
var _highlight := PackedByteArray()  # the bottle's white glass highlight
var _colors := {}
var _bubbles: Array = []
var _img: Image

var _last_x := 0.0
var _last_y := 0.0
var _vel_x := 0.0
var _vel_y := 0.0
var _started := false
var _time := 0.0


func setup(bottle: Image, mask: Image, colors: Dictionary, fill: float) -> void:
	# colors: { body, dark, light, surface, back, bubble }
	_w = mask.get_width()
	_h = mask.get_height()
	_bottle = bottle
	_colors = colors
	_mask.resize(_w * _h)
	_highlight.resize(_w * _h)
	for y in _h:
		for x in _w:
			var i := y * _w + x
			if mask.get_pixel(x, y).a > 0.5:
				_mask[i] = 1
				_px.append(x + 0.5)
				_py.append(y + 0.5)
			var c := bottle.get_pixel(x, y)
			if c.a > 0.5 and (c.r + c.g + c.b) / 3.0 > 0.75:
				_highlight[i] = 1   # near-white opaque pixels = glass highlight
	_amount = int(round(fill * _px.size()))
	var sx := 0.0
	for i in _px.size():
		sx += _px[i]
	_mid_x = sx / _px.size()
	_half_w = _w / 2.0
	_bubbles.clear()
	for i in BUBBLE_COUNT:
		_bubbles.append({
			"x0": randf_range(-_half_w * 0.7, _half_w * 0.7),
			"speed": randf_range(7.0, 12.0),     # px/s, 7..12
			"period": randf_range(2.5, 5.5),     # s, own loop
			"offset": randf() * 99.0,
		})
	_img = Image.create(_w, _h, false, Image.FORMAT_RGBA8)
	texture = ImageTexture.create_from_image(_img)
	redraw()


func _physics_process(delta: float) -> void:
	update(global_position, delta)   # must be position in ART pixels (pre-zoom)
	redraw()


func update(pos: Vector2, dt: float) -> void:
	if not _started:
		_last_x = pos.x
		_last_y = pos.y
		_started = true
	var vx := (pos.x - _last_x) / dt
	var vy := (pos.y - _last_y) / dt
	var ax := (vx - _vel_x) / dt
	var ay := (vy - _vel_y) / dt
	_last_x = pos.x
	_last_y = pos.y
	_vel_x = vx
	_vel_y = vy
	_time += dt
	if not enabled:
		tilt = 0.0
		tilt_speed = 0.0
		bob = 0.0
		bob_speed = 0.0
		return
	var kt := pow(TAU * TILT_HZ, 2.0)
	var ct := 2.0 * TILT_DAMP * sqrt(kt)
	var kb := pow(TAU * BOB_HZ, 2.0)
	var cb := 2.0 * BOB_DAMP * sqrt(kb)
	var h := dt / SUBSTEPS
	for i in SUBSTEPS:
		tilt_speed += (kt * (ax / LEAN_ACCEL - tilt) - ct * tilt_speed) * h
		tilt += tilt_speed * h
		bob_speed += (-kb * bob - cb * bob_speed - ay * BOB_PUSH) * h
		bob += bob_speed * h


func kick(add_tilt_speed: float, add_bob_speed: float) -> void:
	if enabled:
		tilt_speed += add_tilt_speed
		bob_speed += add_bob_speed


func liquid() -> PackedByteArray:
	var t := MAX_TILT * tanh(tilt / MAX_TILT)
	var k := tan(t)
	if absf(k) * _half_w < FLAT_LEAN_PX:
		k = 0.0
	var b := bob if absf(bob) >= FLAT_BOB_PX else 0.0
	var n := _px.size()
	var shape := PackedFloat64Array()
	shape.resize(n)
	for i in n:
		var dx := _px[i] - _mid_x
		shape[i] = k * dx + b * cos(PI * dx / (_half_w + 0.5))
	# search the height that keeps the amount of liquid the same
	var lo := -2.0 * _h
	var hi := 3.0 * _h
	for step in SEARCH_STEPS:
		var y0 := 0.5 * (lo + hi)
		if _count_below(y0, shape) > _amount:
			lo = y0
		else:
			hi = y0
	# a flat surface can only sit on whole rows: take the closer of the two
	if _count_below(lo, shape) - _amount < _amount - _count_below(hi, shape):
		hi = lo
	var out := PackedByteArray()
	out.resize(_w * _h)
	for i in n:
		if _py[i] > hi + shape[i]:
			out[int(_py[i] - 0.5) * _w + int(_px[i] - 0.5)] = 1
	return out


func redraw() -> void:
	var liquid := liquid()
	# 1. empty bottle
	for y in _h:
		for x in _w:
			_img.set_pixel(x, y, _bottle.get_pixel(x, y))
	# 2. liquid shading, later rules win
	for y in _h:
		for x in _w:
			var i := y * _w + x
			if liquid[i] == 0:
				continue
			var c: Color = _colors.body
			if _open(x + 1, y) or _open(x + 2, y) or _open(x, y + 1):
				c = _colors.dark
			if _open(x - 1, y):
				c = _colors.light
			if _mask_up(x, y) and liquid[(y - 1) * _w + x] == 0:
				c = _colors.surface   # top liquid pixel with open glass above
			_img.set_pixel(x, y, c)
	# 2b. back face on the open glass pixel above each surface pixel
	for y in _h:
		for x in _w:
			var i := y * _w + x
			if liquid[i] == 1 and _img.get_pixel(x, y) == _colors.surface:
				if _mask_up(x, y):
					_img.set_pixel(x, y - 1, _colors.back)
	# 3. bubbles — single pixels on body pixels only
	for bdata in _bubbles:
		var bx := int(_mid_x + bdata.x0)
		var by := _h - 2.0 - fposmod(bdata.offset + _time * bdata.speed, _h)
		var yi := int(by)
		if yi < 0 or yi >= _h or bx < 0 or bx >= _w:
			continue
		var i := yi * _w + bx
		if liquid[i] == 1 and _img.get_pixel(bx, yi) == _colors.body:
			_img.set_pixel(bx, yi, _colors.bubble)
	# 4. glass highlight back on top
	for y in _h:
		for x in _w:
			if _highlight[y * _w + x] == 1:
				_img.set_pixel(x, y, _bottle.get_pixel(x, y))
	texture.update(_img)


func _count_below(y0: float, shape: PackedFloat64Array) -> int:
	var n := 0
	for i in _py.size():
		if _py[i] > y0 + shape[i]:
			n += 1
	return n


func _open(x: int, y: int) -> bool:
	# true where there is NO mask pixel (out of bounds counts as open)
	return x < 0 or x >= _w or y < 0 or y >= _h or _mask[y * _w + x] == 0


func _mask_up(x: int, y: int) -> bool:
	# the pixel right above is inside the mask (open glass above a surface pixel)
	return y - 1 >= 0 and _mask[(y - 1) * _w + x] == 1
