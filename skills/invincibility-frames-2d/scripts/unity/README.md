# Unity 2D invincibility frames

Add the two C# files and the shader to your project. Put the **IFrames**
component on the child carrying your SpriteRenderer so jitter and squash
leave the physics body untouched. Assign the included shader to
**Effects Shader** to retain it in builds.

Keep the hurtbox enabled. Call `Hit()` before subtracting health and skip
damage when it returns false. Set Fixed Timestep to 0.0166667 for 60 Hz
defaults. Call `Cancel()` when reusing an active character from a pool.

Use Point filtering and Full Rect meshes for outline and echo. Disable tight
packing and rotation for any Sprite Atlas supplying ring sprites. The
included shader targets the built-in render pipeline.
