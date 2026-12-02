using UnityEngine;

// Room by room: sits on the centre of the player's room and slides to the next room when crossed.
// Point a CinemachineCamera at it (Position Composer, Damping 0).
[DefaultExecutionOrder(-100)] // move before CinemachineBrain places the camera
public class RoomFocus : MonoBehaviour
{
    public Transform player;
    public Vector2 roomSize = new(8, 8);   // one screen per room: 128 px at 16 px per unit
    public float slideTime = 0.55f;        // seconds; 0 cuts straight to the new room

    Vector2 from, to;
    float time;

    void Start()
    {
        from = to = RoomCentre(player.position);
        transform.position = to;
    }

    void LateUpdate()
    {
        var centre = RoomCentre(player.position);
        if (centre != to)
        {
            from = transform.position;
            to = centre;
            time = 0;
        }
        time += Time.deltaTime;
        float t = slideTime > 0 ? Mathf.Clamp01(time / slideTime) : 1;
        transform.position = Vector2.Lerp(from, to, Mathf.SmoothStep(0, 1, t));
    }

    Vector2 RoomCentre(Vector2 point)
    {
        var room = new Vector2(Mathf.Floor(point.x / roomSize.x), Mathf.Floor(point.y / roomSize.y));
        return Vector2.Scale(room, roomSize) + roomSize / 2;
    }
}
