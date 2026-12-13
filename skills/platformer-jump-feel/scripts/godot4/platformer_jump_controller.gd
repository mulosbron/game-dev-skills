extends CharacterBody2D
## Fixed-tick jump controller for a y-down pixel-art platformer.

signal jumped(wall_jump: bool)
signal landed(speed: float)
signal dust_requested

@export var left_action: StringName = &"ui_left"
@export var right_action: StringName = &"ui_right"
@export var jump_action: StringName = &"ui_accept"

@export var tile_size := 8.0
@export var run_speed := 90.0
@export var jump_speed := 105.0
@export var gravity := 900.0
@export var max_fall := 160.0

@export var var_jump_time := 0.2
@export var fall_factor := 2.0
@export var apex_speed := 40.0
@export var coyote_time := 0.1
@export var jump_buffer := 0.1
@export var corner_px := 4
@export var ledge_px := 4
@export var wall_reach_px := 3.0
@export var wall_kick := 130.0
@export var wall_kick_time := 0.16

@export var squash_enabled := true
@export var land_squash_ref_speed := 240.0
@export var squash_ease_rate := 1.75
@export var visual_pivot: Node2D
@export var dust_particles: GPUParticles2D

const EXPIRED := 9999
var air_ticks := EXPIRED
var press_ticks := EXPIRED
var hold_ticks := 0
var kick_ticks := 0
var _kick_direction := 0.0
var _visual_scale := Vector2.ONE


func _ready() -> void:
	if visual_pivot != null:
		_visual_scale = visual_pivot.scale


func _physics_process(delta: float) -> void:
	step(delta, Input.get_axis(left_action, right_action),
		Input.is_action_just_pressed(jump_action), Input.is_action_pressed(jump_action))


func clear_jump_buffer() -> void:
	press_ticks = EXPIRED


func step(delta: float, move_axis: float, pressed: bool, held: bool) -> void:
	var pixel := tile_size / 8.0
	var grounded := velocity.y >= 0.0 and test_move(global_transform, Vector2.DOWN * 0.5 * pixel)
	if visual_pivot != null:
		var difference := Vector2(squash_ease_rate, squash_ease_rate) * delta * _visual_scale.abs()
		visual_pivot.scale = Vector2(
			move_toward(visual_pivot.scale.x, _visual_scale.x, difference.x),
			move_toward(visual_pivot.scale.y, _visual_scale.y, difference.y)
		)
	air_ticks = 0 if grounded else mini(air_ticks + 1, EXPIRED)
	press_ticks = 0 if pressed else mini(press_ticks + 1, EXPIRED)

	var wants_jump := press_ticks <= _ticks(jump_buffer)
	var direction := 0.0
	var takeoff := wants_jump and air_ticks <= _ticks(coyote_time)
	if wants_jump and not takeoff and not grounded:
		var reach := maxf(wall_reach_px, 0.5) * pixel
		var preferred := -1.0 if move_axis < 0.0 else 1.0
		if test_move(global_transform, Vector2(preferred * reach, 0.0)):
			direction = -preferred
		elif test_move(global_transform, Vector2(-preferred * reach, 0.0)):
			direction = preferred
		takeoff = direction != 0.0

	if takeoff:
		_start_jump(direction, pixel)
	elif not grounded:
		var fall_multiplier := fall_factor if velocity.y > 0.0 else 1.0
		var gravity_factor := 0.5 if held and absf(velocity.y) < apex_speed * pixel else 1.0
		var acceleration := gravity * pixel * fall_multiplier * gravity_factor
		velocity.y = minf(velocity.y + acceleration * delta, max_fall * pixel * fall_multiplier)
	else:
		velocity.y = 0.0

	if hold_ticks > 0 and held:
		hold_ticks -= 1
		velocity.y = minf(velocity.y, -jump_speed * pixel)
	else:
		hold_ticks = 0

	velocity.x = move_axis * run_speed * pixel
	if kick_ticks > 0:
		velocity.x = _kick_direction * wall_kick * pixel
		kick_ticks -= 1

	if not grounded:
		_correct_geometry(Vector2(velocity.x, 0.0) * delta, Vector2(0.0, velocity.y) * delta, pixel)
	var incoming_speed := velocity.y
	move_and_slide()
	if is_on_ceiling():
		hold_ticks = 0
	if not grounded and is_on_floor() and incoming_speed > 0.0:
		var impact := clampf(incoming_speed / maxf(0.001, land_squash_ref_speed * pixel), 0.0, 1.0)
		_set_visual_scale(Vector2(1.0 + 0.6 * impact, 1.0 - 0.6 * impact))
		if incoming_speed >= max_fall * pixel / 2.0:
			_dust()
		landed.emit(incoming_speed)


func _start_jump(direction: float, pixel: float) -> void:
	velocity.y = -jump_speed * pixel
	air_ticks = EXPIRED
	press_ticks = EXPIRED
	hold_ticks = _ticks(var_jump_time)
	kick_ticks = _ticks(wall_kick_time) if direction != 0.0 else 0
	_kick_direction = direction
	_set_visual_scale(Vector2(0.6, 1.4))
	_dust()
	jumped.emit(direction != 0.0)


func _correct_geometry(horizontal: Vector2, vertical: Vector2, pixel: float) -> void:
	if horizontal.x != 0.0 and test_move(global_transform, horizontal):
		for lift in range(1, ledge_px + 1):
			if _try_offset(Vector2.UP * lift * pixel, horizontal):
				break
	if vertical.y >= 0.0 or not test_move(global_transform, vertical):
		return
	for shift in range(1, corner_px + 1):
		if horizontal.x >= 0.0 and _try_offset(Vector2.RIGHT * shift * pixel, vertical):
			return
		if horizontal.x <= 0.0 and _try_offset(Vector2.LEFT * shift * pixel, vertical):
			return


func _try_offset(offset: Vector2, next_motion: Vector2) -> bool:
	var from := global_transform
	if test_move(from, offset) or test_move(from.translated(offset), next_motion):
		return false
	global_position += offset
	return true


func _set_visual_scale(factor: Vector2) -> void:
	if squash_enabled and visual_pivot != null:
		visual_pivot.scale = _visual_scale * factor


func _dust() -> void:
	if dust_particles != null:
		dust_particles.restart()
	dust_requested.emit()


static func _ticks(seconds: float) -> int:
	return roundi(maxf(0.0, seconds) * Engine.physics_ticks_per_second)
