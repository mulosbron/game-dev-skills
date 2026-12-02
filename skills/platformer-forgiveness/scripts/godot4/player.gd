# player.gd: a platformer controller with coyote time, jump buffering and corner correction.
# Attach it to a CharacterBody2D that has a CollisionShape2D. It uses Godot's built-in
# ui_left, ui_right and ui_accept actions, so it runs in a new project as is.
# Source: SpriteCook (https://www.spritecook.ai/blog/coyote-time-jump-buffering-corner-correction)
extends CharacterBody2D

const BIG_TICKS := 1000

@export var run_speed := 150.0     # px/s
@export var gravity := 1100.0      # px/s^2
@export var jump_speed := 480.0    # px/s
@export var max_fall := 560.0      # px/s

@export_group("Jump Forgiveness")
@export var coyote_time := 0.1     # s after leaving the ground that a jump still works (0 = off)
@export var jump_buffer := 0.1     # s a jump press is remembered (0 = off)
@export var corner_px := 4         # px of a corner the body may clip and still get past (0 = off)

# Both windows are counted in physics ticks, so they are the same length on every machine.
var _air_ticks := BIG_TICKS        # ticks since the body last stood on the ground
var _press_ticks := BIG_TICKS      # ticks since jump was last pressed


# Call this on death, respawn, scene transition, or when closing a pause/menu screen.
func reset_jump_forgiveness() -> void:
	_air_ticks = BIG_TICKS
	_press_ticks = BIG_TICKS


func _physics_process(delta: float) -> void:
	_air_ticks = 0 if is_on_floor() else _air_ticks + 1
	_press_ticks = 0 if Input.is_action_just_pressed("ui_accept") else _press_ticks + 1

	# Coyote time: the ground still counts for a moment after you leave it.
	# Jump buffering: a press still counts for a moment after you make it.
	var tps := Engine.physics_ticks_per_second
	var can_jump := _air_ticks <= roundi(coyote_time * tps)
	var wants_jump := _press_ticks <= roundi(jump_buffer * tps)

	if can_jump and wants_jump:
		velocity.y = -jump_speed
		_air_ticks = BIG_TICKS     # one jump per time on the ground
		_press_ticks = BIG_TICKS   # one jump per press
	elif not is_on_floor():
		velocity.y = minf(velocity.y + gravity * delta, max_fall)

	velocity.x = Input.get_axis("ui_left", "ui_right") * run_speed
	_correct_corners(delta)
	move_and_slide()


# Corner correction: when a corner blocks the move by less than corner_px, shift the body past it.
func _correct_corners(delta: float) -> void:
	if is_on_floor() or corner_px <= 0:
		return

	# A ledge the feet clip from the side: lift the body onto it.
	var side := Vector2(velocity.x * delta, 0.0)
	if side.x != 0.0 and test_move(global_transform, side):
		for px in range(1, corner_px + 1):
			var lift := Vector2(0.0, -px)
			if not test_move(global_transform, lift) and not test_move(global_transform.translated(lift), side):
				global_position += lift
				break

	# A ceiling corner the head clips on the way up: slide the body sideways around it.
	var rise := Vector2(0.0, velocity.y * delta)
	if rise.y < 0.0 and test_move(global_transform, rise):
		var ways := [signf(velocity.x)] if velocity.x != 0.0 else [-1.0, 1.0]
		for px in range(1, corner_px + 1):
			for way in ways:
				var shift := Vector2(way * px, 0.0)
				if not test_move(global_transform, shift) and not test_move(global_transform.translated(shift), rise):
					global_position += shift
					return
