# Room by room: holds the centre of the player's room and slides to the next room when crossed.
extends Camera2D

@export var target: Node2D
@export var room_size := Vector2(128, 128)   # one screen per room
@export var slide_time := 0.55               # seconds; 0 cuts straight to the new room

var _from := Vector2.ZERO
var _to := Vector2.ZERO
var _time := 0.0

func _ready() -> void:
	process_callback = CAMERA2D_PROCESS_PHYSICS
	_to = room_centre(target.global_position)
	_from = _to
	global_position = _to

func _physics_process(delta: float) -> void:
	var centre := room_centre(target.global_position)
	if centre != _to:
		_from = global_position
		_to = centre
		_time = 0.0
	_time += delta
	var t := 1.0 if slide_time <= 0.0 else minf(_time / slide_time, 1.0)
	global_position = _from.lerp(_to, smoothstep(0.0, 1.0, t))

func room_centre(point: Vector2) -> Vector2:
	return (point / room_size).floor() * room_size + room_size / 2.0
