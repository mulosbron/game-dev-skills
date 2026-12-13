using UnityEngine;

[DefaultExecutionOrder(-100)]
public sealed class PoiFocus : MonoBehaviour
{
    public Transform player;
    [Tooltip("Rate for smoothing the POI offset. Zero applies the offset immediately.")]
    [Min(0f)] public float rate = 3.5f;

    private Vector2 offset;

    private void OnEnable() => offset = Vector2.zero;

    private void LateUpdate()
    {
        if (!player)
            return;

        Vector2 goalOffset = Vector2.zero;
        foreach (CameraPoi poi in CameraPoi.Active)
            goalOffset += poi.OffsetFrom(player.position);

        float factor = rate <= 0f ? 1f : 1f - Mathf.Exp(-rate * Time.deltaTime);
        offset = Vector2.Lerp(offset, goalOffset, factor);
        transform.position = player.position + (Vector3)offset;
    }
}
