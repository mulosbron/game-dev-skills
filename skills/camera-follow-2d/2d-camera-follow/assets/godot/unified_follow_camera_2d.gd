# Unified 2D Follow Camera for Godot 4.x supporting all 8 modes, pixel snapping, and additive screen shake.
extends Camera2D

enum Mode {
	LOCKED,
	SMOOTH,
	DEAD_ZONE,
	ROOM_BY_ROOM,
	LOOK_AHEAD,
	POINTS_OF_INTEREST,
	AIM_OFFSET,
	TWO_TARGETS,
}

@export var mode: Mode = Mode.SMOOTH
@export var target: Node2D
@export var second_target: Node2D
@export var snap_to_whole_pixels := false

@export_group("Smooth")
@export var smooth_rate := 2.6

@export_group("Dead Zone")
@export var dead_zone_half := Vector2(22.0, 18.0)

@export_group("Room by Room")
@export var room_size := Vector2(128.0, 128.0)
@export var slide_time := 0.55

@export_group("Look-Ahead")
@export var lead_distance := 32.0
@export var lead_rate := 3.4

@export_group("Points of Interest")
@export var poi_group := "camera_poi"
@export var poi_pull := 0.6
@export var poi_near := 24.0
@export var poi_far := 60.0
@export var poi_rate := 3.5

@export_group("Aim Offset")
@export var aim_share := 0.45
@export var aim_rate := 8.0
@export var use_mouse := true
@export var screen_space_aim := false

@export_group("Two Targets")
@export var two_target_padding := 104.0
@export var min_view := 128.0
@export var max_view := 240.0
@export var move_rate := 4.5
@export var zoom_rate := 3.5
@export var drop_distance := 0.0

var aim_point := Vector2.ZERO
var _cam_pos := Vector2.ZERO
var _lead := Vector2.ZERO
var _last_pos := Vector2.ZERO
var _room_from := Vector2.ZERO
var _room_to := Vector2.ZERO
var _room_time := 0.0
var _view := 128.0

func _ready() -> void:
	process_callback = CAMERA2D_PROCESS_PHYSICS
	if target:
		_last_pos = target.global_position
		_cam_pos = _room_centre(_last_pos) if mode == Mode.ROOM_BY_ROOM else _last_pos
		_room_from = _cam_pos
		_room_to = _cam_pos
		global_position = _cam_pos
	_view = min_view

func _ease(rate: float, delta: float) -> float:
	return 1.0 if rate <= 0.0 else (1.0 - exp(-rate * delta))

func _room_centre(point: Vector2) -> Vector2:
	return (point / room_size).floor() * room_size + room_size / 2.0

func _physics_process(delta: float) -> void:
	if target == null:
		return
	var p := target.global_position
	match mode:
		Mode.LOCKED:
			_cam_pos = p
		Mode.SMOOTH:
			_cam_pos += (p - _cam_pos) * _ease(smooth_rate, delta)
		Mode.DEAD_ZONE:
			_cam_pos.x = clampf(_cam_pos.x, p.x - dead_zone_half.x, p.x + dead_zone_half.x)
			_cam_pos.y = clampf(_cam_pos.y, p.y - dead_zone_half.y, p.y + dead_zone_half.y)
		Mode.ROOM_BY_ROOM:
			var c := _room_centre(p)
			if c != _room_to:
				_room_from = _cam_pos
				_room_to = c
				_room_time = 0.0
			_room_time += delta
			var t := 1.0 if slide_time <= 0.0 else minf(_room_time / slide_time, 1.0)
			_cam_pos = _room_from.lerp(_room_to, smoothstep(0.0, 1.0, t))
		Mode.LOOK_AHEAD:
			var moved := p - _last_pos
			_last_pos = p
			var goal := moved.normalized() * lead_distance
			_lead += (goal - _lead) * _ease(lead_rate, delta)
			_cam_pos = p + _lead
		Mode.POINTS_OF_INTEREST:
			var goal := p
			for poi in get_tree().get_nodes_in_group(poi_group):
				var to_poi: Vector2 = poi.global_position - p
				var w := smoothstep(poi_far, poi_near, to_poi.length())
				goal += to_poi * w * poi_pull
			_cam_pos += (goal - _cam_pos) * _ease(poi_rate, delta)
		Mode.AIM_OFFSET:
			var goal := p
			if use_mouse and screen_space_aim:
				var vp := get_viewport_rect().size
				var mouse_screen := get_viewport().get_mouse_position()
				goal = p + ((mouse_screen - vp / 2.0) / zoom) * aim_share
			else:
				if use_mouse:
					aim_point = get_global_mouse_position()
				goal = p + (aim_point - p) * aim_share
			_cam_pos += (goal - _cam_pos) * _ease(aim_rate, delta)
		Mode.TWO_TARGETS:
			var q := p
			if second_target != null:
				var cand := second_target.global_position
				if drop_distance <= 0.0 or p.distance_to(cand) <= drop_distance:
					q = cand
			var gap := (q - p).abs()
			var need := clampf(maxf(gap.x, gap.y) + two_target_padding, min_view, max_view)
			_view += (need - _view) * _ease(zoom_rate, delta)
			_cam_pos += ((p + q) / 2.0 - _cam_pos) * _ease(move_rate, delta)
			zoom = Vector2.ONE * get_viewport_rect().size.x / _view

	# Preserves Camera2D.offset for additive screen shake systems.
	global_position = _cam_pos.round() if snap_to_whole_pixels else _cam_pos
