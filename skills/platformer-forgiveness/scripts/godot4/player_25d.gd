extends CharacterBody3D

const INACTIVE := -1

@export var run_speed := 4.6875
@export var gravity := 34.375
@export var jump_speed := 15.0
@export var max_fall := 17.5
@export_range(0.0, 1.0) var coyote_time := 0.1
@export_range(0.0, 1.0) var jump_buffer := 0.1
@export var corner_units := 0.125
@export_range(1, 32) var corner_steps := 4
@export var move_left: StringName = &"ui_left"
@export var move_right: StringName = &"ui_right"
@export var jump_action: StringName = &"ui_accept"

var _air_ticks := INACTIVE
var _press_ticks := INACTIVE


func _ready() -> void:
	axis_lock_linear_z = true


func reset_jump_forgiveness() -> void:
	_air_ticks = INACTIVE
	_press_ticks = INACTIVE


func _physics_process(delta: float) -> void:
	velocity.x = Input.get_axis(move_left, move_right) * run_speed
	velocity.z = 0.0
	var grounded := is_on_floor()
	var rate := Engine.physics_ticks_per_second
	_air_ticks = _step_window(_air_ticks, grounded, roundi(coyote_time * rate))
	_press_ticks = _step_window(_press_ticks, Input.is_action_just_pressed(jump_action),
			roundi(jump_buffer * rate))
	if _air_ticks != INACTIVE and _press_ticks != INACTIVE:
		velocity.y = jump_speed
		reset_jump_forgiveness()
	elif not grounded:
		velocity.y = maxf(velocity.y - gravity * delta, -max_fall)
	_correct_corners(delta)
	move_and_slide()


func _step_window(age: int, start: bool, duration: int) -> int:
	if start:
		return 0
	if age == INACTIVE or age >= duration:
		return INACTIVE
	return age + 1


func _correct_corners(delta: float) -> void:
	if is_on_floor() or corner_units <= 0.0:
		return
	var increment := corner_units / corner_steps
	var horizontal := Vector3(velocity.x * delta, 0.0, 0.0)
	if not horizontal.is_zero_approx() and test_move(global_transform, horizontal):
		for step in range(1, corner_steps + 1):
			if _make_room(Vector3.UP * increment * step, horizontal):
				break
	var rise := Vector3(0.0, velocity.y * delta, 0.0)
	if rise.y <= 0.0 or not test_move(global_transform, rise):
		return
	var directions := PackedFloat32Array([-1.0, 1.0])
	if not is_zero_approx(velocity.x):
		directions = PackedFloat32Array([signf(velocity.x)])
	for step in range(1, corner_steps + 1):
		for direction in directions:
			if _make_room(Vector3.RIGHT * direction * increment * step, rise):
				return


func _make_room(offset: Vector3, next_motion: Vector3) -> bool:
	var pose := global_transform
	if test_move(pose, offset) or test_move(pose.translated(offset), next_motion):
		return false
	global_position += offset
	return true
