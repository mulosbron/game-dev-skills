@tool
extends EditorScript
# Run from Godot 4.2+ Script Editor: File > Run (Ctrl+Shift+X)
# Applies the recommended pixel-perfect Project Settings and saves project.godot.

const BASE_WIDTH := 384
const BASE_HEIGHT := 216
const WINDOW_OVERRIDE_WIDTH := 1920
const WINDOW_OVERRIDE_HEIGHT := 1080


func _run() -> void:
	ProjectSettings.set_setting("display/window/size/viewport_width", BASE_WIDTH)
	ProjectSettings.set_setting("display/window/size/viewport_height", BASE_HEIGHT)
	ProjectSettings.set_setting("display/window/size/window_width_override", WINDOW_OVERRIDE_WIDTH)
	ProjectSettings.set_setting("display/window/size/window_height_override", WINDOW_OVERRIDE_HEIGHT)
	ProjectSettings.set_setting("display/window/stretch/mode", "viewport")
	ProjectSettings.set_setting("display/window/stretch/scale_mode", "integer")

	# 0 = Nearest in Godot 4
	ProjectSettings.set_setting("rendering/textures/canvas_textures/default_texture_filter", 0)
	ProjectSettings.set_setting("rendering/2d/snap/snap_2d_transforms_to_pixel", true)
	ProjectSettings.set_setting("rendering/2d/snap/snap_2d_vertices_to_pixel", true)

	var err := ProjectSettings.save()
	if err == OK:
		print("Pixel-perfect settings saved (%dx%d base, viewport/integer, Nearest, 2D snap on)." % [BASE_WIDTH, BASE_HEIGHT])
	else:
		push_error("Failed to save ProjectSettings (error %d)." % err)
