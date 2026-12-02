using UnityEngine;
using UnityEngine.InputSystem;

// Aim offset: sits part of the way from the player to the cursor.
// Point a CinemachineCamera at it (Position Composer, Damping 0.5756 = 8/s ease).
[DefaultExecutionOrder(-100)] // move before CinemachineBrain places the camera
public class AimFocus : MonoBehaviour
{
    public Transform player;
    [Range(0, 1)] public float aimShare = 0.45f; // share of the way to the cursor; 0 keeps camera on player
    public bool useMouse = true;                 // off: set aimPoint yourself (gamepad stick, locked-on enemy)
    public Vector2 aimPoint;

    void LateUpdate()
    {
        if (useMouse && Mouse.current != null && Camera.main != null)
            aimPoint = Camera.main.ScreenToWorldPoint(Mouse.current.position.ReadValue());
        Vector2 pos = player.position;
        transform.position = pos + (aimPoint - pos) * aimShare;
    }
}
