extends SceneTree
## Runs directly against CharacterBody2D and a real floor collider.

const Controller = preload("platformer_jump_controller.gd")
const DT := 1.0 / 60.0

var _failures := 0


func _initialize() -> void:
	Engine.physics_ticks_per_second = 60
	_run.call_deferred()


func _run() -> void:
	var floor_body := StaticBody2D.new()
	floor_body.position.y = 6.0
	floor_body.add_child(_rectangle(Vector2(200.0, 1.0)))
	root.add_child(floor_body)

	var tap: float = await _measure_jump(false, 0.2)
	var plain: float = await _measure_jump(true, 0.0)
	var held: float = await _measure_jump(true, 0.2)
	_check(absf(tap - 7.0) < 0.2, "one-tick tap has a 7 px arc")
	_check(absf(plain - 7.0) < 0.2, "plain held jump stays 7 px")
	_check(absf(held - 26.25) < 0.6, "variable held jump rises about 26 px (got %s)" % held)
	if _failures == 0:
		print("Godot jump checks passed")
	quit(_failures)


func _measure_jump(hold: bool, var_time: float) -> float:
	var body := Controller.new()
	body.add_child(_rectangle(Vector2(8.0, 11.0)))
	body.var_jump_time = var_time
	body.apex_speed = 0.0
	root.add_child(body)
	body.set_physics_process(false)
	await physics_frame
	var uppermost := 0.0
	var signals := [0]
	body.jumped.connect(func(_wall: bool): signals[0] += 1)
	for tick in 60:
		body.step(DT, 0.0, tick in [0, 2], tick == 0 or hold)
		uppermost = minf(uppermost, body.position.y)
		await physics_frame
	_check(signals[0] == 1, "one takeoff despite another press midair")
	body.queue_free()
	await process_frame
	return -uppermost


static func _rectangle(size: Vector2) -> CollisionShape2D:
	var collision := CollisionShape2D.new()
	var rectangle := RectangleShape2D.new()
	rectangle.size = size
	collision.shape = rectangle
	return collision


func _check(ok: bool, label: String) -> void:
	if not ok:
		push_error(label)
		_failures += 1
