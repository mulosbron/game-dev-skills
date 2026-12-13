using System;
using UnityEngine;

namespace BoidsFlocking2D
{
    /// <summary>
    /// Fixed-timestep (60 Hz) 2D Boids flock/school solver using flat arrays (zero per-tick GC).
    /// Set Time.fixedDeltaTime = 1f / 60f in Project Settings > Time.
    /// Coordinates are in y-down art pixels; flip Y when mapping to Unity world space if needed.
    /// </summary>
    public class BoidsFlock2D : MonoBehaviour
    {
        public BoidsConfig config = BoidsConfig.Swallows();
        public int randomSeed = 42;
        public float warmupSeconds = 18f;
        public bool threatActive = false;
        public Vector2 threatPosition;

        public Vector2[] positions;
        public Vector2[] velocities;
        public bool[] scared;
        public BoidFacing2D facingSolver;

        private Vector2[] _forces;
        private float[] _topSpeed;
        private float[] _space;
        private float[] _lag;
        private int[] _wobK;
        private float[] _wobPx;
        private float[] _wobPy;
        private float _simTime;

        private const float TAU = Mathf.PI * 2f;

        private void Awake()
        {
            Initialize(config, randomSeed);
            Warmup(warmupSeconds, 1f / 60f);
        }

        public void Initialize(BoidsConfig cfg, int seed)
        {
            config = cfg;
            int n = cfg.count;
            positions = new Vector2[n];
            velocities = new Vector2[n];
            _forces = new Vector2[n];
            scared = new bool[n];
            _topSpeed = new float[n];
            _space = new float[n];
            _lag = new float[n];
            _wobK = new int[n];
            _wobPx = new float[n];
            _wobPy = new float[n];

            var rng = new System.Random(seed);
            for (int i = 0; i < n; i++)
            {
                _topSpeed[i] = cfg.vMax * (0.8f + 0.4f * (float)rng.NextDouble());
                _space[i] = 0.7f + 0.6f * (float)rng.NextDouble();
                _lag[i] = Mathf.Min(Mathf.Pow((float)rng.NextDouble(), 1.6f), 0.8f) * cfg.lagL;
                _wobK[i] = rng.Next(2, 5); // 2, 3, or 4
                _wobPx[i] = (float)rng.NextDouble() * TAU;
                _wobPy[i] = (float)rng.NextDouble() * TAU;

                Goal(i, 0f, out Vector2 gPos, out _);
                positions[i] = gPos + new Vector2(((float)rng.NextDouble() - 0.5f) * 16f, ((float)rng.NextDouble() - 0.5f) * 16f);
                float ang = (float)rng.NextDouble() * TAU;
                float spd = Mathf.Max(cfg.vMin, cfg.vMax * 0.5f);
                velocities[i] = new Vector2(Mathf.Cos(ang) * spd, Mathf.Sin(ang) * spd);
            }

            facingSolver = new BoidFacing2D(n, velocities, cfg.flipVxThreshold, cfg.minHoldTicks);
            _simTime = 0f;
        }

        public void Warmup(float seconds, float dt)
        {
            int ticks = Mathf.RoundToInt(seconds / dt);
            for (int k = 0; k < ticks; k++)
            {
                Step(_simTime, dt, false, Vector2.zero);
                _simTime += dt;
            }
        }

        private void FixedUpdate()
        {
            float dt = Time.fixedDeltaTime;
            Step(_simTime, dt, threatActive, threatPosition);
            facingSolver.Update(velocities);
            _simTime += dt;
        }

        private static float PosMod(float a, float b)
        {
            float m = a % b;
            return m < 0f ? m + b : m;
        }

        private static Vector2 Cap(Vector2 v, float maxLen)
        {
            float len = v.magnitude;
            return len > maxLen ? v * (maxLen / len) : v;
        }

        private Vector2 Steer(int i, Vector2 dir, float speed)
        {
            float len = dir.magnitude;
            Vector2 desired = (dir / Mathf.Max(len, 1e-9f)) * speed;
            return Cap(desired - velocities[i], config.acc);
        }

