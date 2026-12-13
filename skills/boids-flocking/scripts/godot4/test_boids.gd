extends SceneTree
## Run in a Godot project with --headless --script test_boids.gd.

const Flock = preload("flock.gd")
const Presets = preload("lake_presets.gd")
const Facing = preload("facing.gd")
const DT := 1.0 / 60.0

var _failures := 0


func _initialize() -> void:
	var preset := Presets.swallows()
	var brute := Flock.new(preset, 7)
	var grid := Flock.new(preset, 7)
	grid.grid_threshold = 1
	for tick in 240:
		brute.step(tick * DT, DT)
		grid.step(tick * DT, DT)
	_check(brute.positions == grid.positions, "grid and brute-force integrate the same positions")
	_check(brute.velocities == grid.velocities, "grid and brute-force calculate the same velocity")
	for velocity in grid.velocities:
		_check(velocity.length() >= preset.vmin - 0.001, "minimum speed")
		_check(velocity.length() <= preset.vmax + 0.001, "maximum speed")

	var fish := Flock.new(Presets.fish(), 7)
	var threat := fish.positions[0]
	fish.step(0.0, DT, threat)
	_check(fish.scared[0] == 1, "fish detects close threat")
	fish.step(DT, DT)
	_check(fish.scared[0] == 0, "threat state clears")

	var facing := Facing.new(PackedVector2Array([Vector2.RIGHT]))
	facing.step(PackedVector2Array([Vector2(-5, 3)]))
	_check(facing.facing[0] == 1 and facing.pitch[0] == 15, "dead zone and pitch switch")
	facing.step(PackedVector2Array([Vector2(-7, 0)]))
	_check(facing.facing[0] == -1 and facing.pitch[0] == 0, "flip beyond dead zone")
	for tick in 11:
		facing.step(PackedVector2Array([Vector2(9, 0)]))
	_check(facing.facing[0] == -1, "hold prevents immediate flip back")
	facing.step(PackedVector2Array([Vector2(9, 0)]))
	_check(facing.facing[0] == 1, "hold expires after twelve ticks")
	_verify_reference_run()
	if _failures == 0:
		print("Godot boids checks passed")
	quit(_failures)


func _verify_reference_run() -> void:
	var settings := Presets.swallows()
	var birds := Flock.new(settings, 7)
	settings.w_sep = 0.0
	settings.w_ali = 0.0
	settings.w_coh = 0.0
	var control := Flock.new(settings, 7)
	for tick in 1080:
		birds.step(tick * DT, DT)
		control.step(tick * DT, DT)

	var nearest := INF
	var control_nearest := INF
	var backward := 0
	var total_speed := 0.0
	for tick in range(1080, 1800):
		birds.step(tick * DT, DT)
		control.step(tick * DT, DT)
		for i in birds.positions.size():
			total_speed += birds.velocities[i].length()
			if birds.velocities[i].x * birds.facing.facing[i] < -20.0:
				backward += 1
			for j in range(i + 1, birds.positions.size()):
				nearest = minf(nearest, birds.positions[i].distance_to(birds.positions[j]))
				control_nearest = minf(control_nearest, control.positions[i].distance_to(control.positions[j]))

	var mean := total_speed / (720 * birds.positions.size())
	print("Boids benchmark: closest %.3f px, rules off %.4f px, mean %.2f px/s, fast backward frames %d" %
		[nearest, control_nearest, mean, backward])
	_check(nearest > 1.0, "birds retain separation with flock rules enabled")
	_check(control_nearest < 0.1, "disabling flock rules lets birds overlap")
	_check(mean >= 95.0 and mean <= 125.0, "mean speed stays within the reference band")
	_check(backward == 0, "facing hold does not draw fast backward frames")


func _check(ok: bool, label: String) -> void:
	if not ok:
		_failures += 1
		push_error(label)
