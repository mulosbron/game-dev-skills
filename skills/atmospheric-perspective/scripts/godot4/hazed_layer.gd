extends Sprite2D
## Put on each parallax layer's Sprite2D, with atmospheric_perspective.gdshader as its material.
## The layer texture and the sky must have the same height so their rows line up.

@export var sky: Texture2D
@export_range(0.0, 1.0) var amount := 0.0
@export_range(0.0, 1.0) var mist := 0.0


func _ready() -> void:
	# Each layer needs its own material, otherwise they all share one set of numbers.
	var own := material.duplicate() as ShaderMaterial
	material = own
	own.set_shader_parameter("sky_rows", row_colors(sky.get_image()))
	var bounds := art_bounds(texture.get_image())
	own.set_shader_parameter("art_top", float(bounds.x))
	own.set_shader_parameter("art_bottom", float(bounds.y))
	own.set_shader_parameter("amount", amount)
	own.set_shader_parameter("mist", mist)


## Average colour of every sky row, as a texture one pixel wide.
static func row_colors(image: Image) -> ImageTexture:
	var column := Image.create_empty(1, image.get_height(), false, Image.FORMAT_RGB8)
	for y in image.get_height():
		var sum := Vector3.ZERO
		for x in image.get_width():
			var c := image.get_pixel(x, y)
			sum += Vector3(c.r8, c.g8, c.b8)
		var mean := sum / image.get_width()
		column.set_pixel(0, y, Color8(int(floor(mean.x + 0.5)), int(floor(mean.y + 0.5)), int(floor(mean.z + 0.5))))
	return ImageTexture.create_from_image(column)


## (first opaque row, last opaque row + 1); the whole height when nothing is opaque.
static func art_bounds(image: Image) -> Vector2i:
	var top := -1
	var bottom := 0
	for y in image.get_height():
		for x in image.get_width():
			if image.get_pixel(x, y).a8 > 0:
				if top < 0:
					top = y
				bottom = y + 1
				break
	return Vector2i(0, image.get_height()) if top < 0 else Vector2i(top, bottom)
