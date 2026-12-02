# Extended Pixel Art Screen Transition Manager (Godot 4.x)
# Adds runtime switching between all 8 styles, toggleable instant mode,
# automatic pixel_size propagation, and lifecycle signals while preserving
# the exact 84-tick timing specification.
extends CanvasLayer

signal transition_started(target_path: String, style: Style)
signal scene_swapped(target_path: String)
signal transition_finished(target_path: String)

enum Style {
	FADE,
	STEPPED_FADE,
	BAYER_DITHER,
	PIXELATE,
	IRIS,
	DIAGONAL_WIPE,
	DIAMONDS,
	SHUTTERS,
}

const SHADER_PATHS := {
	Style.FADE: "shaders/01_fade.gdshader",
	Style.STEPPED_FADE: "shaders/02_stepped_fade.gdshader",
	Style.BAYER_DITHER: "shaders/03_bayer_dither.gdshader",
	Style.PIXELATE: "shaders/04_pixelate.gdshader",
	Style.IRIS: "shaders/05_iris.gdshader",
	Style.DIAGONAL_WIPE: "shaders/06_diagonal_wipe.gdshader",
	Style.DIAMONDS: "shaders/07_diamonds.gdshader",
	Style.SHUTTERS: "shaders/08_shutters.gdshader",
}

@export var enabled := true                        # Set false to restore instant room changes
@export var style: Style = Style.BAYER_DITHER:     # Default: Bayer dither
	set(value):
		style = value
		if is_node_ready():
			_apply_style()

@export var pixel_size := 1.0:                     # 1.0 for viewport stretch; window scale for canvas_items
	set(value):
		pixel_size = maxf(value, 1.0)
		if is_node_ready():
			_apply_pixel_size()

@export var out_ticks := 33
@export var hold_ticks := 9
@export var in_ticks := 33
@export var wait_ticks := 9
@export var player_group := &"player"

@onready var cover: ColorRect = $Cover
var _t := -1
var _path := ""
var _start := -1
var _shader_cache: Dictionary = {}


func _ready() -> void:
	layer = 100
	process_mode = Node.PROCESS_MODE_ALWAYS
	_apply_style()
	_show(0.0, false)


func set_style(new_style: Style) -> void:
	style = new_style


func set_pixel_size(new_pixel_size: float) -> void:
	pixel_size = new_pixel_size


func is_transitioning() -> bool:
	return _t >= 0


func change_scene(path: String) -> bool:
	if not enabled:
		get_tree().change_scene_to_file(path)
		return true
	if _t >= 0:
		return false
	_path = path
	_t = 0
	_start = Engine.get_physics_frames()
	_aim()
	get_tree().paused = true
	transition_started.emit(path, style)
	return true


func _physics_process(_delta: float) -> void:
	if _t < 0 or Engine.get_physics_frames() == _start:
		return
	_t += 1
	var t_in := _t - out_ticks - hold_ticks
	if _t <= out_ticks:
		_show(float(_t) / out_ticks, false)
	elif t_in <= 0:
		_show(1.0, false)
		if _t == out_ticks + 1:
			get_tree().change_scene_to_file(_path)
			scene_swapped.emit(_path)
	elif t_in <= in_ticks:
		if t_in == 1:
			_aim()
		_show(1.0 - float(t_in) / in_ticks, true)
	elif t_in == in_ticks + wait_ticks:
		var finished_path := _path
		_t = -1
		_show(0.0, false)
		get_tree().paused = false
		transition_finished.emit(finished_path)


func _apply_style() -> void:
	if not _shader_cache.has(style):
		var base_dir := (get_script() as Script).resource_path.get_base_dir()
		var shader_path := base_dir.path_join(SHADER_PATHS[style])
		_shader_cache[style] = load(shader_path)
	var mat := cover.material as ShaderMaterial
	if mat == null:
		mat = ShaderMaterial.new()
		cover.material = mat
	mat.shader = _shader_cache[style]
	_apply_pixel_size()


func _apply_pixel_size() -> void:
	var mat := cover.material as ShaderMaterial
	if mat != null:
		mat.set_shader_parameter("pixel_size", pixel_size)


func _show(progress: float, reverse: bool) -> void:
	var m := cover.material as ShaderMaterial
	if m != null:
		m.set_shader_parameter("progress", progress)
		m.set_shader_parameter("reverse", reverse)
	cover.visible = progress > 0.0


func _aim() -> void:
	var player := get_tree().get_first_node_in_group(player_group) as CanvasItem
	if player and cover.material is ShaderMaterial:
		var on_screen := player.get_global_transform_with_canvas().origin
		var vp_size := get_viewport().get_visible_rect().size
		if vp_size.x > 0.0 and vp_size.y > 0.0:
			(cover.material as ShaderMaterial).set_shader_parameter("center", on_screen / vp_size)
