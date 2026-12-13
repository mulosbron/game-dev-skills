using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// HitFeelManager: Unity 2D fixed-tick hit feedback manager behind one call.
/// Configure Script Execution Order to -100 so FixedUpdate runs before fighters.
/// Set any value to 0 to disable that effect.
/// </summary>
[DefaultExecutionOrder(-100)]
public class HitFeelManager : MonoBehaviour
{
    [Header("Reference Scale")]
    [SerializeField] private float pixelsPerUnit = 16f;

    [Header("1. Hit Stop (ticks at 60 Hz)")]
    [SerializeField] private int stopTicks = 5;
    [SerializeField] private int stopTicksKill = 9;

    [Header("2. Hit Flash")]
    [SerializeField] private int flashTicks = 2;
    [SerializeField] private Material hitFlashMaterial;

    [Header("3. Knockback")]
    [SerializeField] private float knockPx = 12f;
    [SerializeField] private int knockTicks = 8;
    [SerializeField] private LayerMask wallMask = ~0;

    [Header("4. Screen Shake")]
    [SerializeField] private float shakePx = 3f;
    [SerializeField] private int shakeTicks = 10;
    [SerializeField] private Transform cameraShakePivot;

    [Header("5. Particles")]
    [SerializeField] private int drops = 10;
    [SerializeField] private int dropsKill = 28;
    [SerializeField] private ParticleSystem dropParticlePrefab;

    [Header("6-8. Spark, Trail, Damage Number")]
    [SerializeField] private int sparkTicks = 4;
    [SerializeField] private int trailTicks = 6;
    [SerializeField] private int numberTicks = 46;

    [Header("9. Killing Blow Slow-Mo")]
    [SerializeField] private float killSlow = 0.3f;
    [SerializeField] private int killSlowTicks = 12;

    private static readonly int FlashProp = Shader.PropertyToID("_Flash");

    private class FreezeState
    {
        public int Count;
        public List<MonoBehaviour> DisabledScripts = new List<MonoBehaviour>();
        public Animator Animator;
        public float OriginalAnimatorSpeed = 1f;
        public Rigidbody2D Body;
        public Vector2 CachedVelocity;
    }

    private class ActiveHit
    {
        public int Age;
        public int Stop;
        public GameObject Attacker;
        public GameObject Target;
        public SpriteRenderer Sprite;
        public Vector2 ContactPoint;
        public Vector2 Dir;
        public int Damage;
        public bool Kill;
    }

    private readonly List<ActiveHit> _hits = new List<ActiveHit>();
    private readonly Dictionary<GameObject, FreezeState> _frozen = new Dictionary<GameObject, FreezeState>();
    private readonly MaterialPropertyBlock _mpb = new MaterialPropertyBlock();

    private int _shakeAge = -1;
    private Vector3 _lastShakeDelta = Vector3.zero;
    private float _baseFixedDeltaTime;

    private void Awake()
    {
        _baseFixedDeltaTime = Time.fixedDeltaTime;
    }

    public void Hit(GameObject attacker, GameObject target, SpriteRenderer sprite, Vector2 dir, bool kill = false)
    {
        Vector2 contact = target ? (Vector2)target.transform.position : (Vector2)transform.position;
        Hit(attacker, target, sprite, contact, dir, 0, kill);
    }

    public void Hit(GameObject attacker, GameObject target, SpriteRenderer sprite,
        Vector2 contactPoint, Vector2 direction, int damage, bool kill = false, int stopOverride = -1)
    {
        int stopLen = stopOverride >= 0 ? stopOverride : (kill ? stopTicksKill : stopTicks);
        var h = new ActiveHit
        {
            Age = 0,
            Stop = stopLen,
            Attacker = attacker,
            Target = target,
            Sprite = sprite,
            ContactPoint = contactPoint,
            Dir = direction.normalized,
            Damage = damage,
            Kill = kill
        };
        _hits.Add(h);

        if (h.Stop > 0)
        {
            FreezeFighter(attacker);
            FreezeFighter(target);
        }

        if (flashTicks > 0 && sprite != null)
        {
            if (hitFlashMaterial != null && sprite.sharedMaterial != hitFlashMaterial)
                sprite.sharedMaterial = hitFlashMaterial;
            SetFlash(sprite, 1f);
        }

        if (shakePx > 0f && shakeTicks > 0)
        {
            _shakeAge = 0;
            ApplyShake();
        }
    }

