/**
 * Pixel-perfect HTML5 Canvas renderer.
 * Renders the game to an off-screen canvas at (baseW, baseH), then blits it once
 * to the display canvas at the largest whole-number scale with black bars.
 */

export function integerScale(windowW, windowH, baseW, baseH) {
  const scale = Math.max(1, Math.min(Math.floor(windowW / baseW), Math.floor(windowH / baseH)));
  const barX = Math.floor((windowW - baseW * scale) / 2);
  const barY = Math.floor((windowH - baseH * scale) / 2);
  return { scale, barX, barY };
}

export class PixelPerfectViewport {
  constructor(displayCanvas, baseW = 384, baseH = 216) {
    this.displayCanvas = displayCanvas;
    this.displayCtx = displayCanvas.getContext("2d", { alpha: false });
    this.baseW = baseW;
    this.baseH = baseH;

    this.buffer = document.createElement("canvas");
    this.buffer.width = baseW;
    this.buffer.height = baseH;
    this.ctx = this.buffer.getContext("2d", { alpha: false });
    this.ctx.imageSmoothingEnabled = false;

    this.scale = 1;
    this.barX = 0;
    this.barY = 0;

    this.resize(window.innerWidth, window.innerHeight);
  }

  resize(windowW, windowH) {
    this.displayCanvas.width = windowW;
    this.displayCanvas.height = windowH;
    this.displayCtx.imageSmoothingEnabled = false;

    const { scale, barX, barY } = integerScale(windowW, windowH, this.baseW, this.baseH);
    this.scale = scale;
    this.barX = barX;
    this.barY = barY;
  }

  /**
   * Snap a coordinate to a whole game pixel before drawing onto this.ctx.
   */
  snap(value) {
    return Math.round(value);
  }

  /**
   * Present the off-screen base-resolution buffer with integer scaling and black bars.
   */
  present() {
    const ctx = this.displayCtx;
    ctx.imageSmoothingEnabled = false;
    ctx.fillStyle = "#000000";
    ctx.fillRect(0, 0, this.displayCanvas.width, this.displayCanvas.height);
    ctx.drawImage(
      this.buffer,
      0,
      0,
      this.baseW,
      this.baseH,
      this.barX,
      this.barY,
      this.baseW * this.scale,
      this.baseH * this.scale
    );
  }
}
