using UnityEngine;

[DefaultExecutionOrder(-100)]
public sealed class LookAheadFocus : MonoBehaviour
{
    public Transform player;
    [Min(0f)] public float leadDistance = 32f / 16f;
    [Min(0f)] public float leadRate = 3.4f;

    private Transform lastTarget;
    private Vector2 previousPosition;
    private Vector2 lead;

    private void OnEnable()
    {
        lastTarget = null;
        lead = Vector2.zero;
    }

    private void LateUpdate()
    {
        if (!player)
            return;

        Vector3 position = player.position;
        if (player != lastTarget)
        {
            previousPosition = position;
            lastTarget = player;
            lead = Vector2.zero;
        }

        Vector2 movement = (Vector2)position - previousPosition;
        previousPosition = position;
        float factor = leadRate <= 0f ? 1f : 1f - Mathf.Exp(-leadRate * Time.deltaTime);
        lead = Vector2.Lerp(lead, movement.normalized * leadDistance, factor);
        transform.position = position + (Vector3)lead;
    }
}
