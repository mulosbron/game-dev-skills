extends Node2D
## Automated Godot 4 fixed-tick verification runner for PlatformerJumpController.
## Attach to a minimal test scene containing a flat floor StaticBody2D at y = 0 and a PlatformerJumpController child.

@export var player: PlatformerJumpController


func _ready() -> void:
	if not player:
		push_error("Assign 'player' before running test_jump_feel.gd")
		return
	await _run_all()


func _wait_ticks(n: int) -> void:
	for _i in range(n):
		await get_tree().physics_frame


func _press_jump_for_ticks(hold_ticks: int) -> float:
	var start_y := player.global_position.y
	var peak := 0.0
	# Note: action_press during a physics tick registers as just_pressed on the NEXT physics tick.
	Input.action_press(player.action_jump)
	for i in range(60):
		await get_tree().physics_frame
		if i == hold_ticks:
			Input.action_release(player.action_jump)
		peak = maxf(peak, start_y - player.global_position.y)
		if i > 2 and player.is_on_floor():
			break
	Input.action_release(player.action_jump)
	return peak


func _run_all() -> void:
	await _wait_ticks(3)
	var scale_factor := player.tile_size / 8.0

	# 1. Full hold with all tricks on (~27 px * scale)
	var peak_all := await _press_jump_for_ticks(30)
	assert(absf(peak_all - 27.0 * scale_factor) <= 1.5 * scale_factor, "Full jump peak mismatch: %f" % peak_all)

	# 2. Tap jump (~7 px * scale)
	await _wait_ticks(3)
	var peak_tap := await _press_jump_for_ticks(1)
	assert(absf(peak_tap - 7.0 * scale_factor) <= 1.5 * scale_factor, "Tap jump peak mismatch: %f" % peak_tap)

	# 3. All tricks off restores plain 7 px jump even when held
	player.var_jump_time = 0.0
	player.fall_gravity = 1.0
	player.apex_speed = 0.0
	player.coyote_time = 0.0
	player.jump_buffer = 0.0
	player.corner_px = 0
	player.ledge_px = 0
	player.wall_reach_px = 0.0
	player.wall_kick_time = 0.0
	player.squash_enabled = false
	await _wait_ticks(3)
	var peak_plain := await _press_jump_for_ticks(30)
	assert(absf(peak_plain - 7.0 * scale_factor) <= 1.5 * scale_factor, "Plain jump peak mismatch: %f" % peak_plain)

	print("[PASS] Godot 4 PlatformerJumpController automated checks passed!")
