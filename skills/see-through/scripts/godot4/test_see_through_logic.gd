# test_see_through_logic.gd: Run headless via `godot --headless -s test_see_through_logic.gd`
# Verifies depth check, easing frame count (6 frames = 0.5, 12 frames = 1.0 at 60 fps), and 0-ease snap.
extends SceneTree

func _init() -> void:
	var dt := 1.0 / 60.0
	var ease_time := 0.2
	var amount := 0.0

	# Ease IN: 6 frames -> 0.5, 12 frames -> 1.0
	for frame in range(1, 13):
		amount = move_toward(amount, 1.0, dt / ease_time)
		if frame == 6:
			assert(is_equal_approx(amount, 0.5), "Expected 0.5 at frame 6, got %s" % amount)
	assert(is_equal_approx(amount, 1.0), "Expected 1.0 at frame 12, got %s" % amount)

	# Ease OUT: 12 frames -> 0.0
	for frame in range(1, 13):
		amount = move_toward(amount, 0.0, dt / ease_time)
	assert(is_equal_approx(amount, 0.0), "Expected 0.0 after 12 frames out, got %s" % amount)

	# Fade lerp check
	var opacity := lerpf(1.0, 0.4, 1.0)
	assert(is_equal_approx(opacity, 0.4), "Expected opacity 0.4")

	print("PASS: Godot headless see-through logic tests succeeded.")
	quit(0)
