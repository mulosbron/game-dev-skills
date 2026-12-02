extends CharacterBody2D
class_name PlatformerJumpController
## Nine Celeste-inspired jump feel tricks for Godot 4 (8 px tile / 8x11 px body / 60 tps baseline).
## Scale all pixel values (speeds, gravity, distances) by (tile_size / 8.0) and keep times unchanged.

const BIG_TICKS := 9999

@export_group("Baseline Movement")
@export var tile_size: float = 8.0
@export var run_speed: float = 90.0
@export var jump_speed: float = 105.0
@export var gravity: float = 900.0
@export var max_fall: float = 160.0

@export_group("1-3. Jump Arc Tuning")
@export var var_jump_time: float = 0.2      # 0 = off
@export var fall_gravity: float = 2.0       # 1 = off
@export var apex_speed: float = 40.0        # 0 = off

@export_group("4-5. Timing Forgiveness")
@export var coyote_time: float = 0.1        # 0 = off
@export var jump_buffer: float = 0.1        # 0 = off

@export_group("6-8. Geometry & Wall Jump")
@export var corner_px: int = 4              # 0 = off
@export var ledge_px: int = 4               # 0 = off
@export var wall_reach_px: float = 3.0      # 0 = touching only
@export var wall_kick: float = 130.0
@export var wall_kick_time: float = 0.16    # 0 = off

@export_group("9. Squash, Stretch & Dust")
@export var squash_enabled: bool = true     # false = off
@export var land_squash_ref_speed: float = 240.0
@export var squash_ease_rate: float = 1.75
@export var visual: Node2D                  # Feet-anchored visual pivot holding the sprite
@export var dust: CPUParticles2D            # One-shot feet dust particles

@export_group("Input Actions")
@export var action_left: StringName = &"ui_left"
@export var action_right: StringName = &"ui_right"
@export var action_jump: StringName = &"ui_accept"

var _air_ticks: int = BIG_TICKS
var _press_ticks: int = BIG_TICKS
var _hold_ticks: int = 0
var _kick_ticks: int = 0
var _kick_dir: float = 0.0


func clear_jump_buffer() -> void:
	## Call on death, respawn, and menu close so stale inputs never fire.
	_press_ticks = BIG_TICKS


func _physics_process(delta: float) -> void:
	_ease_back(delta)
	var tps := Engine.physics_ticks_per_second
	var was_on_floor := is_on_floor()
	var holding := Input.is_action_pressed(action_jump)

	_air_ticks = 0 if was_on_floor else _air_ticks + 1
	_press_ticks = 0 if Input.is_action_just_pressed(action_jump) else _press_ticks + 1

	var can_jump := _air_ticks <= roundi(coyote_time * tps)
	var wants_jump := _press_ticks <= roundi(jump_buffer * tps)
	var wall := _wall_side()

	if wants_jump and can_jump:
		_jump(0.0)
	elif wants_jump and wall != 0:
		_jump(-wall)
	elif not was_on_floor:
		var g := gravity
		var cap := max_fall
		if velocity.y > 0.0:
			g *= fall_gravity
			cap *= fall_gravity
		if apex_speed > 0.0 and absf(velocity.y) < apex_speed and holding:
			g *= 0.5
		velocity.y = minf(velocity.y + g * delta, cap)

	if _hold_ticks > 0:
		if holding:
			_hold_ticks -= 1
			velocity.y = minf(velocity.y, -jump_speed)
		else:
			_hold_ticks = 0

	var axis := Input.get_axis(action_left, action_right)
	if _kick_ticks > 0:
		_kick_ticks -= 1
		velocity.x = _kick_dir * wall_kick
	else:
		velocity.x = axis * run_speed

	_correct_corners(delta, was_on_floor)
	var fall := velocity.y
	move_and_slide()

	if is_on_ceiling():
		_hold_ticks = 0
	if is_on_floor() and not was_on_floor and fall > 0.0:
		_landed(fall)


func _jump(dir: float) -> void:
	var tps := Engine.physics_ticks_per_second
	velocity.y = -jump_speed
	_air_ticks = BIG_TICKS
	_press_ticks = BIG_TICKS
	_hold_ticks = roundi(var_jump_time * tps)
	if dir != 0.0:
		_kick_dir = dir
		_kick_ticks = roundi(wall_kick_time * tps)
	if squash_enabled and visual:
		visual.scale = Vector2(0.6, 1.4)
	_emit_dust()


func _landed(fall_speed: float) -> void:
	if squash_enabled and visual:
		var k := minf(fall_speed / land_squash_ref_speed, 1.0)
		visual.scale = Vector2(lerpf(1.0, 1.6, k), lerpf(1.0, 0.4, k))
	if fall_speed >= max_fall * 0.5:
		_emit_dust()


func _ease_back(delta: float) -> void:
	if not visual:
		return
	var step := squash_ease_rate * delta
	visual.scale.x = move_toward(visual.scale.x, 1.0, step)
	visual.scale.y = move_toward(visual.scale.y, 1.0, step)


func _emit_dust() -> void:
	if dust:
		dust.restart()
		dust.emitting = true


func _wall_side() -> int:
	if is_on_floor():
		return 0
	var reach := maxf(wall_reach_px, 0.5 * (tile_size / 8.0))
	for side in [1, -1]:
		if test_move(global_transform, Vector2(side * reach, 0.0)):
			return side
	return 0


func _correct_corners(delta: float, was_on_floor: bool) -> void:
	if was_on_floor:
		return

	# Ledge correction: sideways airborne move blocked -> try lifting 1..ledge_px
	if ledge_px > 0 and velocity.x != 0.0:
		var dx := Vector2(velocity.x * delta, 0.0)
		if test_move(global_transform, dx):
			for lift in range(1, ledge_px + 1):
				var up := Vector2(0.0, -lift)
				if not test_move(global_transform, up):
					var shifted := global_transform.translated(up)
					if not test_move(shifted, dx):
						global_position += up
						break

	# Ceiling corner correction: upward airborne move blocked -> shift sideways 1..corner_px
	if corner_px > 0 and velocity.y < 0.0:
		var dy := Vector2(0.0, velocity.y * delta)
		if test_move(global_transform, dy):
			var dirs: Array[int] = [1, -1]
			if velocity.x > 0.0:
				dirs = [1]
			elif velocity.x < 0.0:
				dirs = [-1]
			for shift in range(1, corner_px + 1):
				var corrected := false
				for d in dirs:
					var side := Vector2(d * shift, 0.0)
					if not test_move(global_transform, side):
						var shifted := global_transform.translated(side)
						if not test_move(shifted, dy):
							global_position += side
							corrected = true
							break
				if corrected:
					break
