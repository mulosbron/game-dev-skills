extends SceneTree
## Pure see-through math (spec: references/algorithm.md) plus a headless self-test.
##
##   godot --headless --script see_through_math.gd
##
## see_through.gd preloads this file and calls the static functions, so the
## runtime and the test use one implementation.

const BAYER4 := [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]


## Linear ease toward goal; never overshoots. ease_time <= 0 snaps.
static func ease_toward(current: float, goal: float, dt: float, ease_time: float) -> float:
	if ease_time <= 0.0:
		return goal
	return move_toward(current, goal, dt / ease_time)


## Center of the character box from its feet (y grows downward).
static func center_from_feet(feet: Vector2, char_height: float) -> Vector2:
	return feet - Vector2(0.0, char_height * 0.5)


## Points of the cover grid, relative to the feet.
static func cover_points(char_size: Vector2, grid: Vector2i) -> Array[Vector2]:
	var pts: Array[Vector2] = []
	for ix in grid.x:
		for iy in grid.y:
			var fx := (float(ix) + 0.5) / float(grid.x) - 0.5
			var fy := (float(iy) + 0.5) / float(grid.y) - 1.0
			pts.append(Vector2(fx * char_size.x, fy * char_size.y))
	return pts


## True when enough of the grid is hidden. `hidden` counts opaque samples.
static func cover_passes(hidden: int, grid: Vector2i, cover_needed: float) -> bool:
	return hidden > 0 and float(hidden) >= cover_needed * float(grid.x * grid.y)


static func bayer_threshold(cell: Vector2i) -> float:
	var x := posmod(cell.x, 4)
	var y := posmod(cell.y, 4)
	return (float(BAYER4[y * 4 + x]) + 0.5) / 16.0


## Opacity of the window rule for one art cell (1 = keep, values below the Bayer step drop).
static func solid_at(cell: Vector2i, target_cells: Vector2, amount: float, radius: float, soft: float, keep: float) -> float:
	var d := (Vector2(cell) + Vector2(0.5, 0.5)).distance_to(target_cells)
	var reach := (radius + soft) * amount
	var s: float
	if soft > 0.0:
		s = clampf((d - reach) / soft + 1.0, 0.0, 1.0)
	else:
		s = 1.0 if d >= reach else 0.0
	return maxf(s, keep)


static func drops(cell: Vector2i, target_cells: Vector2, amount: float, radius: float, soft: float, keep: float) -> bool:
	return solid_at(cell, target_cells, amount, radius, soft, keep) <= bayer_threshold(cell)


static func fade_opacity(amount: float, fade_to: float) -> float:
	return lerpf(1.0, fade_to, amount)


# --- self-test ------------------------------------------------------------

var _fails := 0


func _expect(ok: bool, what: String) -> void:
	if not ok:
		_fails += 1
		printerr("FAIL: ", what)


func _initialize() -> void:
	# Ease: 60 fps, 0.2 s
	var a := 0.0
	for i in 6:
		a = ease_toward(a, 1.0, 1.0 / 60.0, 0.2)
	_expect(is_equal_approx(a, 0.5), "amount 0.5 after 6 frames (%f)" % a)
	for i in 6:
		a = ease_toward(a, 1.0, 1.0 / 60.0, 0.2)
	_expect(is_equal_approx(a, 1.0), "amount 1 after 12 frames")
	for i in 12:
		a = ease_toward(a, 0.0, 1.0 / 60.0, 0.2)
	_expect(is_equal_approx(a, 0.0), "back to 0 after 12 frames")
	_expect(ease_toward(0.0, 1.0, 1.0 / 60.0, 0.0) == 1.0, "ease_time 0 snaps")

	# Cover threshold: 3 of 12 on, 2 of 12 off
	var g := Vector2i(3, 4)
	_expect(cover_passes(3, g, 0.25), "3/12 on")
	_expect(not cover_passes(2, g, 0.25), "2/12 off")
	_expect(not cover_passes(0, g, 0.0), "0 hidden never passes")
	_expect(cover_points(Vector2(20, 36), g).size() == 12, "12 cover points")

	# Fade
	_expect(is_equal_approx(fade_opacity(1.0, 0.4), 0.4), "fade 0.4")

	# Dither fully on, radii 18 / 16
	var t := Vector2(50.5, 50.5)
	var ok_inner := true
	var ok_outer := true
	for y in range(0, 101):
		for x in range(0, 101):
			var c := Vector2i(x, y)
			var d := (Vector2(c) + Vector2(0.5, 0.5)).distance_to(t)
			var drop := drops(c, t, 1.0, 18.0, 16.0, 0.0)
			if d <= 18.0 and not drop:
				ok_inner = false
			if d >= 34.0 and drop:
				ok_outer = false
	_expect(ok_inner, "dither drops everything within 18 px")
	_expect(ok_outer, "dither keeps everything beyond 34 px")

	# Dithered fade: inside the clear radius exactly Bayer < 6 survive
	for k in [0.375, 0.4]:
		var kept := 0
		for y in 4:
			for x in 4:
				if not drops(Vector2i(x, y), Vector2(1.5, 1.5), 1.0, 18.0, 16.0, k):
					kept += 1
		_expect(kept == 6, "keep %s leaves 6 of 16 (got %d)" % [k, kept])

	# Cutout radius 22
	_expect(drops(Vector2i(10, 0), Vector2(0.5, 0.5), 1.0, 22.0, 0.0, 0.0), "cutout drops inside 22")
	_expect(not drops(Vector2i(22, 0), Vector2(0.5, 0.5), 1.0, 22.0, 0.0, 0.0), "cutout keeps at 22")

	# Disabled values: radius 0 and soft 0 never drop, even with keep
	var any_drop := false
	for x in 16:
		if drops(Vector2i(x, x % 4), Vector2(3, 3), 1.0, 0.0, 0.0, 0.375):
			any_drop = true
	_expect(not any_drop, "radius 0 + soft 0 is a no-op")

	# Negative cells use the positive remainder
	_expect(bayer_threshold(Vector2i(-1, -1)) == bayer_threshold(Vector2i(3, 3)), "negative cells wrap")

	print("see_through_math: %s (%d failures)" % ["PASS" if _fails == 0 else "FAIL", _fails])
	quit(_fails)
