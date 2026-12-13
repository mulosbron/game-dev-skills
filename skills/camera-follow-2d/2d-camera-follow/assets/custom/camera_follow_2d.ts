/**
 * Engine-agnostic 2D follow camera implementing all 8 SpriteCook modes.
 * Suitable for Phaser, PixiJS, Canvas 2D, and custom TypeScript/JS engines.
 */

export interface Vec2 {
  x: number;
  y: number;
}

export type CameraMode =
  | "locked"
  | "smooth"
  | "dead_zone"
  | "room_by_room"
  | "look_ahead"
  | "points_of_interest"
  | "aim_offset"
  | "two_targets";

export interface CameraConfig {
  mode?: CameraMode;
  viewWidth?: number;
  viewHeight?: number;
  smoothRate?: number;
  deadZoneX?: number;
  deadZoneY?: number;
  roomWidth?: number;
  roomHeight?: number;
  slideTime?: number;
  leadDistance?: number;
  leadRate?: number;
  poiPull?: number;
  poiNear?: number;
  poiFar?: number;
  poiRate?: number;
  aimShare?: number;
  aimRate?: number;
  twoTargetPadding?: number;
  minView?: number;
  maxView?: number;
  twoTargetMoveRate?: number;
  twoTargetZoomRate?: number;
  twoTargetMaxDistance?: number | null;
}

const clamp = (v: number, lo: number, hi: number): number => Math.max(lo, Math.min(hi, v));
const easeAlpha = (rate: number, dt: number): number => (rate <= 0 ? 1 : 1 - Math.exp(-rate * dt));
const smoothstep = (t: number): number => {
  const u = clamp(t, 0, 1);
  return u * u * (3 - 2 * u);
};
const smoothstepBetween = (edge0: number, edge1: number, x: number): number => {
  if (edge0 === edge1) return x <= edge1 ? 1 : 0;
  return smoothstep((x - edge0) / (edge1 - edge0));
};

export class FollowCamera2D {
  mode: CameraMode;
  viewWidth: number;
  viewHeight: number;
  smoothRate: number;
  deadZoneX: number;
  deadZoneY: number;
  roomWidth: number;
  roomHeight: number;
  slideTime: number;
  leadDistance: number;
  leadRate: number;
  poiPull: number;
  poiNear: number;
  poiFar: number;
  poiRate: number;
  aimShare: number;
  aimRate: number;
  twoTargetPadding: number;
  minView: number;
  maxView: number;
  twoTargetMoveRate: number;
  twoTargetZoomRate: number;
  twoTargetMaxDistance: number | null;

  position: Vec2 = { x: 0, y: 0 };
  shakeOffset: Vec2 = { x: 0, y: 0 };
  viewSize: number;
  zoom = 1;

  private initialized = false;
  private lastPlayer: Vec2 = { x: 0, y: 0 };
  private lead: Vec2 = { x: 0, y: 0 };
  private roomFrom: Vec2 = { x: 0, y: 0 };
  private roomTo: Vec2 = { x: 0, y: 0 };
  private roomT = 0;

  constructor(cfg: CameraConfig = {}) {
    this.mode = cfg.mode ?? "locked";
    this.viewWidth = cfg.viewWidth ?? 128;
    this.viewHeight = cfg.viewHeight ?? 128;
    this.smoothRate = cfg.smoothRate ?? 2.6;
    this.deadZoneX = cfg.deadZoneX ?? 22;
    this.deadZoneY = cfg.deadZoneY ?? 18;
    this.roomWidth = cfg.roomWidth ?? this.viewWidth;
    this.roomHeight = cfg.roomHeight ?? this.viewHeight;
    this.slideTime = cfg.slideTime ?? 0.55;
    this.leadDistance = cfg.leadDistance ?? 32;
    this.leadRate = cfg.leadRate ?? 3.4;
    this.poiPull = cfg.poiPull ?? 0.6;
    this.poiNear = cfg.poiNear ?? 24;
    this.poiFar = cfg.poiFar ?? 60;
    this.poiRate = cfg.poiRate ?? 3.5;
    this.aimShare = cfg.aimShare ?? 0.45;
    this.aimRate = cfg.aimRate ?? 8.0;
    this.twoTargetPadding = cfg.twoTargetPadding ?? 104;
    this.minView = cfg.minView ?? this.viewWidth;
    this.maxView = cfg.maxView ?? 240;
    this.twoTargetMoveRate = cfg.twoTargetMoveRate ?? 4.5;
    this.twoTargetZoomRate = cfg.twoTargetZoomRate ?? 3.5;
    this.twoTargetMaxDistance = cfg.twoTargetMaxDistance ?? null;
    this.viewSize = this.minView;
  }

  roomCentre(p: Vec2): Vec2 {
    return {
      x: Math.floor(p.x / this.roomWidth) * this.roomWidth + this.roomWidth / 2,
      y: Math.floor(p.y / this.roomHeight) * this.roomHeight + this.roomHeight / 2,
    };
  }

