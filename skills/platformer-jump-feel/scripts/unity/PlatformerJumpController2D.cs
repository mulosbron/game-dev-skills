using UnityEngine;

/// <summary>
/// Nine Celeste-inspired jump feel tricks for Unity 2D (Y points UP).
/// Defaults assume 1 Unity unit = 1 tile (8 Celeste px = 1 unit, so scale = 1/8 = 0.125).
/// Multiply pixel constants by (unitsPerTile / 8f). Latch jump presses in Update(), consume in FixedUpdate().
/// </summary>
[RequireComponent(typeof(Rigidbody2D), typeof(BoxCollider2D))]
public class PlatformerJumpController2D : MonoBehaviour
{
    private const int BigTicks = 9999;

    [Header("Scale & Collision")]
    public float unitsPerTile = 1.0f;
    public LayerMask solidMask = ~0;
    public float groundProbeDist = 0.05f;

    [Header("Baseline Movement (1 unit = 1 tile default)")]
    public float runSpeed = 11.25f;          // 90 / 8
    public float jumpSpeed = 13.125f;        // 105 / 8
    public float gravity = 112.5f;           // 900 / 8
    public float maxFall = 20.0f;            // 160 / 8

    [Header("1-3. Jump Arc Tuning")]
    public float varJumpTime = 0.2f;         // 0 = off
    public float fallFactor = 2.0f;          // 1 = off
    public float apexSpeed = 5.0f;           // 40 / 8; 0 = off

    [Header("4-5. Timing Forgiveness")]
    public float coyoteTime = 0.1f;          // 0 = off
    public float jumpBuffer = 0.1f;          // 0 = off

    [Header("6-8. Geometry & Wall Jump")]
    public int cornerSteps = 4;              // steps of (unitsPerTile / 8f); 0 = off
    public int ledgeSteps = 4;               // steps of (unitsPerTile / 8f); 0 = off
    public float wallReach = 0.375f;         // 3 / 8; 0 = touching only
    public float wallKick = 16.25f;          // 130 / 8
    public float wallKickTime = 0.16f;       // 0 = off

    [Header("9. Squash, Stretch & Dust")]
    public bool squashEnabled = true;        // false = off
    public float landSquashRefSpeed = 30.0f; // 240 / 8
    public float squashEaseRate = 1.75f;
    public Transform visualPivot;            // Child anchored at feet (bottom center)
    public ParticleSystem dustParticles;

    private Rigidbody2D _rb;
    private BoxCollider2D _col;
    private readonly RaycastHit2D[] _hits = new RaycastHit2D[4];
    private ContactFilter2D _filter;

    private bool _jumpPressedLatch;
    private bool _jumpHeld;
    private float _inputX;

    private int _airTicks = BigTicks;
    private int _pressTicks = BigTicks;
    private int _holdTicks;
    private int _kickTicks;
    private float _kickDir;
    private bool _wasGrounded;

    private float PixelUnit => unitsPerTile / 8.0f;

    private void Awake()
    {
        _rb = GetComponent<Rigidbody2D>();
        _col = GetComponent<BoxCollider2D>();
        _rb.gravityScale = 0f;
        _rb.freezeRotation = true;

        _filter = new ContactFilter2D();
        _filter.SetLayerMask(solidMask);
        _filter.useTriggers = false;
    }

    public void ClearJumpBuffer()
    {
        // Call on death, respawn, and menu close.
        _pressTicks = BigTicks;
        _jumpPressedLatch = false;
    }

    private void Update()
    {
        // Latch single-frame button presses in Update so FixedUpdate never misses them.
        if (Input.GetButtonDown("Jump"))
            _jumpPressedLatch = true;
        _jumpHeld = Input.GetButton("Jump");
        _inputX = Input.GetAxisRaw("Horizontal");
    }

    private void FixedUpdate()
    {
        float dt = Time.fixedDeltaTime;
        int tps = Mathf.RoundToInt(1.0f / dt);

        EaseVisualBack(dt);

        bool grounded = IsOnGround();
        bool justPressed = _jumpPressedLatch;
        _jumpPressedLatch = false;

        _airTicks = grounded ? 0 : _airTicks + 1;
        _pressTicks = justPressed ? 0 : _pressTicks + 1;

        bool canJump = _airTicks <= Mathf.RoundToInt(coyoteTime * tps);
        bool wantsJump = _pressTicks <= Mathf.RoundToInt(jumpBuffer * tps);
        int wall = GetWallSide(grounded);

        Vector2 vel = _rb.linearVelocity;

        if (wantsJump && canJump)
        {
            vel = StartJump(vel, 0f, tps);
        }
        else if (wantsJump && wall != 0)
        {
            vel = StartJump(vel, -wall, tps);
        }
        else if (!grounded)
        {
            float g = gravity;
            float cap = maxFall;
            if (vel.y < 0f) // Falling (Unity Y-up)
            {
                g *= fallFactor;
                cap *= fallFactor;
            }
            if (apexSpeed > 0f && Mathf.Abs(vel.y) < apexSpeed && _jumpHeld)
            {
                g *= 0.5f;
            }
            vel.y = Mathf.Max(vel.y - g * dt, -cap);
        }

        if (_holdTicks > 0)
        {
            if (_jumpHeld)
            {
                _holdTicks--;
                vel.y = Mathf.Max(vel.y, jumpSpeed);
            }
            else
            {
                _holdTicks = 0;
            }
        }

        if (_kickTicks > 0)
        {
            _kickTicks--;
            vel.x = _kickDir * wallKick;
        }
        else
        {
            vel.x = _inputX * runSpeed;
        }

        CorrectCorners(vel, dt, grounded);

        if (IsHittingCeiling() && vel.y > 0f)
        {
            _holdTicks = 0;
        }

        if (grounded && !_wasGrounded && vel.y <= 0f)
        {
            float impact = Mathf.Abs(vel.y);
            if (impact > 0f)
                OnLanded(impact);
        }

        _rb.linearVelocity = vel;
        _wasGrounded = grounded;
    }

