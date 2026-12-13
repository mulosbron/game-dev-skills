extends Node
## Attach to a health owner or directly to the visual sprite. Call hit() before applying damage.

const EffectShader = preload("iframes.gdshader")
const Overlay = preload("iframes_extras.gd")
const JITTER_STEPS := [-1, 1, 0, 1, -1, 0]
const RAINBOW_COLORS := [
	Color8(255, 70, 70), Color8(255, 170, 50), Color8(250, 230, 60),
	Color8(90, 220, 90), Color8(70, 170, 255), Color8(190, 110, 255),
]
const PAUSE_KEY := &"_iframe_pause_owners"

enum Look {
	NONE, BLINK, SEE_THROUGH, FADE, FLASH_RED, FLASH_WHITE, DARK, RAINBOW,
	JITTER, SQUASH, OUTLINE, ECHO, BUBBLE, SPARKLES,
}

@export var look := Look.BLINK
@export var duration_ticks := 90
@export var hit_stop_ticks := 4
@export var sprite: Node2D

var k := -1
var _visual: Node2D
var _saved := {}
var _material: ShaderMaterial
var _rear: Overlay
var _front: Overlay
var _pause_tree: SceneTree
var _active_duration := 0
var _freeze_duration := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_physics_priority = -1000
	_material = ShaderMaterial.new()
	_material.shader = EffectShader


func _exit_tree() -> void:
	cancel()


func hit() -> bool:
	if k >= 0:
		return false
	if look == Look.NONE or duration_ticks <= 0:
		return true
	_active_duration = duration_ticks
	_freeze_duration = mini(maxi(0, hit_stop_ticks), duration_ticks)
	_visual = sprite if is_instance_valid(sprite) else get_parent() as Node2D
	if _visual is Sprite2D or _visual is AnimatedSprite2D:
		_saved = {
			"visible": _visual.visible, "modulate": _visual.modulate, "offset": _visual.get("offset"),
			"position": _visual.position, "scale": _visual.scale, "material": _visual.material,
			"parent_mat": _visual.use_parent_material,
		}
	else:
		_visual = null
	k = 0
	if _freeze_duration > 0 and is_inside_tree():
		_begin_pause()
	_apply()
	return true


func _physics_process(_delta: float) -> void:
	if k < 0:
		return
	k += 1
	if k >= _freeze_duration:
		_end_pause()
	if k >= _active_duration:
		cancel()
	else:
		_apply()


func cancel() -> void:
	_restore()
	for overlay in [_rear, _front]:
		if is_instance_valid(overlay):
			overlay.hide()
			overlay.queue_free()
	_front = null
	_rear = null
	_visual = null
	_saved.clear()
	k = -1
	_end_pause()


func _restore() -> void:
	if not is_instance_valid(_visual):
		return
	_visual.visible = _saved.visible
	_visual.modulate = _saved.modulate
	_visual.set("offset", _saved.offset)
	_visual.position = _saved.position
	_visual.scale = _saved.scale
	_visual.material = _saved.material
	_visual.use_parent_material = _saved.parent_mat


func _apply() -> void:
	if not is_instance_valid(_visual):
		return
	_restore()
	var even_flash := floori(k / 5.0) % 2 == 0
	var even_blink := floori(k / 4.0) % 2 == 0
	var bounds := _sprite_bounds()
	for overlay in [_rear, _front]:
		if is_instance_valid(overlay):
			overlay.hide()
	match look:
		Look.BLINK:
			_visual.visible = _saved.visible and even_blink
		Look.SEE_THROUGH:
			_set_opacity(0.45)
		Look.FADE:
			_set_opacity(0.625 + 0.375 * cos(TAU * k / 15.0))
		Look.FLASH_RED:
			if even_flash:
				_recolor(1, Color8(240, 46, 46), bounds)
		Look.FLASH_WHITE:
			if even_flash:
				_recolor(2, Color8(255, 255, 250), bounds)
		Look.DARK:
			if even_flash:
				_recolor(2, Color8(28, 22, 44), bounds)
		Look.RAINBOW:
			_recolor(1, RAINBOW_COLORS[floori(k / 3.0) % RAINBOW_COLORS.size()], bounds)
		Look.JITTER:
			_visual.set("offset", Vector2(_saved.offset) + Vector2(JITTER_STEPS[floori(k / 2.0) % 6], 0))
		Look.SQUASH:
			var squeeze := roundf(2.0 * sin(TAU * k / 20.0))
			var old_scale := Vector2(_saved.scale)
			var size := bounds.size.max(Vector2.ONE)
			var anchor := Vector2(bounds.get_center().x, bounds.end.y)
			_visual.scale = old_scale * Vector2(1.0 + squeeze / size.x, 1.0 - squeeze / size.y)
			_visual.position += (anchor * (old_scale - _visual.scale)).rotated(_visual.rotation)
		Look.OUTLINE:
			var paint := Color8(236, 52, 52) if even_flash else Color8(255, 210, 64)
			_recolor(3, paint, bounds, 1)
		Look.ECHO:
			var age := k % 12
			var paint := Color(1.0, 1.0, 240.0 / 255.0, pow(1.0 - age / 12.0, 0.7))
			_recolor(3, paint, bounds, 1 + floori(age / 2.0))
		Look.BUBBLE:
			if k < _active_duration - 24 or even_blink:
				_get_overlay(true).display(bounds, k, true)
		Look.SPARKLES:
			_get_overlay(false).display(bounds, k, false)
			_get_overlay(true).display(bounds, k, false)


