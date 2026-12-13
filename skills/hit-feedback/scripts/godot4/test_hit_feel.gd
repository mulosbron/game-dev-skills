# test_hit_feel.gd: automated Godot 4 tick-counting verification script.
# Attach to a test SceneTree / Node2D or run via:
#   godot --headless --script res://test_hit_feel.gd
extends SceneTree

const HitFeelScript := preload("hit_feel.gd")

class DummyFighter extends CharacterBody2D:
	var ticks := 0
	func _physics_process(_delta: float) -> void:
		ticks += 1

func _init() -> void:
	call_deferred("_run_all")

func _run_all() -> void:
	var root_node := Node2D.new()
	root.add_child(root_node)

	var cam := Camera2D.new()
	root_node.add_child(cam)
	cam.make_current()

	var hf := HitFeelScript.new()
	root_node.add_child(hf)

	var attacker := DummyFighter.new()
	attacker.global_position = Vector2(100, 90)
	root_node.add_child(attacker)

	var target := DummyFighter.new()
	target.global_position = Vector2(140, 90)
	var sprite := Sprite2D.new()
	target.add_child(sprite)
	root_node.add_child(target)

	# Trigger normal hit
	var start_a := attacker.ticks
	var start_t := target.ticks
	var start_x := target.global_position.x
	hf.hit(attacker, target, sprite, Vector2(130, 90), Vector2.RIGHT, 14, false)

	var expected_shake_x := [3.0, -2.0, 2.0, -1.0, 1.0, -1.0, 0.0]
	assert(cam.offset.x == expected_shake_x[0], "Frame 0 shake x should be 3")
	assert(sprite.material.get_shader_parameter("flash") == 1.0, "Frame 0 flash should be 1.0")

	var first_knock_dx := 0.0
	for tick in range(1, 47):
		hf._physics_process(1.0 / 60.0)
		if attacker.process_mode != Node.PROCESS_MODE_DISABLED:
			attacker._physics_process(1.0 / 60.0)
		if target.process_mode != Node.PROCESS_MODE_DISABLED:
			target._physics_process(1.0 / 60.0)

		if tick == 1:
			assert(sprite.material.get_shader_parameter("flash") == 1.0, "Frame 1 flash should be 1.0")
		if tick == 2:
			assert(sprite.material.get_shader_parameter("flash") == 0.0, "Frame 2 flash should be 0.0")
		if tick <= 5:
			assert(is_equal_approx(target.global_position.x, start_x), "Target must not move during freeze")
		if tick == 6:
			first_knock_dx = target.global_position.x - start_x
			assert(absf(first_knock_dx - 3.9609375) < 0.02, "First knockback tick should be ~3.96 px")
		if tick == 13:
			assert(absf((target.global_position.x - start_x) - 12.0) < 0.01, "Total knockback should be 12.0 px")
		if tick < expected_shake_x.size():
			assert(cam.offset.x == expected_shake_x[tick], "Shake x mismatch at tick %d" % tick)
		if tick >= 10:
			assert(cam.offset == Vector2.ZERO, "Camera offset must be (0,0) from tick 10 on")

	var skipped_a := 46 - (attacker.ticks - start_a)
	var skipped_t := 46 - (target.ticks - start_t)
	assert(skipped_a == 5 and skipped_t == 5, "Both fighters must skip exactly 5 ticks")

	cam.offset = Vector2(12, 8)
	attacker.process_mode = Node.PROCESS_MODE_ALWAYS
	hf.hit(attacker, target, sprite, Vector2.ZERO, Vector2.RIGHT, 1)
	for tick in range(3):
		hf._physics_process(1.0 / 60.0)
	hf.hit(attacker, target, sprite, Vector2.ZERO, Vector2.RIGHT, 1)
	for tick in range(5):
		hf._physics_process(1.0 / 60.0)
		assert(attacker.process_mode == Node.PROCESS_MODE_DISABLED, "The later hit must extend the freeze")
	hf._physics_process(1.0 / 60.0)
	assert(attacker.process_mode == Node.PROCESS_MODE_ALWAYS, "Freeze must restore the pre-hit process mode")
	target.free()
	for tick in range(10):
		hf._physics_process(1.0 / 60.0)
	assert(cam.offset == Vector2(12, 8), "Shared camera shake must preserve its base offset")

	Engine.time_scale = 0.8
	hf.hit(attacker, null, null, Vector2.ZERO, Vector2.RIGHT, 1, true)
	for tick in range(9):
		hf._physics_process(1.0 / 60.0)
	assert(is_equal_approx(Engine.time_scale, 0.8), "Killing-blow slow motion waits until freeze ends")
	hf._physics_process(1.0 / 60.0)
	assert(is_equal_approx(Engine.time_scale, 0.3), "Killing-blow slow motion activates")
	for tick in range(12):
		hf._physics_process(1.0 / 60.0)
	assert(is_equal_approx(Engine.time_scale, 0.8), "Killing-blow slow motion restores the previous time scale")
	Engine.time_scale = 1.0

	print("ALL GODOT HIT FEEL CHECKS PASSED (first knockback dx = %.2f px)" % first_knock_dx)
	quit(0)
