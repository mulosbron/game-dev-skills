using UnityEngine;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

[DefaultExecutionOrder(-100)]
public sealed class AimFocus : MonoBehaviour
{
    public Transform player;
    public Camera worldCamera;
    public bool useMouse = true;
    [Range(0f, 1f)] public float share = 0.45f;
    [Tooltip("Rate for smoothing the aim offset. Zero applies the offset immediately.")]
    [Min(0f)] public float rate = 8f;
    public Vector2 aimPoint;

    private Vector2 offset;

    private void OnEnable() => offset = Vector2.zero;

    private void LateUpdate()
    {
        if (!player)
            return;

        Vector3 origin = player.position;
        Vector2 aim = useMouse ? (Vector2)origin : aimPoint;
        Camera cameraToUse = worldCamera ? worldCamera : Camera.main;
        if (useMouse && cameraToUse && TryGetCursor(out Vector2 cursor))
        {
            Ray ray = cameraToUse.ScreenPointToRay(cursor);
            var plane = new Plane(Vector3.forward, origin);
            if (plane.Raycast(ray, out float distance))
                aim = ray.GetPoint(distance);
        }

        float factor = rate <= 0f ? 1f : 1f - Mathf.Exp(-rate * Time.deltaTime);
        offset = Vector2.Lerp(offset, (aim - (Vector2)origin) * share, factor);
        transform.position = origin + (Vector3)offset;
    }

    private static bool TryGetCursor(out Vector2 position)
    {
#if ENABLE_INPUT_SYSTEM
        if (Mouse.current != null)
        {
            position = Mouse.current.position.ReadValue();
            return true;
        }
#elif ENABLE_LEGACY_INPUT_MANAGER
        position = Input.mousePosition;
        return Input.mousePresent;
#endif
        position = default;
        return false;
    }
}
