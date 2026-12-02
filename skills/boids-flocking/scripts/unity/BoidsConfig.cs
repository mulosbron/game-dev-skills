using System;
using UnityEngine;

namespace BoidsFlocking2D
{
    [Serializable]
    public struct BoidsConfig
    {
        public string presetName;
        public int count;
        public float radius;
        public float sepRadius;

        [Header("Rule Weights")]
        public float wSep;
        public float wAli;
        public float wCoh;
        public float wGoal;
        public float wWalls;
        public float wFlee;

        [Header("Kinematics")]
        public float vMin;
        public float vMax;
        public float acc;
        public float slack;
        public float fleeRadius;

        [Header("Pendulum Goal")]
        public float cx;
        public float cy;
        public float ampA;
        public float period;
        public float liftB;
        public float endLiftC;
        public float lagL;
        public float wander;

        [Header("Soft Walls (y-down pixel space)")]
        public float margin;
        public bool hasWallXMin;
        public float wallXMin;
        public bool hasWallXMax;
        public float wallXMax;
        public bool hasWallYMin;
        public float wallYMin;
        public bool hasWallYMax;
        public float wallYMax;

        [Header("Facing")]
        public float flipVxThreshold;
        public int minHoldTicks;

        public static BoidsConfig Swallows()
        {
            return new BoidsConfig
            {
                presetName = "Swallows",
                count = 24,
                radius = 30f,
                sepRadius = 12f,
                wSep = 1.5f,
                wAli = 0.9f,
                wCoh = 0.4f,
                wGoal = 2.4f,
                wWalls = 2.6f,
                wFlee = 0f,
                vMin = 25f,
                vMax = 200f,
                acc = 500f,
                slack = 22f,
                fleeRadius = 40f,
                cx = 255f,
                cy = 106f,
                ampA = 160f,
                period = 6f,
                liftB = 28f,
                endLiftC = 20f,
                lagL = 1.34f,
                wander = 4f,
                margin = 6f,
                hasWallXMin = false,
                hasWallXMax = false,
                hasWallYMin = false,
                hasWallYMax = true,
                wallYMax = 165f,
                flipVxThreshold = 6f,
                minHoldTicks = 12
            };
        }

        public static BoidsConfig Fish()
        {
            return new BoidsConfig
            {
                presetName = "Fish",
                count = 20,
                radius = 34f,
                sepRadius = 12f,
                wSep = 1.8f,
                wAli = 2.5f,
                wCoh = 0.7f,
                wGoal = 1.3f,
                wWalls = 3.0f,
                wFlee = 3.5f,
                vMin = 25f,
                vMax = 56f,
                acc = 200f,
                slack = 16f,
                fleeRadius = 40f,
                cx = 285f,
                cy = 206f,
                ampA = 95f,
                period = 12f,
                liftB = 9f,
                endLiftC = 0f,
                lagL = 1.5f,
                wander = 1.5f,
                margin = 9f,
                hasWallXMin = true,
                wallXMin = 172f,
                hasWallXMax = true,
                wallXMax = 398f,
                hasWallYMin = true,
                wallYMin = 184f,
                hasWallYMax = true,
                wallYMax = 230f,
                flipVxThreshold = 6f,
                minHoldTicks = 12
            };
        }

        public BoidsConfig Scaled(float scale)
        {
            BoidsConfig c = this;
            c.radius *= scale;
            c.sepRadius *= scale;
            c.vMin *= scale;
            c.vMax *= scale;
            c.acc *= scale;
            c.slack *= scale;
            c.fleeRadius *= scale;
            c.ampA *= scale;
            c.liftB *= scale;
            c.endLiftC *= scale;
            c.wander *= scale;
            c.margin *= scale;
            c.flipVxThreshold *= scale;
            return c;
        }
    }
}
