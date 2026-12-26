// TRACE: M7-FN-04 / M7-IMPL-04 -> docs/modules/M7-redblue-interview/functional.md
import { useEffect, useRef } from "react";

interface Props {
  text: string;
  watermarkLabel: string;
}

export function WatermarkedQuestionCanvas({ text, watermarkLabel }: Props) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const width = 760;
    const dpr = window.devicePixelRatio || 1;
    ctx.font = '15px "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif';

    const maxLineW = width - 36;
    const lines: string[] = [];
    let current = "";
    for (const ch of text) {
      if (ch === "\n") {
        lines.push(current);
        current = "";
        continue;
      }
      const next = current + ch;
      if (ctx.measureText(next).width > maxLineW && current) {
        lines.push(current);
        current = ch;
      } else {
        current = next;
      }
    }
    if (current) lines.push(current);

    const lineH = 26;
    const height = Math.max(92, lines.length * lineH + 34);
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    canvas.style.width = "100%";
    canvas.style.maxWidth = `${width}px`;
    canvas.style.height = `${height}px`;

    ctx.scale(dpr, dpr);
    ctx.fillStyle = "#f8f9fb";
    ctx.fillRect(0, 0, width, height);

    // 淡水印斜纹防截图泄露
    ctx.save();
    ctx.fillStyle = "rgba(15, 98, 254, 0.08)";
    ctx.font = '12px "Segoe UI", sans-serif';
    ctx.rotate(-0.22);
    for (let x = -120; x < width + 200; x += 210) {
      for (let y = 0; y < height + 240; y += 72) {
        ctx.fillText(watermarkLabel, x, y);
      }
    }
    ctx.restore();

    // 绘制防复制题面文字
    ctx.fillStyle = "#18202c";
    ctx.font = '15px "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif';
    lines.forEach((ln, i) => {
      ctx.fillText(ln, 18, 30 + i * lineH);
    });
  }, [text, watermarkLabel]);

  return (
    <div style={{ userSelect: "none", WebkitUserSelect: "none" }}>
      <canvas ref={canvasRef} aria-label="面试当前题目画布" style={{ borderRadius: 8, border: "1px solid var(--border)", display: "block" }} />
    </div>
  );
}
