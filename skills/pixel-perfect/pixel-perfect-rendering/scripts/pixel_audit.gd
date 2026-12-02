# pixel_audit.gd: lists what will make the pixel art in a scene look blurry,
# lumpy or pasted together.
#
# Use, from any script in the running game:
#   for line in PixelAudit.audit(get_tree().root): print(line)
class_name PixelAudit
extends RefCounted


static func audit(root: Node) -> PackedStringArray:
	var out := PackedStringArray()
	var window := root.get_window()
	var viewport := root.get_viewport()
	if viewport.canvas_item_default_texture_filter != Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST:
		out.append("Project: Default Texture Filter is not Nearest")
	if window.content_scale_mode != Window.CONTENT_SCALE_MODE_VIEWPORT:
		out.append("Project: Stretch Mode is not viewport")
	if window.content_scale_stretch != Window.CONTENT_SCALE_STRETCH_INTEGER:
		out.append("Project: Stretch Scale Mode is not integer")
	if not viewport.snap_2d_transforms_to_pixel:
		out.append("Project: Snap 2D Transforms to Pixel is off")
	if not viewport.snap_2d_vertices_to_pixel:
		out.append("Project: Snap 2D Vertices to Pixel is off")
	_walk(root, out)
	return out


static func _walk(node: Node, out: PackedStringArray) -> void:
	if node is CanvasItem and not node.texture_filter in [CanvasItem.TEXTURE_FILTER_PARENT_NODE, CanvasItem.TEXTURE_FILTER_NEAREST]:
		out.append("%s: its own texture filter is not Nearest" % node.get_path())
	if node is Sprite2D or node is AnimatedSprite2D or node is TileMapLayer:
		var size: Vector2 = node.global_scale.abs()
		if not size.is_equal_approx(Vector2.ONE):          # a flip (-1) is fine, a resize is not
			out.append("%s: drawn at scale %s, so its pixels are not the size of the others" % [node.get_path(), size])
		var turn := fmod(absf(node.global_rotation_degrees), 90.0)
		if minf(turn, 90.0 - turn) > 0.01:
			out.append("%s: rotated %d degrees, pixel art only survives 90 degree steps" % [node.get_path(), roundi(node.global_rotation_degrees)])
	if node is Camera2D and not node.zoom.is_equal_approx(node.zoom.round()):
		out.append("%s: zoom %s is not a whole number" % [node.get_path(), node.zoom])
	if node is Label:
		var font: Font = node.get_theme_font("font")
		if not font is FontFile or font.antialiasing != TextServer.FONT_ANTIALIASING_NONE:
			out.append("%s: its font is antialiased" % node.get_path())
	for child in node.get_children():
		_walk(child, out)
