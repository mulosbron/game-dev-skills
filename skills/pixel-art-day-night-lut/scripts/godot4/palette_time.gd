extends Sprite2D
## Converts this sprite's source image to indices and applies the local clock shader.

const LOCAL_SHADER := preload("palette_time.gdshader")

@export var palette_lut: Texture2D
@export var time_of_day: float = 0.0:
	set(value):
		time_of_day = value
		if _palette_material:
			_palette_material.set_shader_parameter(&"time_of_day", value)
@export var enable_on_ready := true

var _palette_material: ShaderMaterial
var _original_texture: Texture2D
var _original_material: Material
var _original_filter: TextureFilter


func _ready() -> void:
	if enable_on_ready and palette_lut:
		enable_palette()


func enable_palette() -> bool:
	if _palette_material:
		return true
	var indexed := make_index_texture(texture, palette_lut)
	if not indexed:
		return false

	_original_texture = texture
	_original_material = material
	_original_filter = texture_filter
	_palette_material = create_material(palette_lut, LOCAL_SHADER)
	_palette_material.set_shader_parameter(&"time_of_day", time_of_day)
	texture = indexed
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	material = _palette_material
	return true


func disable_palette() -> void:
	if not _palette_material:
		return
	texture = _original_texture
	material = _original_material
	texture_filter = _original_filter
	_palette_material = null
	_original_texture = null
	_original_material = null


static func create_material(lut: Texture2D, shader: Shader) -> ShaderMaterial:
	var result := ShaderMaterial.new()
	result.shader = shader
	result.set_shader_parameter(&"palette_lut", lut)
	return result


static func make_index_texture(source: Texture2D, lut: Texture2D) -> ImageTexture:
	if not source or not lut:
		return null
	var art := source.get_image()
	var palette := lut.get_image()
	if art == null or art.is_empty() or palette == null or palette.is_empty():
		return null
	if palette.get_width() > 256:
		push_error("A single-channel index texture supports at most 256 palette columns.")
		return null
	for image in [art, palette]:
		if image.is_compressed() and image.decompress() != OK:
			push_error("Cannot read the compressed image. Import it as Lossless.")
			return null

	art.convert(Image.FORMAT_RGBA8)
	art.clear_mipmaps()
	var palette_keys: Array[Vector3i] = []
	var columns: Dictionary = {}
	for column in range(palette.get_width()):
		var key := _rgb(palette.get_pixel(column, 0))
		palette_keys.append(key)
		if not columns.has(key):
			columns[key] = column

	var image_data := art.get_data()
	var misses := 0
	var matched_nearest: Dictionary = {}
	for offset in range(0, image_data.size(), 4):
		var has_alpha := image_data[offset + 3] != 0
		var index := 0
		if has_alpha:
			var key := Vector3i(image_data[offset], image_data[offset + 1], image_data[offset + 2])
			if columns.has(key):
				index = columns[key]
			else:
				misses += 1
				if not matched_nearest.has(key):
					matched_nearest[key] = _nearest_column(key, palette_keys)
				index = matched_nearest[key]
		image_data[offset] = index
		image_data[offset + 1] = 0
		image_data[offset + 2] = 0

	if misses:
		push_warning("%d pixel(s) were matched to the nearest day palette color." % misses)
	var result := Image.create_from_data(art.get_width(), art.get_height(), false,
		Image.FORMAT_RGBA8, image_data)
	return ImageTexture.create_from_image(result)


static func _rgb(color: Color) -> Vector3i:
	return Vector3i(color.r8, color.g8, color.b8)


static func _nearest_column(color: Vector3i, palette: Array[Vector3i]) -> int:
	var best_index := 0
	var best_distance := 3 * 256 * 256
	for index in range(palette.size()):
		var distance := (color - palette[index]).length_squared()
		if distance < best_distance:
			best_index = index
			best_distance = distance
	return best_index
