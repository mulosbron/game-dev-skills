#if UNITY_EDITOR
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Tilemaps;

/// <summary>
/// Audits the active Unity scene for pixel-perfect rendering rule violations:
/// - Anti-aliasing enabled in QualitySettings
/// - SpriteRenderer or TilemapRenderer with total (lossy) scale != 1 (ignoring -1 flips)
/// - SpriteRenderer or TilemapRenderer rotated outside 90-degree increments
/// Place this file inside Assets/Editor/.
/// </summary>
public static class PixelPerfectSceneAudit
{
    [MenuItem("Tools/Pixel Perfect/Audit Active Scene")]
    public static void AuditScene()
    {
        var problems = new List<string>();

        if (QualitySettings.antiAliasing != 0)
        {
            problems.Add($"Project: QualitySettings.antiAliasing is {QualitySettings.antiAliasing} (expected 0 / Disabled)");
        }

        foreach (var sr in Object.FindObjectsOfType<SpriteRenderer>(true))
        {
            CheckTransform(sr.transform, problems);
        }

        foreach (var tm in Object.FindObjectsOfType<TilemapRenderer>(true))
        {
            CheckTransform(tm.transform, problems);
        }

        if (problems.Count == 0)
        {
            Debug.Log("[PixelPerfectSceneAudit] Active scene passes all checks.");
        }
        else
        {
            foreach (string issue in problems)
                Debug.LogWarning($"[PixelPerfectSceneAudit] {issue}");
            Debug.LogWarning($"[PixelPerfectSceneAudit] Total issues found: {problems.Count}");
        }
    }

    private static void CheckTransform(Transform t, List<string> problems)
    {
        Vector3 s = t.lossyScale;
        if (!Mathf.Approximately(Mathf.Abs(s.x), 1f) || !Mathf.Approximately(Mathf.Abs(s.y), 1f))
        {
            problems.Add($"{GetPath(t)}: total scale is ({s.x:0.###}, {s.y:0.###}), expected 1 (flips allowed)");
        }

        float z = Mathf.Abs(t.eulerAngles.z) % 90f;
        if (Mathf.Min(z, 90f - z) > 0.01f)
        {
            problems.Add($"{GetPath(t)}: rotated {t.eulerAngles.z:0.#} deg (pixel art only survives 90-degree steps)");
        }
    }

    private static string GetPath(Transform t)
    {
        return t.parent == null ? t.name : $"{GetPath(t.parent)}/{t.name}";
    }
}
#endif
