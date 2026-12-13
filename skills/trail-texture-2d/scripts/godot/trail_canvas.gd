extends Node
class_name TrailCanvas
## Ping-pong SubViewport trail canvas for Godot 4.

@export var canvas_size: Vector2i = Vector2i(160, 104)
@export var fade_levels: int = 3
@export var trail_shader: Shader

var origin: Vector2i = Vector2i.ZERO
var _viewports: Array[SubViewport] = []
var _materials: Array[ShaderMaterial] = []
var _read_idx: int = 0
var _pending_dots: Array[Vector4] = []
var _pending_peaks: Array[float] = []
var _initialized: bool = false

func _ready() -> void:
	for i in 2:
		var vp := SubViewport.new()
		vp.size = canvas_size
		vp.use_hdr_2d = false
		vp.transparent_bg = false
		vp.render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
		vp.render_target_update_mode = SubViewport.UPDATE_DISABLED

		var rect := ColorRect.new()
		rect.size = Vector2(canvas_size)
		rect.color = Color.BLACK
		var mat := ShaderMaterial.new()
		mat.shader = trail_shader
		mat.set_shader_parameter("size", Vector2(canvas_size))
		mat.set_shader_parameter("fade", float(fade_levels) / 255.0)
		rect.material = mat

		vp.add_child(rect)
		add_child(vp)
		_viewports.append(vp)
		_materials.append(mat)

func add_dot(world_pos: Vector2, radius: Vector2, peak: float) -> void:
	if _pending_dots.size() >= 16:
		return
	_pending_dots.append(Vector4(world_pos.x, world_pos.y, radius.x, radius.y))
	_pending_peaks.append(peak)

func draw(new_origin: Vector2i) -> void:
	var scroll := Vector2i.ZERO if not _initialized else (new_origin - origin)
	origin = new_origin
	_initialized = true

	var write_idx := 1 - _read_idx
	var mat := _materials[write_idx]
	mat.set_shader_parameter("prev", _viewports[_read_idx].get_texture())
	mat.set_shader_parameter("scroll", Vector2(scroll))
	mat.set_shader_parameter("fade", float(fade_levels) / 255.0)

	var local_dots: Array[Vector4] = []
	for d in _pending_dots:
		local_dots.append(Vector4(d.x - origin.x, d.y - origin.y, d.z, d.w))
	mat.set_shader_parameter("count", local_dots.size())
	mat.set_shader_parameter("dots", local_dots)
	# A copy: the material may read the value later, after the list below is cleared.
	mat.set_shader_parameter("peaks", PackedFloat32Array(_pending_peaks))

	_viewports[write_idx].render_target_update_mode = SubViewport.UPDATE_ONCE
	_read_idx = write_idx
	_pending_dots.clear()
	_pending_peaks.clear()

func canvas_texture() -> ViewportTexture:
	return _viewports[_read_idx].get_texture()
