using UnityEngine;

// Points of interest: near a CameraPoi this object leans from the player toward it.
// Point a CinemachineCamera at it (Position Composer, Damping 1.3158 = 3.5/s ease).
[DefaultExecutionOrder(-100)] // move before CinemachineBrain places the camera
public class PoiFocus : MonoBehaviour
{
    public Transform player;
    public float pull = 0.6f;    // how far toward a point the camera leans at full weight; 0 turns it off
    public float near = 1.5f;    // full weight at this distance and closer (24 px at 16 PPU)
    public float far = 3.75f;    // no weight from this distance out (60 px at 16 PPU)

    void LateUpdate()
    {
        Vector2 pos = player.position;
        Vector2 goal = pos;
        foreach (var poi in CameraPoi.All)
        {
            Vector2 toPoi = (Vector2)poi.transform.position - pos;
            float weight = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(far, near, toPoi.magnitude));
            goal += toPoi * weight * pull;
        }
        transform.position = goal;
    }
}
