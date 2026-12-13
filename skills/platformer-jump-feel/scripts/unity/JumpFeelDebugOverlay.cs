using UnityEngine;

/// <summary>
/// Runtime debug overlay for Unity: press keys 1-9 to toggle each jump feel trick on/off, 0 for all.
/// </summary>
public class JumpFeelDebugOverlay : MonoBehaviour
{
    public PlatformerJumpController2D player;

    private readonly bool[] _on = { true, true, true, true, true, true, true, true, true };
    private float _dVar, _dFall, _dApex, _dCoyote, _dBuffer, _dWallReach, _dWallKickTime;
    private int _dCorner, _dLedge;
    private bool _dSquash;

    private void Start()
    {
        if (player == null) return;
        _dVar = player.varJumpTime;
        _dFall = player.fallFactor;
        _dApex = player.apexSpeed;
        _dCoyote = player.coyoteTime;
        _dBuffer = player.jumpBuffer;
        _dCorner = player.cornerSteps;
        _dLedge = player.ledgeSteps;
        _dWallReach = player.wallReach;
        _dWallKickTime = player.wallKickTime;
        _dSquash = player.squashEnabled;
    }

    private void Update()
    {
        if (player == null) return;
        for (int i = 0; i < 9; i++)
        {
            if (Input.GetKeyDown(KeyCode.Alpha1 + i))
            {
                _on[i] = !_on[i];
                Apply();
            }
        }
        if (Input.GetKeyDown(KeyCode.Alpha0))
        {
            bool any = false;
            foreach (bool b in _on) if (b) any = true;
            for (int i = 0; i < 9; i++) _on[i] = !any;
            Apply();
        }
    }

    private void Apply()
    {
        player.varJumpTime = _on[0] ? _dVar : 0f;
        player.fallFactor = _on[1] ? _dFall : 1f;
        player.apexSpeed = _on[2] ? _dApex : 0f;
        player.coyoteTime = _on[3] ? _dCoyote : 0f;
        player.jumpBuffer = _on[4] ? _dBuffer : 0f;
        player.cornerSteps = _on[5] ? _dCorner : 0;
        player.ledgeSteps = _on[6] ? _dLedge : 0;
        player.wallReach = _on[7] ? _dWallReach : 0f;
        player.wallKickTime = _on[7] ? _dWallKickTime : 0f;
        player.squashEnabled = _on[8] && _dSquash;
    }

    private void OnGUI()
    {
        string[] labels = {
            "1: Variable Jump", "2: Fast Fall", "3: Apex Hang",
            "4: Coyote Time", "5: Jump Buffer", "6: Corner Correction",
            "7: Ledge Correction", "8: Wall Jump Reach", "9: Squash & Dust"
        };
        GUILayout.BeginArea(new Rect(10, 10, 260, 260));
        GUILayout.Label("Jump Feel Debug (0 = All On/Off)");
        for (int i = 0; i < 9; i++)
            GUILayout.Label($"[{( _on[i] ? "ON " : "OFF" )}] {labels[i]}");
        GUILayout.EndArea();
    }
}