func _get_overlay(front: bool) -> Overlay:
	var overlay := _front if front else _rear
	if not is_instance_valid(overlay):
		overlay = Overlay.new()
		overlay.show_behind_parent = not front
		_visual.add_child(overlay)
		if front:
			_front = overlay
		else:
			_rear = overlay
	return overlay


func _set_opacity(alpha: float) -> void:
	var tint: Color = _saved.modulate
	tint.a *= alpha
	_visual.modulate = tint


func _current_texture() -> Texture2D:
	if _visual is Sprite2D:
		return _visual.texture
	var frames: SpriteFrames = _visual.sprite_frames
	if frames != null and frames.has_animation(_visual.animation):
		return frames.get_frame_texture(_visual.animation, _visual.frame)
	return null


func _sprite_bounds() -> Rect2:
	if _visual is Sprite2D:
		return _visual.get_rect()
	var texture := _current_texture()
	var size := texture.get_size() if texture != null else Vector2.ONE
	var origin: Vector2 = _visual.get("offset")
	if _visual.get("centered"):
		origin -= size / 2.0
	return Rect2(origin, size)


func _uv_bounds(texture: Texture2D) -> Rect2:
	var source := Rect2(Vector2.ZERO, texture.get_size())
	var atlas_size := texture.get_size()
	if texture is AtlasTexture and texture.atlas != null:
		source = texture.region
		atlas_size = texture.atlas.get_size()
	if _visual is Sprite2D:
		if _visual.region_enabled:
			source = Rect2(source.position + _visual.region_rect.position, _visual.region_rect.size)
		var frame_size := source.size / Vector2(_visual.hframes, _visual.vframes)
		source = Rect2(source.position + Vector2(_visual.frame_coords) * frame_size, frame_size)
	return Rect2(source.position / atlas_size, source.size / atlas_size)


func _recolor(mode: int, color: Color, bounds: Rect2, distance := 0) -> void:
	var texture := _current_texture()
	if texture == null:
		return
	var uv := _uv_bounds(texture)
	_material.set_shader_parameter(&"effect", mode)
	_material.set_shader_parameter(&"paint", color)
	_material.set_shader_parameter(&"radius", distance)
	_material.set_shader_parameter(&"local_middle", bounds.get_center())
	_material.set_shader_parameter(&"uv_start", uv.position)
	_material.set_shader_parameter(&"uv_end", uv.end)
	_visual.use_parent_material = false
	_visual.material = _material


func _begin_pause() -> void:
	_pause_tree = get_tree()
	var entry: Dictionary = _pause_tree.get_meta(PAUSE_KEY, {"owners": 0, "was_paused": _pause_tree.paused})
	entry.owners += 1
	_pause_tree.set_meta(PAUSE_KEY, entry)
	_pause_tree.paused = true


func _end_pause() -> void:
	if not is_instance_valid(_pause_tree):
		return
	var entry: Dictionary = _pause_tree.get_meta(PAUSE_KEY)
	entry.owners -= 1
	if entry.owners == 0:
		_pause_tree.paused = entry.was_paused
		_pause_tree.remove_meta(PAUSE_KEY)
	_pause_tree = null