    private void FixedUpdate()
    {
        int tail = Mathf.Max(Mathf.Max(knockTicks, trailTicks), Mathf.Max(numberTicks, killSlowTicks));

        for (int i = _hits.Count - 1; i >= 0; i--)
        {
            var h = _hits[i];
            h.Age += 1;

            if (h.Age == flashTicks && h.Sprite != null)
                SetFlash(h.Sprite, 0f);

            if (h.Age == h.Stop + 1)
            {
                if (h.Stop > 0)
                {
                    UnfreezeFighter(h.Attacker);
                    UnfreezeFighter(h.Target);
                }
                SpawnParticles(h);
                if (h.Kill && killSlow < 1f && killSlowTicks > 0)
                {
                    Time.timeScale = killSlow;
                    Time.fixedDeltaTime = _baseFixedDeltaTime * killSlow;
                }
            }

            int k = h.Age - h.Stop;
            if (k >= 1 && k <= knockTicks && knockPx > 0f && h.Target != null)
            {
                float stepPx = knockPx * (EaseOut((float)k / knockTicks) - EaseOut((float)(k - 1) / knockTicks));
                MoveWithWallStop(h.Target, h.Dir * (stepPx / pixelsPerUnit));
            }

            if (h.Kill && killSlowTicks > 0 && h.Age == h.Stop + 1 + killSlowTicks)
            {
                Time.timeScale = 1f;
                Time.fixedDeltaTime = _baseFixedDeltaTime;
            }

            if (h.Age >= h.Stop + 1 + tail)
                _hits.RemoveAt(i);
        }

        if (_shakeAge >= 0)
        {
            _shakeAge += 1;
            ApplyShake();
        }
    }

    private static float EaseOut(float t) => 1f - Mathf.Pow(1f - t, 3f);

    private void FreezeFighter(GameObject fighter)
    {
        if (fighter == null) return;
        if (_frozen.TryGetValue(fighter, out var state))
        {
            state.Count += 1;
            return;
        }

        state = new FreezeState { Count = 1 };
        foreach (var mb in fighter.GetComponents<MonoBehaviour>())
        {
            if (mb != null && mb.enabled && mb != this)
            {
                mb.enabled = false;
                state.DisabledScripts.Add(mb);
            }
        }
        state.Animator = fighter.GetComponentInChildren<Animator>();
        if (state.Animator != null)
        {
            state.OriginalAnimatorSpeed = state.Animator.speed;
            state.Animator.speed = 0f;
        }
        state.Body = fighter.GetComponent<Rigidbody2D>();
        if (state.Body != null)
        {
            state.CachedVelocity = state.Body.velocity;
            state.Body.velocity = Vector2.zero;
        }
        _frozen[fighter] = state;
    }

    private void UnfreezeFighter(GameObject fighter)
    {
        if (fighter == null || !_frozen.TryGetValue(fighter, out var state)) return;
        state.Count -= 1;
        if (state.Count > 0) return;

        foreach (var mb in state.DisabledScripts)
        {
            if (mb != null) mb.enabled = true;
        }
        if (state.Animator != null)
            state.Animator.speed = state.OriginalAnimatorSpeed;
        if (state.Body != null)
            state.Body.velocity = state.CachedVelocity;

        _frozen.Remove(fighter);
    }

    private void SetFlash(SpriteRenderer sprite, float value)
    {
        sprite.GetPropertyBlock(_mpb);
        _mpb.SetFloat(FlashProp, value);
        sprite.SetPropertyBlock(_mpb);
    }

    private void MoveWithWallStop(GameObject target, Vector2 delta)
    {
        var rb = target.GetComponent<Rigidbody2D>();
        if (rb != null)
        {
            var hits = new RaycastHit2D[1];
            float dist = delta.magnitude;
            int count = rb.Cast(delta.normalized, hits, dist);
            if (count > 0 && ((1 << hits[0].collider.gameObject.layer) & wallMask) != 0)
                dist = Mathf.Max(0f, hits[0].distance - 0.001f);
            rb.MovePosition(rb.position + delta.normalized * dist);
        }
        else
        {
            target.transform.position += (Vector3)delta;
        }
    }

    private void ApplyShake()
    {
        if (cameraShakePivot == null) return;
        cameraShakePivot.localPosition -= _lastShakeDelta;
        if (_shakeAge >= shakeTicks)
        {
            _lastShakeDelta = Vector3.zero;
            _shakeAge = -1;
            return;
        }
        float amp = shakePx * Mathf.Pow(1f - (float)_shakeAge / shakeTicks, 2f);
        float xPx = Mathf.Round(amp) * (_shakeAge % 2 == 0 ? 1f : -1f);
        float yPx = Mathf.Round(amp * Random.Range(-0.6f, 0.6f));
        _lastShakeDelta = new Vector3(xPx / pixelsPerUnit, yPx / pixelsPerUnit, 0f);
        cameraShakePivot.localPosition += _lastShakeDelta;
    }

    private void SpawnParticles(ActiveHit h)
    {
        int count = h.Kill ? dropsKill : drops;
        if (count <= 0 || dropParticlePrefab == null) return;
        var ps = Instantiate(dropParticlePrefab, h.ContactPoint, Quaternion.identity);
        ps.Emit(count);
        Destroy(ps.gameObject, 0.5f);
    }
}
