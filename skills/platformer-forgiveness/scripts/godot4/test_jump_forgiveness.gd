# test_jump_forgiveness.gd: Automated tick-by-tick verification harness for Godot 4.
# Run in a scene containing a floor StaticBody2D and an instance of player.gd,
# or attach to a test root Node2D and run at 60 physics ticks/s.
#
# Note on Godot scripted input:
# Calling Input.action_press("ui_accept") during a physics tick registers as
# Input.is_action_just_pressed("ui_accept") on the NEXT physics tick.
extends Node2D

const PLAYER_SCRIPT := preload("res://player.gd")

var _passed := 0
var _failed := 0


func _ready() -> void:
	assert(Engine.physics_ticks_per_second == 60, "Run tests at 60 physics ticks/s")
	await _run_all_tests()
	print("\nJump Forgiveness Results: %d passed, %d failed" % [_passed, _failed])
	if _failed > 0:
		push_error("Jump forgiveness verification failed.")
	get_tree().quit(0 if _failed == 0 else 1)


func _run_all_tests() -> void:
	await _test_coyote_boundary(6, true, "Coyote tick 6 jumps")
	await _test_coyote_boundary(7, false, "Coyote tick 7 does not jump")
	await _test_anti_double_jump()
	await _test_zero_settings_fallback()


func _make_world() -> Dictionary:
	var root := Node2D.new()
	add_child(root)

	# Solid ledge from x = 0..160, top at y = 200
	var floor_body := StaticBody2D.new()
	var floor_shape := CollisionShape2D.new()
	var floor_rect := RectangleShape2D.new()
	floor_rect.size = Vector2(160.0, 32.0)
	floor_shape.shape = floor_rect
	floor_body.position = Vector2(80.0, 216.0)
	floor_body.add_child(floor_shape)
	root.add_child(floor_body)

	var player := CharacterBody2D.new()
	player.set_script(PLAYER_SCRIPT)
	var player_shape := CollisionShape2D.new()
	var player_rect := RectangleShape2D.new()
	player_rect.size = Vector2(28.0, 32.0)
	player_shape.shape = player_rect
	player.add_child(player_shape)
	player.position = Vector2(140.0, 184.0)
	root.add_child(player)

	return {"root": root, "player": player}


func _step_ticks(count: int) -> void:
	for _i in range(count):
		await get_tree().physics_frame


func _release_all() -> void:
	Input.action_release("ui_left")
	Input.action_release("ui_right")
	Input.action_release("ui_accept")


func _assert_eq(actual: Variant, expected: Variant, label: String) -> void:
	if actual == expected:
		_passed += 1
		print("[PASS] %s" % label)
	else:
		_failed += 1
		print("[FAIL] %s (expected %s, got %s)" % [label, str(expected), str(actual)])


func _test_coyote_boundary(target_air_tick: int, should_jump: bool, label: String) -> void:
	_release_all()
	var w := _make_world()
	var player: CharacterBody2D = w["player"]
	await _step_ticks(5)  # settle onto floor

	# Walk right off the ledge until no longer on floor
	Input.action_press("ui_right")
	var safety := 0
	while player.is_on_floor() and safety < 60:
		await get_tree().physics_frame
		safety += 1

	# Account for 1-tick lag between Input.action_press() and is_action_just_pressed()
	var wait_ticks := maxi(0, target_air_tick - 2)
	await _step_ticks(wait_ticks)
	Input.action_press("ui_accept")
	await _step_ticks(2)
	var jumped := player.velocity.y < 0.0
	_assert_eq(jumped, should_jump, label)

	_release_all()
	w["root"].queue_free()
	await _step_ticks(2)


func _test_anti_double_jump() -> void:
	_release_all()
	var w := _make_world()
	var player: CharacterBody2D = w["player"]
	await _step_ticks(5)

	Input.action_press("ui_accept")
	await _step_ticks(2)
	Input.action_release("ui_accept")
	await _step_ticks(2)
	var vy_before := player.velocity.y

	# Press jump again 3 ticks after jumping while still inside 0.1 s window
	Input.action_press("ui_accept")
	await _step_ticks(2)
	var second_jump_fired := player.velocity.y < vy_before
	_assert_eq(second_jump_fired, false, "No coyote double jump 3 ticks later")

	_release_all()
	w["root"].queue_free()
	await _step_ticks(2)


func _test_zero_settings_fallback() -> void:
	_release_all()
	var w := _make_world()
	var player: CharacterBody2D = w["player"]
	player.coyote_time = 0.0
	player.jump_buffer = 0.0
	player.corner_px = 0
	await _step_ticks(5)

	Input.action_press("ui_accept")
	await _step_ticks(2)
	_assert_eq(player.velocity.y < 0.0, true, "Normal grounded jump works when all settings are 0")

	_release_all()
	w["root"].queue_free()
	await _step_ticks(2)
