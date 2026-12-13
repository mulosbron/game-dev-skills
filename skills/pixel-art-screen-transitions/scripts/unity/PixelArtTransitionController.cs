using System;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

/// <summary>
/// Deterministic 84-tick (60 Hz) pixel-art screen transition controller for Unity.
/// Attach to a DontDestroyOnLoad GameObject with a full-screen UI RawImage/Image on a
/// top Screen Space - Overlay Canvas (sortingOrder = 1000).
/// </summary>
public class PixelArtTransitionController : MonoBehaviour
{
    public enum TransitionStyle
    {
        Fade,
        SteppedFade,
        BayerDither,
        Pixelate,
        Iris,
        DiagonalWipe,
        Diamonds,
        Shutters
    }

    public static PixelArtTransitionController Instance { get; private set; }

    [Header("Settings")]
    public bool transitionsEnabled = true;
    public TransitionStyle style = TransitionStyle.BayerDither;
    public float pixelSize = 1f;
    public string playerTag = "Player";

    [Header("Timing (60 Hz Ticks)")]
    public int outTicks = 33;
    public int holdTicks = 9;
    public int inTicks = 33;
    public int waitTicks = 9;

    [Header("References")]
    public Graphic coverGraphic;
    public Material[] styleMaterials; // Order must match TransitionStyle enum

    private static readonly int ProgressId = Shader.PropertyToID("_Progress");
    private static readonly int PixelSizeId = Shader.PropertyToID("_PixelSize");
    private static readonly int ReverseId = Shader.PropertyToID("_Reverse");
    private static readonly int CenterId = Shader.PropertyToID("_Center");

    private int _t = -1;
    private int _startFrame = -1;
    private float _accumulator = 0f;
    private const float TickDuration = 1f / 60f;
    private string _targetScene = "";
    private Material _activeMaterial;

    private void Awake()
    {
        if (Instance != null && Instance != this)
        {
            Destroy(gameObject);
            return;
        }
        Instance = this;
        DontDestroyOnLoad(gameObject);
        ApplyStyle(style);
        Show(0f, false);
    }

    public void ApplyStyle(TransitionStyle newStyle)
    {
        style = newStyle;
        int idx = (int)newStyle;
        if (styleMaterials != null && idx >= 0 && idx < styleMaterials.Length && styleMaterials[idx] != null)
        {
            _activeMaterial = new Material(styleMaterials[idx]);
            if (coverGraphic != null) coverGraphic.material = _activeMaterial;
            _activeMaterial.SetFloat(PixelSizeId, Mathf.Max(1f, pixelSize));
        }
    }

    public bool ChangeScene(string sceneName)
    {
        if (!transitionsEnabled)
        {
            SceneManager.LoadScene(sceneName);
            return true;
        }
        if (_t >= 0) return false; // already running

        _targetScene = sceneName;
        _t = 0;
        _startFrame = Time.frameCount;
        _accumulator = 0f;
        AimIris();
        Time.timeScale = 0f;
        return true;
    }

    private void Update()
    {
        if (_t < 0 || Time.frameCount == _startFrame) return;

        _accumulator += Time.unscaledDeltaTime;
        while (_accumulator >= TickDuration && _t >= 0)
        {
            _accumulator -= TickDuration;
            StepTick();
        }
    }

    private void StepTick()
    {
        _t += 1;
        int tIn = _t - outTicks - holdTicks;

        if (_t <= outTicks)
        {
            Show((float)_t / outTicks, false);
        }
        else if (tIn <= 0)
        {
            Show(1f, false);
            if (_t == outTicks + 1)
            {
                SceneManager.LoadScene(_targetScene);
            }
        }
        else if (tIn <= inTicks)
        {
            if (tIn == 1) AimIris();
            Show(1f - (float)tIn / inTicks, true);
        }
        else if (tIn == inTicks + waitTicks)
        {
            _t = -1;
            Show(0f, false);
            Time.timeScale = 1f;
        }
    }

    private void Show(float progress, bool reverse)
    {
        if (_activeMaterial != null)
        {
            _activeMaterial.SetFloat(ProgressId, progress);
            _activeMaterial.SetFloat(ReverseId, reverse ? 1f : 0f);
            _activeMaterial.SetFloat(PixelSizeId, Mathf.Max(1f, pixelSize));
        }
        if (coverGraphic != null)
        {
            coverGraphic.enabled = progress > 0f;
        }
    }

    private void AimIris()
    {
        if (_activeMaterial == null || Camera.main == null) return;
        GameObject player = GameObject.FindGameObjectWithTag(playerTag);
        if (player == null) return;
        Vector3 vp = Camera.main.WorldToViewportPoint(player.transform.position);
        // Convert to top-left origin normalized coordinates
        _activeMaterial.SetVector(CenterId, new Vector4(vp.x, 1f - vp.y, 0f, 0f));
    }
}
