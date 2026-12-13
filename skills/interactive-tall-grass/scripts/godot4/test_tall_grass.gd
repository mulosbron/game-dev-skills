extends SceneTree
## Automated Godot 4.6 acceptance test runner.
## Run headless: godot --headless --script res://test_tall_grass.gd

const TallGrass = preload("res://tall_grass.gd")
const Wading = preload("res://wading.gd")


func _init() -> void:
	Engine.physics_ticks_per_second = 60
	_test_spring()
	_test_trample()
	_test_toggle_off()
	print("ALL GODOT TALL GRASS CHECKS PASSED")
	quit(0)


func _make_art() -> Array:
	var img := Image.create_empty(16, 18, false, Image.FORMAT_RGBA8)
	img.fill(Color(0.3, 0.6, 0.25, 1.0))
	return [img, img.duplicate(), img.duplicate()]


func _test_spring() -> void:
	var g = TallGrass.new()
	var f: Dictionary = g.add_tuft(Vector2i(7, -3), _make_art(), false, 0.5)
	var dt := 1.0 / 60.0
	var peak := 0.0
	var peak_tick := 0
	for tick in range(1, 80):
		g.step(tick * dt, Vector2(0, 0))
		if f.lean > peak:
			peak = f.lean
			peak_tick = tick
		if tick >= 35:
			assert(absf(f.lean - 4.67) <= 0.5, "Spring did not settle near 4.67 at tick %d (got %f)" % [tick, f.lean])
	assert(peak_tick == 11 and absf(peak - 6.9) < 0.2, "Expected peak ~6.9 on tick 11, got %f on tick %d" % [peak, peak_tick])

	var min_lean := 0.0
	for tick in range(1, 80):
		g.step((80 + tick) * dt, Vector2(999, 999))
		min_lean = minf(min_lean, f.lean)
		if tick >= 36:
			assert(absf(f.lean) <= 0.5, "Release did not settle near 0 at tick %d (got %f)" % [tick, f.lean])
	assert(absf(min_lean - (-2.3)) < 0.2, "Expected release swing ~-2.3, got %f" % min_lean)
	g.free()


func _test_trample() -> void:
	var g = TallGrass.new()
	var f: Dictionary = g.add_tuft(Vector2i(0, -3), _make_art(), false, 0.5)
	var dt := 1.0 / 60.0
	for tick in range(1, 9):
		g.step(tick * dt, Vector2(0, 0))
	assert(is_equal_approx(f.press, 1.0), "Expected press=1 on tick 8, got %f" % f.press)
	var h_flat: int = g.tuft_image(f, 8 * dt).image.get_height()
	assert(h_flat == 6, "Expected height 6 px on tick 8, got %d" % h_flat)

	for tick in range(1, 43):
		var t := (8 + tick) * dt
		g.step(t, Vector2(999, 999))
		if tick == 37:
			assert(g.tuft_image(f, t).image.get_height() == 18, "Expected 18 px on tick 37")
		if tick == 42:
			assert(is_equal_approx(f.press, 0.0), "Expected press=0 on tick 42, got %f" % f.press)
	g.free()


func _test_toggle_off() -> void:
	var g = TallGrass.new()
	g.enabled = false
	var f: Dictionary = g.add_tuft(Vector2i(0, -3), _make_art(), false, 0.5)
	g.step(1.0 / 60.0, Vector2(0, 0))
	assert(f.lean == 0.0 and f.press == 0.0, "Expected zero lean/press when disabled")
	g.free()
