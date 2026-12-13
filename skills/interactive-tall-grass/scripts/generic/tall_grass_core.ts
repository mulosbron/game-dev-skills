/**
 * tall_grass_core.ts — Engine-agnostic TypeScript implementation of the
 * interactive tall grass spring/trample/cover simulation & wading cut.
 * Works with HTML5 Canvas, Phaser, PixiJS, or any custom 2D loop.
 */

export interface GrassConfig {
  feelX: number;
  feelBack: number;
  feelFront: number;
  leanPx: number;
  frontX: number;
  frontLeanPx: number;
  maxLeanPx: number;
  springHz: number;
  damping: number;
  pressX: number;
  pressBack: number;
  pressTime: number;
  recoverTime: number;
  pressSquash: number;
  coverTime: number;
  coverSquash: number;
  shakePx: number;
  shakeSpeed: number;
  shakeTime: number;
  touchLean: number;
  touchCooldown: number;
  sortOffset: number;
  tickRate: number;
}

export const DEFAULT_GRASS_CONFIG: GrassConfig = {
  feelX: 12,
  feelBack: 4,
  feelFront: 10,
  leanPx: 7,
  frontX: 9,
  frontLeanPx: 2,
  maxLeanPx: 8,
  springHz: 2.6,
  damping: 0.22,
  pressX: 7,
  pressBack: 10,
  pressTime: 0.12,
  recoverTime: 0.7,
  pressSquash: 0.67,
  coverTime: 0.35,
  coverSquash: 0.1,
  shakePx: 1.3,
  shakeSpeed: 55,
  shakeTime: 0.35,
  touchLean: 1.5,
  touchCooldown: 0.7,
  sortOffset: 1,
  tickRate: 60,
};

export interface TuftState {
  x: number;
  y: number;
  edge: boolean;
  phase: number;
  flip: boolean;
  variant: number;
  lean: number;
  vel: number;
  press: number;
  cover: number;
  touch: number;
  side: -1 | 0 | 1;
}

const clamp = (v: number, lo: number, hi: number): number =>
  v < lo ? lo : v > hi ? hi : v;

export const roundHalfUp = (x: number): number => Math.floor(x + 0.5);

export class TallGrassEngine {
  public enabled = true;
  public tufts: TuftState[] = [];
  public onTouched?: (tuft: TuftState) => void;

  constructor(public cfg: GrassConfig = { ...DEFAULT_GRASS_CONFIG }) {}

  addTuft(x: number, y: number, variant: number, edge: boolean, phase: number, flip = false): TuftState {
    const t: TuftState = {
      x, y, variant, edge, phase, flip,
      lean: 0, vel: 0, press: 0, cover: 0, touch: -9, side: 0,
    };
    this.tufts.push(t);
    return t;
  }

  step(t: number, feetX: number, feetY: number): void {
    if (!this.enabled) return;
    const c = this.cfg;
    const dt = 1 / c.tickRate;
    const w = 2 * Math.PI * c.springHz;

    for (const f of this.tufts) {
      const dx = f.x - feetX;
      const dy = f.y - feetY;
      let target = 0;

      if (Math.abs(dx) < c.feelX && dy > -c.feelBack && dy < c.feelFront) {
        if (f.side === 0) {
          f.side = dx > 0 || (dx === 0 && f.phase > 0.5) ? 1 : -1;
        }
        target =
          f.side *
          c.leanPx *
          Math.min(1, (c.feelX - Math.abs(dx)) / 6) *
          Math.min(1, (c.feelFront - Math.abs(dy - 3)) / 5);

        if (dy > -c.sortOffset && Math.abs(dx) < c.frontX) {
          target = clamp(target, -c.frontLeanPx, c.frontLeanPx);
        }

        if (Math.abs(target) > c.touchLean && t - f.touch > c.touchCooldown) {
          f.touch = t;
          this.onTouched?.(f);
        } else if (Math.abs(target) > c.touchLean) {
          f.touch = Math.max(f.touch, t - 0.5);
        }
      } else {
        f.side = 0;
      }

      if (Math.abs(dx) < c.pressX && dy > -c.pressBack && dy <= -c.sortOffset && !f.edge) {
        f.press = Math.min(1, f.press + dt / c.pressTime);
      } else {
        f.press = Math.max(0, f.press - dt / c.recoverTime);
      }

      const ddy = dy + c.sortOffset;
      const near =
        ddy > 0
          ? clamp((11 - Math.abs(dx)) / 3, 0, 1) *
            clamp((10 - ddy) / 3, 0, 1) *
            Math.min(1, ddy / 3)
          : 0;
      f.cover += clamp(near - f.cover, -dt / c.coverTime, dt / c.coverTime);

      const acc = w * w * (target - f.lean) - 2 * c.damping * w * f.vel;
      f.vel += acc * dt;
      f.lean = clamp(f.lean + f.vel * dt, -c.maxLeanPx, c.maxLeanPx);
    }
  }

  /** Compute drawn height, shade tier (0,1,2), and per-row integer pixel shifts for a tuft at time t. */
  getTuftRenderParams(f: TuftState, t: number, baseHeight: number): {
    shadeIndex: 0 | 1 | 2;
    drawnHeight: number;
    rowShifts: number[];
  } {
    if (!this.enabled) {
      return { shadeIndex: 0, drawnHeight: baseHeight, rowShifts: new Array(baseHeight).fill(0) };
    }
    const c = this.cfg;
    const age = t - f.touch;
    const shake =
      age >= 0
        ? c.shakePx * Math.sin(age * c.shakeSpeed + f.phase * 6) * Math.max(0, 1 - age / c.shakeTime)
        : 0;

    const shadeIndex: 0 | 1 | 2 = f.press > 0.6 ? 2 : f.press > 0.3 ? 1 : 0;
    const easeP = f.press * f.press * (3 - 2 * f.press);
    const drawnHeight = Math.max(
      1,
      roundHalfUp(baseHeight * (1 - c.pressSquash * easeP) * (1 - c.coverSquash * f.cover))
    );

    const totalLean = f.lean + shake;
    const rowShifts = new Array<number>(drawnHeight).fill(0);
    if (Math.abs(totalLean) >= 0.5 && drawnHeight > 1) {
      for (let r = 0; r < drawnHeight; r++) {
        const k = Math.pow((drawnHeight - 1 - r) / (drawnHeight - 1), 1.6);
        rowShifts[r] = roundHalfUp(totalLean * k);
      }
    }
    return { shadeIndex, drawnHeight, rowShifts };
  }
}
