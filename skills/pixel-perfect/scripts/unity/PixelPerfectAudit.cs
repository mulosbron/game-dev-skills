using System.Collections.Generic;
using UnityEngine;

public static class PixelPerfectAudit
{
    public static List<string> AuditScene()
    {
        var issues = new List<string>();
        if (QualitySettings.antiAliasing > 1)
            issues.Add("Disable multisample anti-aliasing in the active quality level.");

        foreach (var camera in FindActive<Camera>())
        {
            if (!camera.orthographic)
                continue;

            bool hasPixelPerfectCamera = false;
            foreach (var behaviour in camera.GetComponents<Behaviour>())
            {
                if (behaviour != null && behaviour.isActiveAndEnabled &&
                    behaviour.GetType().Name == "PixelPerfectCamera")
                    hasPixelPerfectCamera = true;
            }

            if (!hasPixelPerfectCamera)
                issues.Add(camera.name + ": enable a Pixel Perfect Camera component.");
            if (camera.allowMSAA && QualitySettings.antiAliasing > 1)
                issues.Add(camera.name + ": disable camera MSAA.");
        }

        foreach (var renderer in FindActive<SpriteRenderer>())
        {
            if (!renderer.enabled || renderer.sprite == null)
                continue;

            var texture = renderer.sprite.texture;
            if (texture.filterMode != FilterMode.Point)
                issues.Add(renderer.name + ": set the sprite texture filter to Point.");
            if (texture.mipmapCount > 1)
                issues.Add(renderer.name + ": disable sprite mipmaps.");

            var scale = renderer.transform.lossyScale;
            if (!Mathf.Approximately(Mathf.Abs(scale.x), 1f) ||
                !Mathf.Approximately(Mathf.Abs(scale.y), 1f))
                issues.Add(renderer.name + ": use unit world scale for consistent pixel size.");

            float angle = renderer.transform.eulerAngles.z;
            if (Mathf.Abs(Mathf.DeltaAngle(angle, Mathf.Round(angle / 90f) * 90f)) > 0.01f)
                issues.Add(renderer.name + ": rotation is outside the 90-degree grid.");
        }
        return issues;
    }

    private static T[] FindActive<T>() where T : Object
    {
#if UNITY_2022_2_OR_NEWER
        return Object.FindObjectsByType<T>(FindObjectsSortMode.None);
#else
        return Object.FindObjectsOfType<T>();
#endif
    }
}
