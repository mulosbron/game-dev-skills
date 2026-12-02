# Day and night through a color lookup table. Put this on a Sprite2D that shows your art in its day colors; keep
# palette_time.gdshader in the same folder. lut is a small PNG: row 0 holds the art's colors, one pixel each, and every
# row below says what each of those colors becomes at another time of day. Set time_of_day from your clock: 0 is row 0,
# 1.5 is halfway from row 1 to row 2, and after the last row it blends back into row 0.
# On _ready it replaces the sprite's texture with the index texture and sets its material.
extends Sprite2D

const SHADER = preload("palette_time.gdshader")

@export var lut: Texture2D
@export var time_of_day := 0.0:
	set(value):
		time_of_day = value
		if material is ShaderMaterial:
			material.set_shader_parameter("time_of_day", value)

var entries := 0                         # colors in row 0
var misses := 0                          # art pixels whose color is not in row 0; they get the nearest entry


func _ready() -> void:
	texture = ImageTexture.create_from_image(index_image(texture.get_image(), lut.get_image()))
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var m := ShaderMaterial.new()
	m.shader = SHADER
	m.set_shader_parameter("lut", lut)
	m.set_shader_parameter("time_of_day", time_of_day)
	material = m


# The art with every pixel's color swapped for its column in row 0, stored in red. Alpha stays as it was.
func index_image(art: Image, table: Image) -> Image:
	art = art.duplicate()
	art.decompress()
	art.convert(Image.FORMAT_RGBA8)
	table = table.duplicate()
	table.decompress()
	table.convert(Image.FORMAT_RGBA8)
	entries = table.get_width()
	assert(entries <= 256, "the red channel holds 256 columns at most")
	var column := {}
	for x in entries:
		column[_rgb(table.get_pixel(x, 0))] = x
	misses = 0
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
		push_warning("%d pixels have a color that is not in row 0 of the table" % misses)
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
