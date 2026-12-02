# Look-ahead: leads the player in the direction they move, independent of movement speed.
extends Camera2D

@export var target: Node2D
@export var lead_distance := 32.0   # px ahead while moving; 0 locks the camera on the player
@export var lead_rate := 3.4        # how fast the lead grows and fades, per second; 0 snaps

var _lead := Vector2.ZERO
var _last := Vector2.ZERO

func _ready() -> void:
	process_callback = CAMERA2D_PROCESS_PHYSICS
	_last = target.global_position
	global_position = _last

func _physics_process(delta: float) -> void:
	var pos := target.global_position
	var moved := pos - _last
	_last = pos
	var goal := moved.normalized() * lead_distance
	var alpha := 1.0 if lead_rate <= 0.0 else (1.0 - exp(-lead_rate * delta))
	_lead += (goal - _lead) * alpha
	global_position = pos + _lead
