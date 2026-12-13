extends Node
## Drives a shared Shader Global and caches indices for sprites using the same source.
## Declare "time_of_day" as a float in Project Settings > Shader Globals.

const PaletteSprite := preload("palette_time.gd")
const GLOBAL_SHADER := preload("palette_time_global.gdshader")

@export var palette_lut: Texture2D
@export var target_group: StringName = &"day_night_palette"
@export var autoplay := true
@export_range(0.01, 600.0) var seconds_per_row := 6.0
@export var hold_row := 3
@export_range(0.0, 600.0) var hold_seconds := 0.0
@export var time_of_day := 0.0

class SpriteState:
	var texture: Texture2D
	var material: Material
	var filter: CanvasItem.TextureFilter

var _cached_lut: Texture2D
var _material: ShaderMaterial
var _indices: Dictionary = {}
var _sources: Dictionary = {}
var _hold_remaining := 0.0


func _ready() -> void:
	for node in get_tree().get_nodes_in_group(target_group):
		if node is Sprite2D:
			apply_to(node)
	set_time_of_day(time_of_day)


func _process(delta: float) -> void:
	if autoplay and palette_lut:
		advance_clock(delta)


func apply_to(sprite: Sprite2D) -> bool:
	if not palette_lut or not sprite.texture:
		return false
	if _cached_lut != palette_lut:
		_cached_lut = palette_lut
		_material = PaletteSprite.create_material(palette_lut, GLOBAL_SHADER)
		_indices.clear()
	if sprite.material == _material:
		return true

	var id := sprite.get_instance_id()
	var previous: SpriteState = _sources.get(id)
	var source := previous.texture if previous else sprite.texture
	if not _indices.has(source):
		var indexed := PaletteSprite.make_index_texture(source, palette_lut)
		if not indexed:
			return false
		_indices[source] = indexed
	if not previous:
		previous = SpriteState.new()
		previous.texture = source
		previous.material = sprite.material
		previous.filter = sprite.texture_filter
		_sources[id] = previous
		sprite.tree_exiting.connect(restore.bind(sprite), CONNECT_ONE_SHOT)
	sprite.texture = _indices[source]
	sprite.material = _material
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	return true


func restore(sprite: Sprite2D) -> void:
	var id := sprite.get_instance_id()
	var previous: SpriteState = _sources.get(id)
	if not previous:
		return
	sprite.texture = previous.texture
	sprite.material = previous.material
	sprite.texture_filter = previous.filter
	_sources.erase(id)
	var callback := restore.bind(sprite)
	if sprite.tree_exiting.is_connected(callback):
		sprite.tree_exiting.disconnect(callback)


func set_time_of_day(value: float) -> void:
	time_of_day = fposmod(value, float(_rows()))
	_hold_remaining = 0.0
	_write_clock()


func advance_clock(delta: float) -> void:
	var remaining := maxf(delta, 0.0)
	var row_seconds := maxf(0.01, seconds_per_row)
	var rows := float(_rows())
	var valid_hold := hold_seconds > 0.0 and hold_row >= 0 and hold_row < int(rows)
	while remaining > 0.0:
		if _hold_remaining > 0.0:
			var held := minf(remaining, _hold_remaining)
			_hold_remaining -= held
			remaining -= held
			if remaining <= 0.0:
				break
		if not valid_hold:
			time_of_day = fposmod(time_of_day + remaining / row_seconds, rows)
			break
		var row_delta := fposmod(float(hold_row) - time_of_day, rows)
		if is_zero_approx(row_delta):
			row_delta = rows
		var until_hold := row_delta * row_seconds
		if remaining < until_hold:
			time_of_day = fposmod(time_of_day + remaining / row_seconds, rows)
			break
		remaining -= until_hold
		time_of_day = float(hold_row)
		_hold_remaining = hold_seconds
		# Skip whole cycles after arriving at the start of a hold.
		remaining = fposmod(remaining, rows * row_seconds + hold_seconds)
	_write_clock()


func _rows() -> int:
	return maxi(1, palette_lut.get_height()) if palette_lut else 1


func _write_clock() -> void:
	RenderingServer.global_shader_parameter_set(&"time_of_day", time_of_day)
