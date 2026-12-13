using System.Collections.Generic;
using UnityEngine;

[RequireComponent(typeof(Rigidbody2D), typeof(BoxCollider2D))]
public class PlatformerJumpForgiveness2D : MonoBehaviour
{
    [SerializeField] private float runSpeed = 4.6875f;
    [SerializeField] private float gravity = 34.375f;
    [SerializeField] private float jumpSpeed = 15f;
    [SerializeField] private float maxFall = 17.5f;
    [SerializeField, Min(0f)] private float coyoteTime = 0.1f;
    [SerializeField, Min(0f)] private float jumpBuffer = 0.1f;
    [SerializeField, Min(0)] private int cornerPx = 4;
    [SerializeField, Min(1f)] private float pixelsPerUnit = 32f;
    [SerializeField] private LayerMask groundMask = ~0;
    [SerializeField, Min(0f)] private float groundCheckDistance = 0.04f;

    private const int Inactive = -1;
    private readonly List<RaycastHit2D> castHits = new List<RaycastHit2D>(8);
    private Rigidbody2D body;
    private BoxCollider2D box;
    private float steering;
    private bool jumpQueued;
    private int ticksSinceGround = Inactive;
    private int ticksSincePress = Inactive;

    private Vector2 Velocity
    {
#if UNITY_6000_0_OR_NEWER
        get => body.linearVelocity;
        set => body.linearVelocity = value;
#else
        get => body.velocity;
        set => body.velocity = value;
#endif
    }

    private void Awake()
    {
        body = GetComponent<Rigidbody2D>();
        box = GetComponent<BoxCollider2D>();
        body.gravityScale = 0f;
    }

    private void OnDisable() => ResetJumpForgiveness();

    private void Update()
    {
        steering = Input.GetAxisRaw("Horizontal");
        jumpQueued |= Input.GetButtonDown("Jump");
    }

    public void ClearJumpBuffer()
    {
        ticksSincePress = Inactive;
        jumpQueued = false;
    }

    public void ResetJumpForgiveness()
    {
        ticksSinceGround = Inactive;
        ClearJumpBuffer();
    }

    private void FixedUpdate()
    {
        float elapsed = Time.fixedDeltaTime;
        bool grounded = Velocity.y <= 0f && Blocked(Vector2.zero, Vector2.down * groundCheckDistance);
        ticksSinceGround = AgeWindow(ticksSinceGround, grounded, Mathf.RoundToInt(coyoteTime / elapsed));
        ticksSincePress = AgeWindow(ticksSincePress, jumpQueued, Mathf.RoundToInt(jumpBuffer / elapsed));
        jumpQueued = false;

        Vector2 motion = new Vector2(steering * runSpeed, Velocity.y);
        if (ticksSinceGround != Inactive && ticksSincePress != Inactive)
        {
            motion.y = jumpSpeed;
            ResetJumpForgiveness();
        }
        else if (!grounded)
        {
            motion.y = Mathf.Max(motion.y - gravity * elapsed, -maxFall);
        }

        CorrectCorners(grounded, motion * elapsed);
        Velocity = motion;
    }

    private static int AgeWindow(int age, bool refresh, int maxAge)
    {
        if (refresh)
            return 0;
        if (age == Inactive || age >= maxAge)
            return Inactive;
        return age + 1;
    }

    private void CorrectCorners(bool grounded, Vector2 travel)
    {
        if (grounded || cornerPx == 0)
            return;

        float pixel = 1f / Mathf.Max(1f, pixelsPerUnit);
        Vector2 sideways = new Vector2(travel.x, 0f);
        Vector2 shift = Vector2.zero;
        if (Blocked(shift, sideways))
        {
            for (int i = 1; i <= cornerPx; i++)
            {
                Vector2 lift = Vector2.up * (i * pixel);
                if (CanShift(shift, lift, sideways))
                {
                    shift = lift;
                    break;
                }
            }
        }

        Vector2 upwards = new Vector2(0f, travel.y);
        if (travel.y > 0f && Blocked(shift, upwards))
        {
            for (int i = 1; i <= cornerPx; i++)
            {
                Vector2 left = Vector2.left * (i * pixel);
                Vector2 right = -left;
                if (travel.x <= 0f && CanShift(shift, left, upwards))
                {
                    shift += left;
                    break;
                }
                if (travel.x >= 0f && CanShift(shift, right, upwards))
                {
                    shift += right;
                    break;
                }
            }
        }

        if (shift != Vector2.zero)
            body.position += shift;
    }

    private bool CanShift(Vector2 priorShift, Vector2 offset, Vector2 travel)
    {
        return !Blocked(priorShift, offset) && !Blocked(priorShift + offset, travel);
    }

    private bool Blocked(Vector2 shift, Vector2 travel)
    {
        float distance = travel.magnitude;
        if (distance <= 0f)
            return false;

        Vector3 scale = box.transform.lossyScale;
        Vector2 dimensions = Vector2.Scale(box.size, new Vector2(Mathf.Abs(scale.x), Mathf.Abs(scale.y)));
        Vector2 center = (Vector2)box.transform.TransformPoint(box.offset) + shift;
        var filter = new ContactFilter2D { useTriggers = false };
        filter.SetLayerMask(groundMask);
        int count = Physics2D.BoxCast(
            center, dimensions, box.transform.eulerAngles.z, travel / distance, filter, castHits, distance);
        for (int i = 0; i < count; i++)
        {
            Collider2D collider = castHits[i].collider;
            if (collider && collider.attachedRigidbody != body)
                return true;
        }
        return false;
    }
}
