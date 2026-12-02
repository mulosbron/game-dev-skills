using System.Collections.Generic;
using UnityEngine;

// Marks a point of interest (a chest, door, NPC) that PoiFocus leans the camera toward.
public class CameraPoi : MonoBehaviour
{
    public static readonly List<CameraPoi> All = new();
    void OnEnable() => All.Add(this);
    void OnDisable() => All.Remove(this);
}
