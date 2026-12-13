extends Node
## Press the key to step every listed occluder through its looks
## (fade, dither, dithered fade, cutout, silhouette, outline).
## Press the alert key to toggle alert_ratio between 0 and 1 (silhouette alarm color).

@export var occluders: Array[NodePath] = []
@export var cycle_key := KEY_TAB
@export var alert_key := KEY_R


func _unhandled_input(event: InputEvent) -> void:
	var key := event as InputEventKey
	if key == null or not key.pressed or key.echo:
		return
	if key.keycode == cycle_key:
		for path in occluders:
			var o := get_node_or_null(path)
			if o != null and o.has_method("cycle_mode"):
				o.cycle_mode()
				print("%s -> mode %s, keep %.3f" % [o.name, o.mode, o.keep])
	elif key.keycode == alert_key:
		for path in occluders:
			var o := get_node_or_null(path)
			if o != null and "alert_ratio" in o:
				o.alert_ratio = 0.0 if o.alert_ratio >= o.alert_threshold else 1.0