    private Vector2 StartJump(Vector2 vel, float dir, int tps)
    {
        vel.y = jumpSpeed;
        _airTicks = BigTicks;
        _pressTicks = BigTicks;
        _holdTicks = Mathf.RoundToInt(varJumpTime * tps);
        if (Mathf.Abs(dir) > 0.01f)
        {
            _kickDir = dir;
            _kickTicks = Mathf.RoundToInt(wallKickTime * tps);
        }
        if (squashEnabled && visualPivot != null)
            visualPivot.localScale = new Vector3(0.6f, 1.4f, 1f);
        EmitDust();
        return vel;
    }

    private void OnLanded(float fallSpeed)
    {
        if (squashEnabled && visualPivot != null)
        {
            float k = Mathf.Min(fallSpeed / landSquashRefSpeed, 1f);
            visualPivot.localScale = new Vector3(
                Mathf.Lerp(1f, 1.6f, k),
                Mathf.Lerp(1f, 0.4f, k),
                1f
            );
        }
        if (fallSpeed >= maxFall * 0.5f)
            EmitDust();
    }

    private void EaseVisualBack(float dt)
    {
        if (visualPivot == null) return;
        float step = squashEaseRate * dt;
        Vector3 s = visualPivot.localScale;
        s.x = Mathf.MoveTowards(s.x, 1f, step);
        s.y = Mathf.MoveTowards(s.y, 1f, step);
        visualPivot.localScale = s;
    }

    private void EmitDust()
    {
        if (dustParticles != null)
            dustParticles.Play();
    }

    private bool CastFromOffset(Vector2 originOffset, Vector2 dir, float dist)
    {
        Vector2 center = (Vector2)transform.position + _col.offset + originOffset;
        RaycastHit2D hit = Physics2D.BoxCast(center, _col.size * 0.98f, 0f, dir, dist, solidMask);
        return hit.collider != null && hit.collider != _col;
    }

    private bool IsOnGround() => CastFromOffset(Vector2.zero, Vector2.down, groundProbeDist);
    private bool IsHittingCeiling() => CastFromOffset(Vector2.zero, Vector2.up, groundProbeDist);

    private int GetWallSide(bool grounded)
    {
        if (grounded) return 0;
        float reach = Mathf.Max(wallReach, 0.5f * PixelUnit);
        if (CastFromOffset(Vector2.zero, Vector2.right, reach)) return 1;
        if (CastFromOffset(Vector2.zero, Vector2.left, reach)) return -1;
        return 0;
    }

    private void CorrectCorners(Vector2 vel, float dt, bool grounded)
    {
        if (grounded) return;
        float px = PixelUnit;

        // Ledge correction
        if (ledgeSteps > 0 && Mathf.Abs(vel.x) > 0.001f)
        {
            Vector2 hDir = vel.x > 0f ? Vector2.right : Vector2.left;
            float hDist = Mathf.Abs(vel.x * dt);
            if (CastFromOffset(Vector2.zero, hDir, hDist))
            {
                for (int i = 1; i <= ledgeSteps; i++)
                {
                    float lift = i * px;
                    if (!CastFromOffset(Vector2.zero, Vector2.up, lift) &&
                        !CastFromOffset(Vector2.up * lift, hDir, hDist))
                    {
                        _rb.position += Vector2.up * lift;
                        break;
                    }
                }
            }
        }

        // Ceiling corner correction
        if (cornerSteps > 0 && vel.y > 0.001f)
        {
            float vDist = vel.y * dt;
            if (CastFromOffset(Vector2.zero, Vector2.up, vDist))
            {
                int[] dirs = vel.x > 0f ? new[] { 1 } : (vel.x < 0f ? new[] { -1 } : new[] { 1, -1 });
                for (int i = 1; i <= cornerSteps; i++)
                {
                    float shift = i * px;
                    bool corrected = false;
                    foreach (int d in dirs)
                    {
                        Vector2 sDir = d > 0 ? Vector2.right : Vector2.left;
                        if (!CastFromOffset(Vector2.zero, sDir, shift) &&
                            !CastFromOffset(sDir * shift, Vector2.up, vDist))
                        {
                            _rb.position += sDir * shift;
                            corrected = true;
                            break;
                        }
                    }
                    if (corrected) break;
                }
            }
        }
    }
}
