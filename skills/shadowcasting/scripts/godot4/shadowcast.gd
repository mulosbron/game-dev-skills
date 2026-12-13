class_name Shadowcast
extends RefCounted
## Grid field of view (recursive shadowcasting, 8 octants, stack instead of recursion).
## `walls` holds one byte per cell, row by row; non-zero blocks light.
## Python reference: tools/shadowcasting.py.

## Each octant maps local (dx, dy) to grid offsets: (xx, xy, yx, yy).
const OCTANTS: Array[Vector4i] = [
	Vector4i(1, 0, 0, 1), Vector4i(0, 1, 1, 0), Vector4i(0, -1, 1, 0), Vector4i(-1, 0, 0, 1),
	Vector4i(-1, 0, 0, -1), Vector4i(0, -1, -1, 0), Vector4i(0, 1, -1, 0), Vector4i(1, 0, 0, -1),
]


## Opaque pixels of a wall-layer image become walls.
static func walls_from_image(image: Image) -> PackedByteArray:
	var out := PackedByteArray()
	out.resize(image.get_width() * image.get_height())
	for y in image.get_height():
		for x in image.get_width():
			out[y * image.get_width() + x] = 1 if image.get_pixel(x, y).a > 0.0 else 0
	return out


## 1 for every cell seen from `origin` within `radius` (cells).
## Named field_of_view because CanvasItem already uses `visible`.
static func field_of_view(walls: PackedByteArray, size: Vector2i, origin: Vector2i, radius: int) -> PackedByteArray:
	var seen := PackedByteArray()
	seen.resize(size.x * size.y)
	if radius <= 0 or not _inside(size, origin):
		return seen
	seen[origin.y * size.x + origin.x] = 1
	for octant in OCTANTS:
		_scan(walls, size, origin, radius, octant, seen)
	return seen


static func _scan(walls: PackedByteArray, size: Vector2i, origin: Vector2i, radius: int,
		octant: Vector4i, seen: PackedByteArray) -> void:
	# Work items: the first row still to scan and the slope wedge that is still lit.
	var rows: Array[int] = [1]
	var starts := PackedFloat64Array([1.0])
	var ends := PackedFloat64Array([0.0])
	while not rows.is_empty():
		var row: int = rows.pop_back()
		var start := starts[starts.size() - 1]
		var stop := ends[ends.size() - 1]
		starts.remove_at(starts.size() - 1)
		ends.remove_at(ends.size() - 1)
		if start < stop:
			continue
		var in_shadow := false
		var resume := start
		for depth in range(row, radius + 1):
			if in_shadow:
				break
			var dy := -depth
			for dx in range(-depth, 1):
				var left := (dx - 0.5) / (dy + 0.5)
				var right := (dx + 0.5) / (dy - 0.5)
				if start < right:
					continue
				if stop > left:
					break
				var cell := origin + Vector2i(dx * octant.x + dy * octant.y, dx * octant.z + dy * octant.w)
				var inside := _inside(size, cell)
				if inside and dx * dx + dy * dy < radius * radius:
					seen[cell.y * size.x + cell.x] = 1
				var blocks := not inside or walls[cell.y * size.x + cell.x] != 0
				if in_shadow:
					if blocks:
						resume = right
					else:
						in_shadow = false
						start = resume
				elif blocks and depth < radius:
					# The part of the wedge left of this wall continues on the next row.
					in_shadow = true
					rows.append(depth + 1)
					starts.append(start)
					ends.append(left)
					resume = right


## Move an origin that sits inside a wall to the nearest open cell within 2 cells.
static func resolve_origin(walls: PackedByteArray, size: Vector2i, origin: Vector2i) -> Vector2i:
	if _inside(size, origin) and walls[origin.y * size.x + origin.x] == 0:
		return origin
	for reach in range(1, 3):
		for dy in range(-reach, reach + 1):
			for dx in range(-reach, reach + 1):
				var cell := origin + Vector2i(dx, dy)
				if _inside(size, cell) and walls[cell.y * size.x + cell.x] == 0:
					return cell
	return origin


static func _inside(size: Vector2i, cell: Vector2i) -> bool:
	return cell.x >= 0 and cell.y >= 0 and cell.x < size.x and cell.y < size.y
