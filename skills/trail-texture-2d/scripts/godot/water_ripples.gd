extends Node
class_name WaterRippleSim
## 2D anisotropic shallow water wave simulation driven by new_paint >= 64/255.

@export var width: int = 160
@export var height: int = 104
@export var new_paint_threshold: float = 64.0 / 255.0
@export var crest_threshold: float = 0.035

var h_field: PackedFloat32Array
var v_field: PackedFloat32Array
var soak_field: PackedFloat32Array

func _ready() -> void:
	var n := width * height
	h_field.resize(n)
	v_field.resize(n)
	soak_field.resize(n)
	soak_field.fill(1.0)

func inject_new_paint(new_paint: PackedFloat32Array) -> void:
	for i in h_field.size():
		if new_paint[i] >= new_paint_threshold:
			h_field[i] -= new_paint[i]

func step_frame() -> void:
	# 2 substeps per frame
	for _s in 2:
		var next_v := v_field.duplicate()
		var next_h := h_field.duplicate()
		for y in range(1, height - 1):
			var row := y * width
			for x in range(1, width - 1):
				var idx := row + x
				var lap_x := h_field[idx - 1] + h_field[idx + 1] - 2.0 * h_field[idx]
				var lap_y := h_field[idx - width] + h_field[idx + width] - 2.0 * h_field[idx]
				var soak := soak_field[idx]
				var v := (v_field[idx] + 0.30 * lap_x + 0.12 * lap_y) * 0.982 * soak
				next_v[idx] = v
				next_h[idx] = (h_field[idx] + 0.5 * v) * soak
		v_field = next_v
		h_field = next_h

	# Blend 5% of 3x3 box blur into h
	var blurred := h_field.duplicate()
	for y in range(1, height - 1):
		for x in range(1, width - 1):
			var s := 0.0
			for dy in range(-1, 2):
				for dx in range(-1, 2):
					s += h_field[(y + dy) * width + (x + dx)]
			var idx := y * width + x
			blurred[idx] = lerpf(h_field[idx], s / 9.0, 0.05)
	h_field = blurred
