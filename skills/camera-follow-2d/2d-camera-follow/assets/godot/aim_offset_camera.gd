# Aim offset: moves part of the way toward the cursor (or custom aim_point for gamepad/lock-on).
extends Camera2D

@export var target: Node2D
@export var aim_share := 0.45     # share of the way to the cursor; 0 keeps the camera on the player
@export var follow_rate := 8.0    # per second; 0 snaps
@export var use_mouse := true     # off: set aim_point yourself (gamepad stick, locked-on enemy)

var aim_point := Vector2.ZERO

func _ready() -> void:
	process_callback = CAMERA2D_PROCESS_PHYSICS
	global_position = target.global_position

func _physics_process(delta: float) -> void:
	if use_mouse:
		aim_point = get_global_mouse_position()
	var pos := target.global_position
	var goal := pos + (aim_point - pos) * aim_share
	var alpha := 1.0 if follow_rate <= 0.0 else (1.0 - exp(-follow_rate * delta))
	global_position += (goal - global_position) * alpha
