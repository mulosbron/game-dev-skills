# Production manager for multi-sprite / multi-layer Godot 4 games.
# - Builds each source texture's index texture ONCE and shares it across all nodes using that texture.
# - Drives the global shader uniform `time_of_day` (or per-material fallback).
# - Supports holding on a row (e.g. hold at 3.0 for extended night) and clean toggle off/on.
# - Leave UI CanvasLayers out of `register_sprite` so HUD elements remain unaffected.
class_name PaletteTimeManager
extends Node

const GLOBAL_SHADER := preload("palette_time_global.gdshader")
const LOCAL_SHADER := preload("palette_time.gdshader")

@export var lut: Texture2D
@export var use_global_uniform := true
@export var seconds_per_row := 6.0        # ~6s per row is convenient while testing
@export var auto_advance := true
@export var hold_night_seconds := 0.0     # > 0 holds time_of_day at row 3.0 before advancing to dawn
@export var time_of_day := 0.0:
	set(value):
		time_of_day = value
		_sync_shader_time()

var _index_cache: Dictionary = {}         # Texture2D -> ImageTexture
var _originals: Dictionary = {}           # Sprite2D -> { "texture": Texture2D, "material": Material }
var _shared_material: ShaderMaterial
var _night_hold_timer := 0.0
var _enabled := true


func _ready() -> void:
	_build_shared_material()
	_sync_shader_time()


func _process(delta: float) -> void:
	if not auto_advance or not _enabled or lut == null:
		return
	var rows := float(lut.get_height())
	if rows <= 0.0 or seconds_per_row <= 0.0:
		return

	if hold_night_seconds > 0.0 and _night_hold_timer > 0.0:
		_night_hold_timer = maxf(0.0, _night_hold_timer - delta)
		return

	var prev := fposmod(time_of_day, rows)
	var next := prev + (delta / seconds_per_row)
	if hold_night_seconds > 0.0 and prev < 3.0 and next >= 3.0:
		time_of_day = 3.0
		_night_hold_timer = hold_night_seconds
	else:
		time_of_day = fposmod(next, rows)


func register_sprite(sprite: Sprite2D) -> void:
	if sprite == null or sprite.texture == null or lut == null:
		return
	if not _originals.has(sprite):
		_originals[sprite] = {
			"texture": sprite.texture,
			"material": sprite.material,
		}
	var src_tex: Texture2D = _originals[sprite]["texture"]
	if not _index_cache.has(src_tex):
		_index_cache[src_tex] = ImageTexture.create_from_image(
			_build_index(src_tex.get_image(), lut.get_image())
		)
	if _enabled:
		sprite.texture = _index_cache[src_tex]
		sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		sprite.material = _shared_material


func set_cycle_enabled(enabled: bool) -> void:
	_enabled = enabled
	for sprite in _originals.keys():
		if not is_instance_valid(sprite):
			continue
		var orig: Dictionary = _originals[sprite]
		if enabled:
			sprite.texture = _index_cache[orig["texture"]]
			sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
			sprite.material = _shared_material
		else:
			sprite.texture = orig["texture"]
			sprite.material = orig["material"]


func _build_shared_material() -> void:
	_shared_material = ShaderMaterial.new()
	_shared_material.shader = GLOBAL_SHADER if use_global_uniform else LOCAL_SHADER
	_shared_material.set_shader_parameter("lut", lut)
	if not use_global_uniform:
		_shared_material.set_shader_parameter("time_of_day", time_of_day)


func _sync_shader_time() -> void:
	if use_global_uniform:
		RenderingServer.global_shader_parameter_set("time_of_day", time_of_day)
	elif _shared_material != null:
		_shared_material.set_shader_parameter("time_of_day", time_of_day)


func _build_index(art: Image, table: Image) -> Image:
	art = art.duplicate()
	art.decompress()
	art.convert(Image.FORMAT_RGBA8)
	table = table.duplicate()
	table.decompress()
	table.convert(Image.FORMAT_RGBA8)
	var entries := table.get_width()
	assert(entries <= 256, "the red channel holds 256 columns at most")
	var column := {}
	for x in entries:
		column[_rgb(table.get_pixel(x, 0))] = x
	var misses := 0
	var out := Image.create(art.get_width(), art.get_height(), false, Image.FORMAT_RGBA8)
	for y in art.get_height():
		for x in art.get_width():
			var c := art.get_pixel(x, y)
			if c.a8 == 0:
				continue
			var i: int = column.get(_rgb(c), -1)
			if i < 0:
				i = _nearest(c, table)
				misses += 1
			out.set_pixel(x, y, Color8(i, 0, 0, c.a8))
	if misses > 0:
		push_warning("PaletteTimeManager: %d pixels are not in row 0 of the table" % misses)
	return out


func _rgb(c: Color) -> int:
	return (c.r8 << 16) | (c.g8 << 8) | c.b8


func _nearest(c: Color, table: Image) -> int:
	var best := 0
	var best_d := INF
	for x in table.get_width():
		var t := table.get_pixel(x, 0)
		var d := Vector3(c.r - t.r, c.g - t.g, c.b - t.b).length_squared()
		if d < best_d:
			best_d = d
			best = x
	return best
