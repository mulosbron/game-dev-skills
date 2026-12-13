extends RefCounted
## Stabilizes pixel-art flip and pitch under small steering changes.

var facing := PackedInt32Array()
var pitch := PackedInt32Array()
var hold := PackedInt32Array()
var flip_speed := 6.0
var flip_hold_ticks := 12


func _init(velocities: PackedVector2Array = PackedVector2Array()) -> void:
	for velocity in velocities:
		facing.append(1 if velocity.x >= 0.0 else -1)
		pitch.append(0)
		hold.append(0)


func step(velocities: PackedVector2Array) -> void:
	assert(velocities.size() == facing.size())
	for i in velocities.size():
		hold[i] = maxi(0, hold[i] - 1)
		if hold[i] == 0 and velocities[i].x * facing[i] < -flip_speed:
			facing[i] = -facing[i]
			hold[i] = flip_hold_ticks
		var angle := rad_to_deg(atan2(velocities[i].y, absf(velocities[i].x)))
		if angle > 11.5:
			pitch[i] = 15
		elif angle < -11.5:
			pitch[i] = -15
		elif (pitch[i] > 0 and angle < 3.5) or (pitch[i] < 0 and angle > -3.5):
			pitch[i] = 0


func limit_reversal(i: int, velocity: Vector2) -> Vector2:
	var max_reverse := flip_speed * (20.0 / 6.0)
	if hold[i] <= 1 or velocity.x * facing[i] >= -max_reverse:
		return velocity
	# Keep the hold and total speed by redirecting excess horizontal speed.
	var vertical := sqrt(maxf(0.0, velocity.length_squared() - max_reverse * max_reverse))
	return Vector2(-facing[i] * max_reverse, -vertical if velocity.y < 0.0 else vertical)
