extends CanvasLayer
## Put this scene in Autoload so it remains present while the scene changes.

signal transition_finished(path: String, result: Error)

@export_range(1, 300) var cover_ticks: int = 33
@export_range(1, 300) var hold_ticks: int = 9
@export_range(1, 300) var uncover_ticks: int = 33
@export_range(0, 300) var wait_ticks: int = 9
@export_range(1.0, 32.0) var pixel_size: float = 1.0
@export var player_group: StringName = &"player"

@onready var cover: ColorRect = $Cover
var _effect: ShaderMaterial
var _uniforms: Dictionary = {}
var _tick := -1
var _start_frame := -1
var _scene_path: String
var _scene_error: Error
var _was_paused: bool
var _center := Vector2(0.5, 0.5)


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	cover.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_effect = cover.material as ShaderMaterial
	if _effect:
		_effect = _effect.duplicate()
		cover.material = _effect
		_cache_uniforms()
	_show_cover(0.0, false)


func change_scene(path: String) -> bool:
	if _tick >= 0 or path.is_empty() or _effect == null:
		return false

	var tree := get_tree()
	_was_paused = tree.paused
	_scene_error = OK
	_scene_path = path
	_start_frame = Engine.get_physics_frames()
	_tick = 0
	_aim()
	_show_cover(0.0, false)
	tree.paused = true
	return true


func is_transitioning() -> bool:
	return _tick >= 0


func _physics_process(_delta: float) -> void:
	if _tick < 0 or _start_frame == Engine.get_physics_frames():
		return

	_tick += 1
	if _tick <= cover_ticks:
		_show_cover(float(_tick) / cover_ticks, false)
		return

	var after_hold := _tick - cover_ticks - hold_ticks
	if _tick == cover_ticks + 1:
		_scene_error = get_tree().change_scene_to_file(_scene_path)
	if after_hold <= 0:
		return

	if after_hold == 1:
		_aim()
	if after_hold <= uncover_ticks:
		_show_cover(1.0 - float(after_hold) / uncover_ticks, true)
	if after_hold >= uncover_ticks + wait_ticks:
		_tick = -1
		get_tree().paused = _was_paused
		transition_finished.emit(_scene_path, _scene_error)


func _aim() -> void:
	var viewport_rect := get_viewport().get_visible_rect()
	var player := get_tree().get_first_node_in_group(player_group) as Node2D
	if player and viewport_rect.has_area():
		var player_screen := player.get_global_transform_with_canvas().origin
		_center = ((player_screen - viewport_rect.position) / viewport_rect.size).clamp(
			Vector2.ZERO, Vector2.ONE
		)
	else:
		_center = Vector2(0.5, 0.5)


func _show_cover(progress: float, reverse: bool) -> void:
	cover.visible = progress > 0.0
	_set_parameter(&"progress", progress)
	_set_parameter(&"reverse", reverse)
	_set_parameter(&"pixel_size", maxf(pixel_size, 1.0))
	_set_parameter(&"center", _center)


func _cache_uniforms() -> void:
	_uniforms.clear()
	if _effect and _effect.shader:
		for uniform in _effect.shader.get_shader_uniform_list():
			_uniforms[StringName(uniform.name)] = true


func _set_parameter(parameter: StringName, value: Variant) -> void:
	if _uniforms.has(parameter):
		_effect.set_shader_parameter(parameter, value)
