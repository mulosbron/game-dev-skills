extends SceneTree

## Headless Godot 4 benchmark verification script.
## Run with: godot --headless --script scripts/godot4/test_boids.gd

const DT := 1.0 / 60.0
const WARMUP_S := 18.0
const RUN_S := 12.0


func _init() -> void:
	var ok := true
	print("=== Boids Headless Verification (Godot 4) ===")

	# 1. Birds with rules ON
	var birds := BoidsFlock.new(LakePresets.swallows(), 1)
	var t := birds.warmup(WARMUP_S, DT)
	var facing := BoidsFacing.new(birds.n, birds.vx)

	var ticks := int(round(RUN_S / DT))
	var min_pair := 1e9
	var min_spd := 1e9
	var spd_sum := 0.0
	var peak_mean_spd := 0.0
	var turn_speeds: Array[float] = []
	var prev_mean_vx := 0.0
	var total_flips := 0
	var backward_fast := 0

	for k in ticks:
		birds.step(t, DT, false, Vector2.ZERO)
		total_flips += facing.update(birds.vx, birds.vy)
		t += DT

		var tick_spd_sum := 0.0
		var mean_vx := 0.0
		for i in birds.n:
			var s := sqrt(birds.vx[i] * birds.vx[i] + birds.vy[i] * birds.vy[i])
			tick_spd_sum += s
			mean_vx += birds.vx[i]
			if s < min_spd:
				min_spd = s
			if birds.vx[i] * float(facing.facing[i]) < -20.0:
				backward_fast += 1
			for j in range(i + 1, birds.n):
				var d := sqrt(pow(birds.px[i] - birds.px[j], 2) + pow(birds.py[i] - birds.py[j], 2))
				if d < min_pair:
					min_pair = d

		var mean_spd := tick_spd_sum / float(birds.n)
		mean_vx /= float(birds.n)
		spd_sum += mean_spd
		if mean_spd > peak_mean_spd:
			peak_mean_spd = mean_spd
		if k > 0 and ((prev_mean_vx <= 0.0 and mean_vx > 0.0) or (prev_mean_vx >= 0.0 and mean_vx < 0.0)):
			turn_speeds.append(mean_spd)
		prev_mean_vx = mean_vx

	var avg_spd := spd_sum / float(ticks)
	var avg_turn_spd := 0.0
	for ts in turn_speeds:
		avg_turn_spd += ts
	if turn_speeds.size() > 0:
		avg_turn_spd /= float(turn_speeds.size())

	print("Birds ON: min_pair=%.2f px | mean=%.1f px/s | turn=%.1f px/s | peak=%.1f px/s | min=%.1f px/s | turns=%d | flips/bird=%.2f | backward>20=%d" % [
		min_pair, avg_spd, avg_turn_spd, peak_mean_spd, min_spd, turn_speeds.size(), float(total_flips) / float(birds.n), backward_fast
	])

	# 2. Off-switch test (rules OFF)
	var off_cfg := LakePresets.swallows()
	off_cfg["w_sep"] = 0.0
	off_cfg["w_ali"] = 0.0
	off_cfg["w_coh"] = 0.0
	var birds_off := BoidsFlock.new(off_cfg, 1)
	var t_off := birds_off.warmup(WARMUP_S, DT)
	var min_pair_off := 1e9
	for _k in ticks:
		birds_off.step(t_off, DT, false, Vector2.ZERO)
		t_off += DT
		for i in birds_off.n:
			for j in range(i + 1, birds_off.n):
				var d := sqrt(pow(birds_off.px[i] - birds_off.px[j], 2) + pow(birds_off.py[i] - birds_off.py[j], 2))
				if d < min_pair_off:
					min_pair_off = d
	print("Birds OFF: min_pair=%.3f px" % min_pair_off)

	# 3. Fish threat skim vs baseline
	var fish_base := BoidsFlock.new(LakePresets.fish(), 1)
	var fish_threat := BoidsFlock.new(LakePresets.fish(), 1)
	var tf := fish_base.warmup(WARMUP_S, DT)
	fish_threat.warmup(WARMUP_S, DT)

	var max_scared := 0
	var depth_delta_14 := 0.0
	var recovery_50 := 0.0
	for k in ticks:
		var rel_t := float(k) * DT
		var active := rel_t >= 5.0 and rel_t <= 6.5
		var tx := lerpf(420.0, 200.0, clampf((rel_t - 5.0) / 1.5, 0.0, 1.0))
		fish_base.step(tf, DT, false, Vector2.ZERO)
		fish_threat.step(tf, DT, active, Vector2(tx, 176.0))
		tf += DT

		var sc := 0
		var by := 0.0
		var ty := 0.0
		var bx := 0.0
		var tx_c := 0.0
		for i in fish_threat.n:
			if fish_threat.scared[i]:
				sc += 1
			by += fish_base.py[i]
			ty += fish_threat.py[i]
			bx += fish_base.px[i]
			tx_c += fish_threat.px[i]
		if sc > max_scared:
			max_scared = sc
		if absf(rel_t - 6.4) < DT * 0.6:
			depth_delta_14 = (ty - by) / float(fish_threat.n)
		if absf(rel_t - 10.0) < DT * 0.6:
			recovery_50 = Vector2((tx_c - bx) / float(fish_threat.n), (ty - by) / float(fish_threat.n)).length()

	print("Fish Skim: max_scared=%d/%d | depth_delta@+1.4s=%.1f px | recovery@+5.0s=%.1f px" % [
		max_scared, fish_threat.n, depth_delta_14, recovery_50
	])

	if min_spd < 24.99 or backward_fast > 0 or min_pair_off > 0.5:
		ok = false
	print("RESULT: %s" % ("PASS" if ok else "CHECK_THRESHOLDS"))
	quit(0 if ok else 1)
