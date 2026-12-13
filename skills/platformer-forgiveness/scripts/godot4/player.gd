extends CharacterBody2D

const INACTIVE := -1

@export var run_speed := 150.0
@export var gravity := 1100.0
@export var jump_speed := 480.0
@export var max_fall := 560.0
@export_range(0.0, 1.0) var coyote_time := 0.1
@export_range(0.0, 1.0) var jump_buffer := 0.1
@export_range(0, 32) var corner_px := 4
@export var move_left: StringName = &"ui_left"
@export var move_right: StringName = &"ui_right"
@export var jump_action: StringName = &"ui_accept"

var _air_ticks := INACTIVE
var _press_ticks := INACTIVE


func reset_jump_forgiveness() -> void:
	_air_ticks = INACTIVE
	_press_ticks = INACTIVE


func clear_jump_buffer() -> void:
	_press_ticks = INACTIVE


func _physics_process(delta: float) -> void:
	velocity.x = Input.get_axis(move_left, move_right) * run_speed
	var grounded := is_on_floor()
	if advance_jump_windows(grounded, Input.is_action_just_pressed(jump_action)):
		velocity.y = -jump_speed
	elif not grounded:
		velocity.y = minf(velocity.y + gravity * delta, max_fall)
	_correct_corners(delta)
	move_and_slide()


func advance_jump_windows(grounded: bool, pressed: bool) -> bool:
	var tick_rate := Engine.physics_ticks_per_second
	_air_ticks = _step_window(_air_ticks, grounded, roundi(coyote_time * tick_rate))
	_press_ticks = _step_window(_press_ticks, pressed, roundi(jump_buffer * tick_rate))
	if _air_ticks == INACTIVE or _press_ticks == INACTIVE:
		return false
	reset_jump_forgiveness()
	return true


func _step_window(age: int, start: bool, duration: int) -> int:
	if start:
		return 0
	if age == INACTIVE or age >= duration:
		return INACTIVE
	return age + 1


func _correct_corners(delta: float) -> void:
	if is_on_floor() or corner_px <= 0:
		return
	var horizontal := Vector2(velocity.x * delta, 0.0)
	if not horizontal.is_zero_approx() and test_move(global_transform, horizontal):
		for distance in range(1, corner_px + 1):
			if _make_room(Vector2.UP * distance, horizontal):
				break
	var rise := Vector2(0.0, velocity.y * delta)
	if rise.y >= 0.0 or not test_move(global_transform, rise):
		return
	var directions := PackedFloat32Array([-1.0, 1.0])
	if not is_zero_approx(velocity.x):
		directions = PackedFloat32Array([signf(velocity.x)])
	for distance in range(1, corner_px + 1):
		for direction in directions:
			if _make_room(Vector2(direction * distance, 0.0), rise):
				return


func _make_room(offset: Vector2, next_motion: Vector2) -> bool:
	var pose := global_transform
	if test_move(pose, offset) or test_move(pose.translated(offset), next_motion):
		return false
	global_position += offset
	return true
