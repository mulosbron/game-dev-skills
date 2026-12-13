using System.Collections.Generic;
using UnityEngine;

public class TrailCanvas : MonoBehaviour
{
    public Vector2Int canvasSize = new Vector2Int(160, 104);
    public int fadeLevels = 3;
    public Material trailPassMaterial;

    private RenderTexture _rtA;
    private RenderTexture _rtB;
    private bool _readA = true;
    private Vector2Int _origin;
    private bool _initialized;

    private readonly List<Vector4> _dots = new List<Vector4>(16);
    private readonly List<float> _peaks = new List<float>(16);

    public RenderTexture CurrentTexture => _readA ? _rtA : _rtB;
    public Vector2Int Origin => _origin;

    void Awake()
    {
        _rtA = CreateRT();
        _rtB = CreateRT();
    }

    RenderTexture CreateRT()
    {
        var rt = new RenderTexture(canvasSize.x, canvasSize.y, 0, RenderTextureFormat.R8);
        rt.filterMode = FilterMode.Point;
        rt.wrapMode = TextureWrapMode.Clamp;
        rt.Create();
        RenderTexture.active = rt;
        GL.Clear(false, true, Color.black);
        RenderTexture.active = null;
        return rt;
    }

    public void AddDot(Vector2 worldPos, Vector2 radius, float peak)
    {
        if (_dots.Count >= 16) return;
        _dots.Add(new Vector4(worldPos.x, worldPos.y, radius.x, radius.y));
        _peaks.Add(peak);
    }

    public void Step(Vector2Int newOrigin)
    {
        Vector2Int scroll = _initialized ? (newOrigin - _origin) : Vector2Int.zero;
        _origin = newOrigin;
        _initialized = true;

        var readRT = _readA ? _rtA : _rtB;
        var writeRT = _readA ? _rtB : _rtA;

        Vector4[] localDots = new Vector4[16];
        float[] peaksArr = new float[16];
        for (int i = 0; i < _dots.Count; i++)
        {
            var d = _dots[i];
            localDots[i] = new Vector4(d.x - _origin.x, d.y - _origin.y, d.z, d.w);
            peaksArr[i] = _peaks[i];
        }

        trailPassMaterial.SetVector("_Size", new Vector2(canvasSize.x, canvasSize.y));
        trailPassMaterial.SetVector("_Scroll", new Vector2(scroll.x, scroll.y));
        trailPassMaterial.SetFloat("_Fade", fadeLevels / 255f);
        trailPassMaterial.SetInt("_Count", _dots.Count);
        trailPassMaterial.SetVectorArray("_Dots", localDots);
        trailPassMaterial.SetFloatArray("_Peaks", peaksArr);

        Graphics.Blit(readRT, writeRT, trailPassMaterial);
        _readA = !_readA;

        _dots.Clear();
        _peaks.Clear();
    }

    void OnDestroy()
    {
        if (_rtA) _rtA.Release();
        if (_rtB) _rtB.Release();
    }
}
