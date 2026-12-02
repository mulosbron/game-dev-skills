# weapon_sprite.gd — Integer-scaled HUD weapon Sprite2D anchored at bottom-center
extends Sprite2D

@export var scale_factor: int = 4

func _ready() -> void:
    scale = Vector2(scale_factor, scale_factor)

func _process(_delta: float) -> void:
    if texture == null:
        return
    var vp := get_viewport_rect().size
    var tex_size := texture.get_size()
    var half := tex_size * scale_factor / 2.0
    position = Vector2(vp.x / 2.0 - half.x, vp.y - tex_size.y * scale_factor)
