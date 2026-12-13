# Godot 4 invincibility frames

Copy the three Godot files into the same project folder. Add a Node with
`iframes.gd` beneath your character and assign its Sprite2D or AnimatedSprite2D
in **Sprite**. You can also add the Node directly beneath that sprite. Keep
the hurtbox active and apply damage when the component's `hit()` returns
`true`.

Set your physics tick rate to 60 Hz for the supplied timing and animation
speeds. Choose a **Look** in the inspector. **None** and a zero tick duration
allow every hit. Set **Hit Stop Ticks** to zero to disable scene pause.
Call `cancel()` if your game resets the character during an active window.

Use nearest filtering for pixel art. Ring effects support standalone
textures and regular atlas frames. Custom sprite shaders are restored after
the effect. The tint, fill and ring looks use the included effect shader
during their active ticks.
