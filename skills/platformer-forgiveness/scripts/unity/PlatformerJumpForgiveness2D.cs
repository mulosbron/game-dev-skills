using UnityEngine;

/// <summary>
/// 2D platformer controller with tick-based coyote time, jump buffering, and corner correction.
/// Reads jump input in Update() (latched) and runs forgiveness counters + corner nudging in FixedUpdate().
/// Based on SpriteCook: https://www.spritecook.ai/blog/coyote-time-jump-buffering-corner-correction
/// </summary>
[RequireComponent(typeof(Rigidbody2D), typeof(BoxCollider2D))]
public class PlatformerJumpForgiveness2D : MonoBehaviour
{
    private const int BigTicks = 1000;

    [Header("Movement")]
    [SerializeField] private float runSpeed = 4.6875f;     // e.g. 150 px/s at 32 PPU
    [SerializeField] private float gravity = 34.375f;      // e.g. 1100 px/s^2 at 32 PPU
    [SerializeField] private float jumpSpeed = 15.0f;      // e.g. 480 px/s at 32 PPU
    [SerializeField] private float maxFall = 17.5f;        // e.g. 560 px/s at 32 PPU

    [Header("Jump Forgiveness")]
    [Tooltip("Seconds after leaving ground that a jump still works (0 = off).")]
    [SerializeField] private float coyoteTime = 0.1f;

    [Tooltip("Seconds a jump press is remembered before landing (0 = off).")]
    [SerializeField] private float jumpBuffer = 0.1f;

    [Tooltip("Whole pixels of corner overlap to nudge past in midair (0 = off).")]
    [SerializeField] private int cornerPx = 4;

    [Tooltip("Sprite Pixels Per Unit so cornerPx maps accurately to Unity world units.")]
    [SerializeField] private float pixelsPerUnit = 32f;

    [Header("Collision")]
    [SerializeField] private LayerMask groundMask = ~0;
    [SerializeField] private float groundCheckDistance = 0.04f;

    private Rigidbody2D _rb;
    private BoxCollider2D _box;

    // Latched in Update(), consumed in FixedUpdate() so GetButtonDown is never missed.
    private bool _jumpPressedLatched;
    private float _moveInput;

    // Initialized to BigTicks so a character spawned in midair cannot jump.
    private int _airTicks = BigTicks;
    private int _pressTicks = BigTicks;

    private void Awake()
    {
        _rb = GetComponent<Rigidbody2D>();
        _box = GetComponent<BoxCollider2D>();
        _rb.gravityScale = 0f; // Gravity handled explicitly in FixedUpdate
    }

    private void Update()
    {
        _moveInput = Input.GetAxisRaw("Horizontal");
        if (Input.GetButtonDown("Jump"))
        {
            _jumpPressedLatched = true;
        }
    }

    /// <summary>
    /// Call on death, respawn, scene load, or when closing a pause/menu screen.
    /// </summary>
    public void ResetJumpForgiveness()
    {
        _airTicks = BigTicks;
        _pressTicks = BigTicks;
        _jumpPressedLatched = false;
    }

    private void FixedUpdate()
    {
        float dt = Time.fixedDeltaTime;
        int tps = Mathf.Max(1, Mathf.RoundToInt(1f / dt));

        bool grounded = IsOnGround();
        bool jumpPressedThisTick = _jumpPressedLatched;
        _jumpPressedLatched = false;

        _airTicks = grounded ? 0 : _airTicks + 1;
        _pressTicks = jumpPressedThisTick ? 0 : _pressTicks + 1;

        bool canJump = _airTicks <= Mathf.RoundToInt(coyoteTime * tps);
        bool wantsJump = _pressTicks <= Mathf.RoundToInt(jumpBuffer * tps);

        Vector2 vel = _rb.linearVelocity;

        if (canJump && wantsJump)
        {
            vel.y = jumpSpeed;
            _airTicks = BigTicks;     // Prevent coyote double jump
            _pressTicks = BigTicks;   // Consume buffered jump press
        }
        else if (!grounded)
        {
            vel.y = Mathf.Max(vel.y - gravity * dt, -maxFall);
        }

        vel.x = _moveInput * runSpeed;
        CorrectCorners(grounded, vel, dt);
        _rb.linearVelocity = vel;
    }

    private bool IsOnGround()
    {
        return Blocked(_rb.position, Vector2.down * groundCheckDistance);
    }

    private bool Blocked(Vector2 fromPosition, Vector2 motion)
    {
        float dist = motion.magnitude;
        if (dist <= Mathf.Epsilon)
        {
            return false;
        }

        Vector2 boxCenter = fromPosition + _box.offset;
        Vector2 boxSize = Vector2.Scale(_box.size, transform.lossyScale) * 0.98f;
        RaycastHit2D hit = Physics2D.BoxCast(boxCenter, boxSize, 0f, motion / dist, dist, groundMask);
        return hit.collider != null && hit.collider != _box;
    }

    private void CorrectCorners(bool grounded, Vector2 velocity, float dt)
    {
        if (grounded || cornerPx <= 0 || pixelsPerUnit <= 0f)
        {
            return;
        }

        float pxUnit = 1f / pixelsPerUnit;
        Vector2 pos = _rb.position;

        // 1. Ledge corner (feet clip from the side while airborne): lift upward (+Y in Unity)
        Vector2 side = new Vector2(velocity.x * dt, 0f);
        if (Mathf.Abs(side.x) > Mathf.Epsilon && Blocked(pos, side))
        {
            for (int px = 1; px <= cornerPx; px++)
            {
                Vector2 lift = new Vector2(0f, px * pxUnit);
                if (!Blocked(pos, lift) && !Blocked(pos + lift, side))
                {
                    pos += lift;
                    _rb.position = pos;
                    break;
                }
            }
        }

        // 2. Ceiling corner (head clips while rising): slide sideways
        Vector2 rise = new Vector2(0f, velocity.y * dt);
        if (rise.y > 0f && Blocked(pos, rise))
        {
            float[] ways = Mathf.Abs(velocity.x) > Mathf.Epsilon
                ? new[] { Mathf.Sign(velocity.x) }
                : new[] { -1f, 1f };

            for (int px = 1; px <= cornerPx; px++)
            {
                foreach (float way in ways)
                {
                    Vector2 shift = new Vector2(way * px * pxUnit, 0f);
                    if (!Blocked(pos, shift) && !Blocked(pos + shift, rise))
                    {
                        pos += shift;
                        _rb.position = pos;
                        return;
                    }
                }
            }
        }
    }
}
