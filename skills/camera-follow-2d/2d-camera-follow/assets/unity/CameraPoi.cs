using System.Collections.Generic;
using UnityEngine;

public sealed class CameraPoi : MonoBehaviour
{
    internal static readonly HashSet<CameraPoi> Active = new HashSet<CameraPoi>();

    [Min(0f)] public float innerRadius = 24f / 16f;
    [Min(0f)] public float outerRadius = 60f / 16f;
    [Range(0f, 1f)] public float pullStrength = 0.6f;

    private void OnEnable() => Active.Add(this);
    private void OnDisable() => Active.Remove(this);

    public Vector2 OffsetFrom(Vector2 position)
    {
        Vector2 offset = (Vector2)transform.position - position;
        float distance = offset.magnitude;
        if (distance >= outerRadius)
            return Vector2.zero;

        float ramp = Mathf.InverseLerp(Mathf.Min(innerRadius, outerRadius), outerRadius, distance);
        return offset * ((1f - Mathf.SmoothStep(0f, 1f, ramp)) * pullStrength);
    }
}
