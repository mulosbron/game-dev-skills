class_name CameraFollow2D
extends Camera2D

enum Mode { LOCKED, SMOOTH, DEAD_ZONE, ROOMS, LOOK_AHEAD, POINTS, AIM, TWO_TARGETS }

@export var mode: Mode = Mode.SMOOTH
@export var target_path: NodePath
@export var second_target_path: NodePath
@export var view_size := Vector2(128.0, 128.0)
@export var smooth_rate := 2.6
@export var dead_zone_half_px := Vector2(22.0, 18.0)
@export var room_size := Vector2(128.0, 128.0)
@export var room_transition_sec := 0.55
@export var look_ahead_dist := 32.0
@export var look_ahead_rate := 3.4
@export var aim_share := 0.45
@export var aim_rate := 8.0
@export var use_mouse := true
## World point to aim at when use_mouse is off (gamepad stick, lock-on target).
@export var aim_point := Vector2.ZERO
@export var poi_group: StringName = &"camera_poi"
@export var poi_outer_px := 60.0
@export var poi_inner_px := 24.0
@export var poi_pull := 0.6
@export var poi_rate := 3.5
@export var two_pad_px := 104.0
@export var two_min_span_px := 128.0
@export var two_max_span_px := 240.0
@export var two_move_rate := 4.5
@export var two_zoom_rate := 3.5

var _target: Node2D
var _second: Node2D
var _last_player_position := Vector2.ZERO
var _previous_mode := -1
var _lead := Vector2.ZERO
var _room_origin := Vector2.ZERO
var _room_goal := Vector2.ZERO
var _room_age := 0.0
var _room_initialized := false
var _span := 0.0
var _normal_zoom := Vector2.ONE


func _ready() -> void:
	process_physics_priority = 300
	process_callback = CAMERA2D_PROCESS_PHYSICS
	position_smoothing_enabled = false
	drag_horizontal_enabled = false
	drag_vertical_enabled = false
	_target = get_node_or_null(target_path) as Node2D
	_second = get_node_or_null(second_target_path) as Node2D
	_normal_zoom = zoom
	_span = maxf(1.0, view_size.x)
	if not is_instance_valid(_target):
		return
	_last_player_position = _target.global_position
	global_position = _last_player_position
	if mode == Mode.ROOMS:
		_update_room(_last_player_position, 0.0)


func _physics_process(delta: float) -> void:
	if not is_instance_valid(_target):
		return
	var player := _target.global_position
	if _previous_mode == Mode.TWO_TARGETS and mode != Mode.TWO_TARGETS:
		zoom = _normal_zoom
		_span = maxf(1.0, view_size.x)
	if _previous_mode == Mode.ROOMS and mode != Mode.ROOMS:
		_room_initialized = false
	if mode != Mode.LOOK_AHEAD:
		_lead = Vector2.ZERO

	match mode:
		Mode.LOCKED:
			global_position = player
		Mode.SMOOTH:
			_follow(player, smooth_rate, delta)
		Mode.DEAD_ZONE:
			var bounds := dead_zone_half_px.abs()
			var displacement := global_position - player
			global_position = player + displacement.clamp(-bounds, bounds)
		Mode.ROOMS:
			_update_room(player, delta)
		Mode.LOOK_AHEAD:
			var direction := _last_player_position.direction_to(player)
			_lead = _lead.lerp(direction * look_ahead_dist, _blend(look_ahead_rate, delta))
			global_position = player + _lead
		Mode.POINTS:
			_follow(player + _poi_offset(player), poi_rate, delta)
		Mode.AIM:
			var focus := get_global_mouse_position() if use_mouse else aim_point
			_follow(player.lerp(focus, aim_share), aim_rate, delta)
		Mode.TWO_TARGETS:
			var other := _second.global_position if is_instance_valid(_second) else player
			_follow((player + other) * 0.5, two_move_rate, delta)
			var separation := (other - player).abs()
			var aspect := maxf(1.0, view_size.x) / maxf(1.0, view_size.y)
			var span_needed := maxf(separation.x + two_pad_px, (separation.y + two_pad_px) * aspect)
			var span_low := maxf(1.0, two_min_span_px)
			var desired := clampf(span_needed, span_low, maxf(span_low, two_max_span_px))
			_span = lerpf(_span, desired, _blend(two_zoom_rate, delta))
			zoom = _normal_zoom * maxf(1.0, view_size.x) / _span

	_last_player_position = player
	_previous_mode = mode


func _follow(goal: Vector2, rate: float, delta: float) -> void:
	global_position = global_position.lerp(goal, _blend(rate, delta))


func _blend(rate: float, delta: float) -> float:
	return 1.0 if rate <= 0.0 else 1.0 - exp(-rate * delta)


func _update_room(player: Vector2, delta: float) -> void:
	var dimensions := room_size.abs().max(Vector2.ONE)
	var center := ((player / dimensions).floor() + Vector2(0.5, 0.5)) * dimensions
	if not _room_initialized:
		_room_origin = center
		_room_goal = center
		_room_initialized = true
	elif center != _room_goal:
		_room_origin = global_position
		_room_goal = center
		_room_age = 0.0
	_room_age += delta
	var fraction := 1.0 if room_transition_sec <= 0.0 else clampf(_room_age / room_transition_sec, 0.0, 1.0)
	global_position = _room_origin.lerp(_room_goal, smoothstep(0.0, 1.0, fraction))


func _poi_offset(player: Vector2) -> Vector2:
	var offset_sum := Vector2.ZERO
	for node in get_tree().get_nodes_in_group(poi_group):
		if not node is Node2D:
			continue
		var offset_to_poi: Vector2 = node.global_position - player
		var distance := offset_to_poi.length()
		if distance >= poi_outer_px:
			continue
		var weight := 1.0
		if poi_outer_px > poi_inner_px:
			weight -= smoothstep(poi_inner_px, poi_outer_px, distance)
		offset_sum += offset_to_poi * (weight * poi_pull)
	return offset_sum