  reset(playerPos: Vec2): void {
    this.initialized = true;
    this.lastPlayer = { ...playerPos };
    this.lead = { x: 0, y: 0 };
    this.viewSize = this.minView;
    this.zoom = this.viewWidth / this.viewSize;
    if (this.mode === "room_by_room") {
      const c = this.roomCentre(playerPos);
      this.roomFrom = { ...c };
      this.roomTo = { ...c };
      this.roomT = this.slideTime;
      this.position = { ...c };
    } else {
      this.position = { ...playerPos };
    }
  }

  renderPosition(): Vec2 {
    return {
      x: this.position.x + this.shakeOffset.x,
      y: this.position.y + this.shakeOffset.y,
    };
  }

  tick(
    dt: number,
    playerPos: Vec2,
    opts: { pois?: Vec2[]; aimPoint?: Vec2; secondTarget?: Vec2 } = {},
  ): Vec2 {
    if (!this.initialized) this.reset(playerPos);

    let { x: cx, y: cy } = this.position;
    const { x: px, y: py } = playerPos;

    switch (this.mode) {
      case "locked":
        cx = px;
        cy = py;
        break;

      case "smooth": {
        const a = easeAlpha(this.smoothRate, dt);
        cx += (px - cx) * a;
        cy += (py - cy) * a;
        break;
      }

      case "dead_zone":
        cx = clamp(cx, px - this.deadZoneX, px + this.deadZoneX);
        cy = clamp(cy, py - this.deadZoneY, py + this.deadZoneY);
        break;

      case "room_by_room": {
        const c = this.roomCentre(playerPos);
        if (c.x !== this.roomTo.x || c.y !== this.roomTo.y) {
          this.roomFrom = { x: cx, y: cy };
          this.roomTo = c;
          this.roomT = 0;
        }
        this.roomT += dt;
        const u = this.slideTime <= 0 ? 1 : Math.min(this.roomT / this.slideTime, 1);
        const s = smoothstep(u);
        cx = this.roomFrom.x + (this.roomTo.x - this.roomFrom.x) * s;
        cy = this.roomFrom.y + (this.roomTo.y - this.roomFrom.y) * s;
        break;
      }

      case "look_ahead": {
        const mx = px - this.lastPlayer.x;
        const my = py - this.lastPlayer.y;
        this.lastPlayer = { x: px, y: py };
        const mag = Math.hypot(mx, my);
        const gx = mag > 0 && this.leadDistance !== 0 ? (mx / mag) * this.leadDistance : 0;
        const gy = mag > 0 && this.leadDistance !== 0 ? (my / mag) * this.leadDistance : 0;
        const a = easeAlpha(this.leadRate, dt);
        this.lead.x += (gx - this.lead.x) * a;
        this.lead.y += (gy - this.lead.y) * a;
        cx = px + this.lead.x;
        cy = py + this.lead.y;
        break;
      }

      case "points_of_interest": {
        let gx = px;
        let gy = py;
        if (this.poiPull !== 0 && opts.pois) {
          for (const o of opts.pois) {
            const dx = o.x - px;
            const dy = o.y - py;
            const w = smoothstepBetween(this.poiFar, this.poiNear, Math.hypot(dx, dy));
            gx += dx * w * this.poiPull;
            gy += dy * w * this.poiPull;
          }
        }
        const a = easeAlpha(this.poiRate, dt);
        cx += (gx - cx) * a;
        cy += (gy - cy) * a;
        break;
      }

      case "aim_offset": {
        const aim = opts.aimPoint ?? playerPos;
        const gx = px + (aim.x - px) * this.aimShare;
        const gy = py + (aim.y - py) * this.aimShare;
        const a = easeAlpha(this.aimRate, dt);
        cx += (gx - cx) * a;
        cy += (gy - cy) * a;
        break;
      }

      case "two_targets": {
        let q = opts.secondTarget ?? playerPos;
        if (this.twoTargetMaxDistance !== null && opts.secondTarget) {
          const d = Math.hypot(opts.secondTarget.x - px, opts.secondTarget.y - py);
          if (d > this.twoTargetMaxDistance) q = playerPos;
        }
        const need = clamp(
          Math.max(Math.abs(q.x - px), Math.abs(q.y - py)) + this.twoTargetPadding,
          this.minView,
          this.maxView,
        );
        this.viewSize += (need - this.viewSize) * easeAlpha(this.twoTargetZoomRate, dt);
        const aMove = easeAlpha(this.twoTargetMoveRate, dt);
        cx += ((px + q.x) / 2 - cx) * aMove;
        cy += ((py + q.y) / 2 - cy) * aMove;
        this.zoom = this.viewWidth / this.viewSize;
        break;
      }
    }

    this.position = { x: cx, y: cy };
    return this.renderPosition();
  }
}
