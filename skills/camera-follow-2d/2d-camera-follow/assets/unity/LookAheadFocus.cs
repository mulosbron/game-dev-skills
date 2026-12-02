using UnityEngine;

// Speed-independent look-ahead focus object: keeps the same lead distance whether walking or running.
// Point a CinemachineCamera at it (Position Composer, Damping 0).
[DefaultExecutionOrder(-100)] // move before CinemachineBrain places the camera
public class LookAheadFocus : MonoBehaviour
{
    public Transform player;
    public float leadDistance = 2.0f; // 32 px at 16 PPU; 0 locks camera on player
    public float leadRate = 3.4f;     // per second; 0 snaps

    Vector2 lead;
    Vector2 lastPos;

    void Start()
    {
        lastPos = player.position;
        transform.position = lastPos;
    }

    void LateUpdate()
    {
        Vector2 pos = player.position;
        Vector2 moved = pos - lastPos;
        lastPos = pos;
        Vector2 goal = moved.sqrMagnitude > 0f ? moved.normalized * leadDistance : Vector2.zero;
        float alpha = leadRate <= 0f ? 1f : (1f - Mathf.Exp(-leadRate * Time.deltaTime));
        lead += (goal - lead) * alpha;
        transform.position = pos + lead;
    }
}
