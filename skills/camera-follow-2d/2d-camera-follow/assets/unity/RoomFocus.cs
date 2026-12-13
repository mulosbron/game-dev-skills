using UnityEngine;

[DefaultExecutionOrder(-100)]
public sealed class RoomFocus : MonoBehaviour
{
    public Transform player;
    public Vector2 gridOrigin;
    public Vector2 roomSize = new Vector2(8f, 8f);
    [Min(0f)] public float transitionDuration = 0.55f;

    private Vector3 start;
    private Vector3 destination;
    private float age;
    private bool initialized;

    private void OnEnable() => initialized = false;

    private void LateUpdate()
    {
        if (!player)
            return;

        Vector3 goal = RoomCenter(player.position);
        if (!initialized)
        {
            start = destination = goal;
            age = transitionDuration;
            initialized = true;
        }
        else if (goal != destination)
        {
            start = transform.position;
            destination = goal;
            age = 0f;
        }

        age += Time.deltaTime;
        float progress = transitionDuration <= 0f ? 1f : Mathf.Clamp01(age / transitionDuration);
        transform.position = Vector3.Lerp(start, destination, Mathf.SmoothStep(0f, 1f, progress));
    }

    private Vector3 RoomCenter(Vector3 position)
    {
        float width = Mathf.Max(roomSize.x, 0.0001f);
        float height = Mathf.Max(roomSize.y, 0.0001f);
        return new Vector3(
            gridOrigin.x + width * (Mathf.Floor((position.x - gridOrigin.x) / width) + 0.5f),
            gridOrigin.y + height * (Mathf.Floor((position.y - gridOrigin.y) / height) + 0.5f),
            position.z);
    }
}