        private void Goal(int i, float t, out Vector2 gPos, out Vector2 gVel)
        {
            float w = TAU / config.period;
            float u = w * PosMod(t - _lag[i], config.period);
            float c = Mathf.Cos(u);
            float s = Mathf.Sin(u);
            float wob = TAU * _wobK[i] * PosMod(t, 12f) / 12f;

            gPos = new Vector2(
                config.cx + config.ampA * c + config.wander * Mathf.Sin(wob + _wobPx[i]),
                config.cy + config.liftB * s - config.endLiftC * c * c + config.wander * Mathf.Sin(wob + _wobPy[i])
            );
            gVel = new Vector2(
                -config.ampA * s * w,
                (config.liftB * c + 2f * config.endLiftC * c * s) * w
            );
        }

        public void Step(float t, float dt, bool hasThreat, Vector2 threat)
        {
            int n = config.count;
            float r2 = config.radius * config.radius;

            // Pass 1: compute all forces
            for (int i = 0; i < n; i++)
            {
                int cnt = 0;
                Vector2 heading = Vector2.zero;
                Vector2 middle = Vector2.zero;
                Vector2 away = Vector2.zero;
                bool close = false;
                scared[i] = false;

                float rs = config.sepRadius * _space[i];
                float rs2 = rs * rs;

                for (int j = 0; j < n; j++)
                {
                    if (j == i) continue;
                    Vector2 d = positions[i] - positions[j];
                    float d2 = d.sqrMagnitude;
                    if (d2 < r2)
                    {
                        cnt++;
                        heading += velocities[j];
                        middle += positions[j];
                    }
                    if (d2 < rs2 && d2 > 1e-12f)
                    {
                        close = true;
                        away += d / d2;
                    }
                }

                Vector2 f = Vector2.zero;
                if (close && config.wSep > 0f)
                    f += config.wSep * Steer(i, away, config.vMax);
                if (cnt > 0)
                {
                    if (config.wAli > 0f)
                        f += config.wAli * Steer(i, heading, config.vMax);
                    if (config.wCoh > 0f)
                        f += config.wCoh * Steer(i, middle / cnt - positions[i], config.vMax);
                }

                // Pendulum goal + slack pull
                Goal(i, t, out Vector2 gPos, out Vector2 gVel);
                Vector2 to = gPos - positions[i];
                float dist = to.magnitude;
                float pull = Mathf.Max(dist - config.slack, 0f) * 1.5f / Mathf.Max(dist, 1e-9f);
                Vector2 want = Cap(gVel + to * pull, config.vMax);
                f += config.wGoal * Cap(want - velocities[i], config.acc);

                // Soft walls
                float m = config.margin;
                if (config.hasWallXMin)
                    f.x += config.wWalls * config.acc * Mathf.Clamp(((config.wallXMin + m) - positions[i].x) / m, 0f, 3f);
                if (config.hasWallXMax)
                    f.x -= config.wWalls * config.acc * Mathf.Clamp((positions[i].x - (config.wallXMax - m)) / m, 0f, 3f);
                if (config.hasWallYMin)
                    f.y += config.wWalls * config.acc * Mathf.Clamp(((config.wallYMin + m) - positions[i].y) / m, 0f, 3f);
                if (config.hasWallYMax)
                    f.y -= config.wWalls * config.acc * Mathf.Clamp((positions[i].y - (config.wallYMax - m)) / m, 0f, 3f);

                // Oval threat flee
                if (hasThreat && config.wFlee > 0f)
                {
                    Vector2 td = positions[i] - threat;
                    float ovalD = Mathf.Sqrt(td.x * td.x + (0.75f * td.y) * (0.75f * td.y));
                    if (ovalD < config.fleeRadius)
                    {
                        scared[i] = true;
                        Vector2 unitAway = td / Mathf.Max(td.magnitude, 1e-9f);
                        f += config.wFlee * Steer(i, unitAway + new Vector2(0f, 0.6f), config.vMax * 1.5f);
                    }
                }

                _forces[i] = Cap(f, 2f * config.acc);
            }

            // Pass 2: integrate all agents
            for (int i = 0; i < n; i++)
            {
                velocities[i] += _forces[i] * dt;
                float spd = velocities[i].magnitude;
                float maxSpd = _topSpeed[i] * (scared[i] ? 1.4f : 1f);
                float clamped = Mathf.Clamp(spd, config.vMin, maxSpd);
                if (spd > 1e-9f)
                    velocities[i] = velocities[i] * (clamped / spd);
                positions[i] += velocities[i] * dt;
            }
        }
    }
}
