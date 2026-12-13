#if UNITY_EDITOR
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

/// <summary>
/// Audits all Sprite textures in Assets/ against pixel-perfect rules:
/// FilterMode.Point, TextureImporterCompression.Uncompressed, mipmapEnabled = false,
/// and consistent Pixels Per Unit across the project.
/// Place this file inside Assets/Editor/.
/// </summary>
public static class PixelPerfectAssetAudit
{
    [MenuItem("Tools/Pixel Perfect/Audit Project Sprites")]
    public static void AuditSprites()
    {
        string[] guids = AssetDatabase.FindAssets("t:Texture2D", new[] { "Assets" });
        var problems = new List<string>();
        float? referencePpu = null;
        string referenceAsset = null;

        foreach (string guid in guids)
        {
            string path = AssetDatabase.GUIDToAssetPath(guid);
            var importer = AssetImporter.GetAtPath(path) as TextureImporter;
            if (importer == null || importer.textureType != TextureImporterType.Sprite)
                continue;

            if (importer.filterMode != FilterMode.Point)
                problems.Add($"{path}: Filter Mode is {importer.filterMode} (expected Point)");

            if (importer.textureCompression != TextureImporterCompression.Uncompressed)
                problems.Add($"{path}: Compression is {importer.textureCompression} (expected None/Uncompressed)");

            if (importer.mipmapEnabled)
                problems.Add($"{path}: Generate Mip Maps is enabled (must be off)");

            if (!referencePpu.HasValue)
            {
                referencePpu = importer.spritePixelsPerUnit;
                referenceAsset = path;
            }
            else if (!Mathf.Approximately(importer.spritePixelsPerUnit, referencePpu.Value))
            {
                problems.Add($"{path}: Pixels Per Unit is {importer.spritePixelsPerUnit}, differs from {referencePpu.Value} ({referenceAsset})");
            }
        }

        if (problems.Count == 0)
        {
            Debug.Log("[PixelPerfectAssetAudit] All Sprite textures pass.");
        }
        else
        {
            foreach (string issue in problems)
                Debug.LogWarning($"[PixelPerfectAssetAudit] {issue}");
            Debug.LogWarning($"[PixelPerfectAssetAudit] Total issues found: {problems.Count}");
        }
    }
}
#endif
