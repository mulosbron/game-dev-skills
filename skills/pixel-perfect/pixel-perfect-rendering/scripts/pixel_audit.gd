class_name PixelAudit
extends RefCounted
## Lists everything in a running Godot 4 scene that breaks pixel-perfect rendering.
##
##   for line in PixelAudit.audit(get_tree().root): print(line)
##
## Checks project settings, then every node: own texture filter that is not Nearest,
## sprite/tilemap total scale other than 1 (flips allowed), rotation off the
## 90-degree grid, fractional Camera2D zoom, labels with an antialiased font.

const EPS := 0.001


static func audit(root: Node) -> PackedStringArray:
	var report := PackedStringArray()
	_check_project(report)
	if root != null:
		_visit(root, report)
	return report


static func _check_project(report: PackedStringArray) -> void:
	var expect := [
		["rendering/textures/canvas_textures/default_texture_filter", 0, "Default Texture Filter is not Nearest"],
		["display/window/stretch/mode", "viewport", "Stretch Mode is not viewport"],
		["display/window/stretch/scale_mode", "integer", "Stretch Scale Mode is not integer"],
		["rendering/2d/snap/snap_2d_transforms_to_pixel", true, "Snap 2D Transforms to Pixel is off"],
		["rendering/2d/snap/snap_2d_vertices_to_pixel", true, "Snap 2D Vertices to Pixel is off"],
	]
	for item in expect:
		var value = ProjectSettings.get_setting(item[0])
		if value != item[1]:
			report.append("Project: %s (%s = %s)" % [item[2], item[0], value])


static func _visit(node: Node, report: PackedStringArray) -> void:
	var where: String = str(node.get_path()) if node.is_inside_tree() else String(node.name)
	if node is CanvasItem:
		var f := (node as CanvasItem).texture_filter
		if f != CanvasItem.TEXTURE_FILTER_PARENT_NODE and f != CanvasItem.TEXTURE_FILTER_NEAREST:
			report.append("%s: own texture filter is not Nearest" % where)
	if node is Sprite2D or node is AnimatedSprite2D or node is TileMapLayer:
		var n2 := node as Node2D
		var s := n2.global_scale.abs()
		if absf(s.x - 1.0) > EPS or absf(s.y - 1.0) > EPS:
			report.append("%s: total scale is %s, not 1" % [where, n2.global_scale])
		var quarter_turns := n2.global_rotation / (PI * 0.5)
		if absf(quarter_turns - roundf(quarter_turns)) > EPS:
			report.append("%s: rotated %.1f degrees, not a multiple of 90" % [where, rad_to_deg(n2.global_rotation)])
	if node is Camera2D:
		var z := (node as Camera2D).zoom
		if absf(z.x - roundf(z.x)) > EPS or absf(z.y - roundf(z.y)) > EPS or z.x < 1.0 - EPS:
			report.append("%s: camera zoom %s is not a whole number" % [where, z])
	if node is Label:
		var font := (node as Label).get_theme_font("font")
		if _antialiased(font):
			report.append("%s: label font is antialiased" % where)
	for child in node.get_children():
		_visit(child, report)


static func _antialiased(font: Font) -> bool:
	if font is FontFile:
		return (font as FontFile).antialiasing != TextServer.FONT_ANTIALIASING_NONE
	if font is SystemFont:
		return (font as SystemFont).antialiasing != TextServer.FONT_ANTIALIASING_NONE
	if font is FontVariation:
		return _antialiased((font as FontVariation).base_font)
	return false
