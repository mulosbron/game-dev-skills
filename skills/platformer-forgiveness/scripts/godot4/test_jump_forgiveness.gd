extends SceneTree

const Player = preload("player.gd")

var failures := 0


func _initialize() -> void:
	call_deferred("_run")


func _check(condition: bool, label: String) -> void:
	if not condition:
		failures += 1
		push_error(label)


func _run() -> void:
	Engine.physics_ticks_per_second = 60
	var player := Player.new()
	_check(not player.advance_jump_windows(false, true), "airborne spawn cannot jump")
	player.reset_jump_forgiveness()
	player.advance_jump_windows(true, false)
	for tick in range(1, 6):
		player.advance_jump_windows(false, false)
	_check(player.advance_jump_windows(false, true), "coyote time includes tick six")
	_check(not player.advance_jump_windows(false, true), "jump consumes coyote time")
	player.reset_jump_forgiveness()
	player.advance_jump_windows(true, false)
	for tick in range(1, 7):
		player.advance_jump_windows(false, false)
	_check(not player.advance_jump_windows(false, true), "coyote time expires on tick seven")
	player.advance_jump_windows(false, false)
	_check(player.advance_jump_windows(true, false), "landing consumes buffered press")
	_check(not player.advance_jump_windows(true, false), "buffer fires once")
	player.coyote_time = 0.0
	player.jump_buffer = 0.0
	player.advance_jump_windows(true, false)
	_check(not player.advance_jump_windows(false, true), "zero coyote requires ground contact")
	_check(not player.advance_jump_windows(true, false), "zero buffering requires current-tick press")
	_check(player.advance_jump_windows(true, true), "disabling grace leaves ordinary jumping enabled")
	player.free()
	await _check_corner_sweeps()
	if failures == 0:
		print("Godot jump forgiveness checks passed")
	quit(1 if failures else 0)


func _check_corner_sweeps() -> void:
	var player := Player.new()
	player.set_physics_process(false)
	_add_box(player, Vector2(4, 4))
	root.add_child(player)
	var ledge := StaticBody2D.new()
	ledge.position = Vector2(5, 3)
	_add_box(ledge, Vector2(4, 4))
	root.add_child(ledge)
	var ceiling := StaticBody2D.new()
	ceiling.position = Vector2(105, -5)
	_add_box(ceiling, Vector2(8, 2))
	root.add_child(ceiling)
	await physics_frame
	await physics_frame

	var horizontal := Vector2(6, 0)
	_check(player.test_move(player.global_transform, horizontal), "ledge blocks the original side sweep")
	player.velocity = horizontal * 60
	player._correct_corners(1.0 / 60.0)
	_check(player.position.y < 0.0 and not player.test_move(player.global_transform, horizontal),
			"ledge correction lifts just enough for the horizontal sweep")

	player.position = Vector2(100, 0)
	var rise := Vector2(0, -6)
	_check(player.test_move(player.global_transform, rise), "ceiling blocks the original rise")
	player.velocity = rise * 60
	player._correct_corners(1.0 / 60.0)
	_check(player.position.x < 100.0 and not player.test_move(player.global_transform, rise),
			"ceiling correction clears the rise without advancing the jump")
	player.free()
	ledge.free()
	ceiling.free()


func _add_box(body: CollisionObject2D, dimensions: Vector2) -> void:
	var box := RectangleShape2D.new()
	box.size = dimensions
	var collider := CollisionShape2D.new()
	collider.shape = box
	body.add_child(collider)
