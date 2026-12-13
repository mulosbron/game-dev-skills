using UnityEngine;

namespace BoidsFlocking2D
{
    /// <summary>
    /// Hysteresis-stabilized facing (+1 right / -1 left) and 3-angle pitch (-15, 0, +15 deg).
    /// </summary>
    public class BoidFacing2D
    {
        public readonly int[] facing;
        public readonly int[] pitchDeg;
        private readonly int[] _holdTicks;
        private readonly float _flipThreshold;
        private readonly int _minHoldTicks;

        public BoidFacing2D(int count, Vector2[] initialVelocities, float flipVxThreshold = 6f, int minHoldTicks = 12)
        {
            _flipThreshold = flipVxThreshold;
            _minHoldTicks = minHoldTicks;
            facing = new int[count];
            pitchDeg = new int[count];
            _holdTicks = new int[count];

            for (int i = 0; i < count; i++)
            {
                facing[i] = initialVelocities[i].x >= 0f ? 1 : -1;
                pitchDeg[i] = 0;
                _holdTicks[i] = 0;
            }
        }

        public int Update(Vector2[] velocities)
        {
            int flips = 0;
            for (int i = 0; i < facing.Length; i++)
            {
                if (_holdTicks[i] > 0) _holdTicks[i]--;

                if (_holdTicks[i] == 0 && velocities[i].x * facing[i] < -_flipThreshold)
                {
                    facing[i] = -facing[i];
                    _holdTicks[i] = _minHoldTicks;
                    flips++;
                }

                float theta = Mathf.Atan2(velocities[i].y, Mathf.Max(Mathf.Abs(velocities[i].x), 1e-6f)) * Mathf.Rad2Deg;
                int cur = pitchDeg[i];
                if (cur == 0)
                {
                    if (theta > 11.5f) pitchDeg[i] = 15;
                    else if (theta < -11.5f) pitchDeg[i] = -15;
                }
                else if (cur == 15)
                {
                    if (theta < -11.5f) pitchDeg[i] = -15;
                    else if (theta < 3.5f) pitchDeg[i] = 0;
                }
                else // -15
                {
                    if (theta > 11.5f) pitchDeg[i] = 15;
                    else if (theta > -3.5f) pitchDeg[i] = 0;
                }
            }
            return flips;
        }
    }
}
