extends RefCounted
## Cuts the player frame against grass in front of its Y-sort origin.

const NEIGHBORS := [
	Vector2i(-1, -1), Vector2i(0, -1), Vector2i(1, -1), Vector2i(-1, 0),
	Vector2i(1, 0), Vector2i(-1, 1), Vector2i(0, 1), Vector2i(1, 1),
]


static func wade(frame: Image, fx: int, fy: int, grass, time: float) -> Dictionary:
	var output := frame.duplicate() as Image
	var size := frame.get_size()
	var cut := PackedInt32Array()
	cut.resize(size.x)
	cut.fill(size.y)
	if not grass.enabled or frame.is_empty():
		return {"image": output, "cut": cut}

	var left := fx - floori(size.x / 2.0)
	var top := fy - size.y
	var view := Rect2i(0, 0, size.x, size.y)
	for tuft: Dictionary in grass.tufts:
		if tuft.y <= fy - grass.sort_offset:
			continue
		var picture: Dictionary = grass.tuft_image(tuft, time)
		var blade: Image = picture.image
		var origin := Vector2i(tuft.x - left, tuft.y - top) + Vector2i(picture.offset)
		var overlap := view.intersection(Rect2i(origin, blade.get_size()))
		for x in range(overlap.position.x, overlap.end.x):
			for y in range(overlap.position.y, overlap.end.y):
				if blade.get_pixel(x - origin.x, y - origin.y).a > 0.0:
					cut[x] = mini(cut[x], y + maxi(1, roundi(2.0 * grass.pixel_scale)))
					break

	var bottom := frame.get_used_rect().end.y
	var cap := maxi(0, bottom - roundi(13.0 * grass.pixel_scale))
	var smoothed := cut.duplicate()
	for x in size.x:
		for dx in range(-2, 3):
			var reflected := posmod(x + dx, 2 * size.x)
			var sample := mini(reflected, 2 * size.x - 1 - reflected)
			smoothed[x] = mini(smoothed[x], cut[sample])
		smoothed[x] = maxi(smoothed[x], cap)
		for y in range(smoothed[x], size.y):
			output.set_pixel(x, y, Color.TRANSPARENT)

	if smoothed != cut or smoothed.count(size.y) != size.x:
		_prune_crumbs(output, maxi(1, roundi(12.0 * grass.pixel_scale * grass.pixel_scale)))
	return {"image": output, "cut": smoothed}


static func _prune_crumbs(image: Image, min_area: int) -> void:
	var bounds := Rect2i(Vector2i.ZERO, image.get_size())
	var seen := {}
	for y in bounds.size.y:
		for x in bounds.size.x:
			var root := Vector2i(x, y)
			if seen.has(root) or image.get_pixelv(root).a <= 0.0:
				continue
			var region: Array[Vector2i] = [root]
			seen[root] = true
			var cursor := 0
			while cursor < region.size():
				var current := region[cursor]
				cursor += 1
				for direction: Vector2i in NEIGHBORS:
					var p := current + direction
					if bounds.has_point(p) and not seen.has(p) and image.get_pixelv(p).a > 0.0:
						seen[p] = true
						region.append(p)
			if region.size() < min_area:
				for p in region:
					image.set_pixelv(p, Color.TRANSPARENT)
