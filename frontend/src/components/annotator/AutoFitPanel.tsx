'use client';

import React, { useEffect, useRef } from 'react';

export interface YoloNormalized {
  class_id: number;
  class_name: string;
  cx: number;
  cy: number;
  w: number;
  h: number;
  yolo_line: string;
}

export interface AutoFitPreviewItem {
  index: number;
  status: 'refined' | 'unchanged' | 'manual_review';
  retained_original: boolean;
  warning?: string | null;
  yolo_class: string;
  original_box: { x: number; y: number; w: number; h: number };
  refined_box: { x: number; y: number; w: number; h: number };
  original_yolo: YoloNormalized;
  refined_yolo: YoloNormalized;
}

interface AutoFitPanelProps {
  hasSelectedBox: boolean;
  hasAnyBoxes: boolean;
  isFitting: boolean;
  paddingPx: number;
  onPaddingChange: (val: number) => void;
  snapEdges: boolean;
  onSnapEdgesChange: (val: boolean) => void;
  magnifierEnabled: boolean;
  onMagnifierToggle: (val: boolean) => void;
  magnifierZoom: number;
  onMagnifierZoomChange: (val: number) => void;
  magnifierPos: { x: number; y: number } | null;
  imgRef: React.RefObject<HTMLImageElement | null>;
  pendingPreviews: AutoFitPreviewItem[];
  canReset: boolean;
  onAutoFitSelected: () => void;
  onAutoFitAll: () => void;
  onApplyPreviews: () => void;
  onDiscardPreviews: () => void;
  onResetOriginal: () => void;
  onUndo: () => void;
}

export function AutoFitPanel({
  hasSelectedBox,
  hasAnyBoxes,
  isFitting,
  paddingPx,
  onPaddingChange,
  snapEdges,
  onSnapEdgesChange,
  magnifierEnabled,
  onMagnifierToggle,
  magnifierZoom,
  onMagnifierZoomChange,
  magnifierPos,
  imgRef,
  pendingPreviews,
  canReset,
  onAutoFitSelected,
  onAutoFitAll,
  onApplyPreviews,
  onDiscardPreviews,
  onResetOriginal,
  onUndo,
}: AutoFitPanelProps) {
  const loupeCanvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    if (!magnifierEnabled) return;
    const canvas = loupeCanvasRef.current;
    const img = imgRef.current;
    if (!canvas || !img || !img.naturalWidth || !magnifierPos) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const size = 160;
    canvas.width = size;
    canvas.height = size;
    ctx.imageSmoothingEnabled = false;
    ctx.fillStyle = '#0f172a';
    ctx.fillRect(0, 0, size, size);

    const srcSpan = size / magnifierZoom;
    const sx = magnifierPos.x - srcSpan / 2;
    const sy = magnifierPos.y - srcSpan / 2;
    ctx.drawImage(img, sx, sy, srcSpan, srcSpan, 0, 0, size, size);

    // Crosshair
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.85)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(size / 2, 0);
    ctx.lineTo(size / 2, size);
    ctx.moveTo(0, size / 2);
    ctx.lineTo(size, size / 2);
    ctx.stroke();
  }, [magnifierEnabled, magnifierZoom, magnifierPos, imgRef]);

  const refinedCount = pendingPreviews.filter((p) => p.status === 'refined').length;
  const warningCount = pendingPreviews.filter((p) => p.status === 'manual_review').length;

  return (
    <div className="rounded-lg border border-slate-700/80 bg-slate-900/90 p-2.5 text-xs text-slate-200 space-y-2">
      <div className="flex items-center justify-between">
        <span className="font-semibold text-emerald-400 tracking-wide uppercase text-[11px]">
          Auto-Fit YOLO BBox (OpenCV)
        </span>
        <span className="text-[10px] text-slate-400">Alt+F · Alt+Arrows</span>
      </div>

      {/* Action buttons */}
      <div className="grid grid-cols-2 gap-1.5">
        <button
          type="button"
          disabled={!hasSelectedBox || isFitting}
          onClick={onAutoFitSelected}
          className="px-2 py-1.5 rounded bg-emerald-600 hover:bg-emerald-500 disabled:opacity-40 text-white font-medium text-[11px] transition"
          title="Auto-Fit Selected Bounding Box (Alt+F)"
        >
          {isFitting ? 'Fitting...' : 'Auto-Fit Selected (Alt+F)'}
        </button>
        <button
          type="button"
          disabled={!hasAnyBoxes || isFitting}
          onClick={onAutoFitAll}
          className="px-2 py-1.5 rounded bg-sky-600 hover:bg-sky-500 disabled:opacity-40 text-white font-medium text-[11px] transition"
          title="Fit All Bounding Boxes on Current Image"
        >
          Fit All Boxes
        </button>
      </div>

      {/* Controls: Snap + Padding + Magnifier */}
      <div className="space-y-1.5 pt-1 border-t border-slate-800">
        <label className="flex items-center justify-between gap-2 cursor-pointer">
          <span className="text-slate-300">Snap to Object Edges</span>
          <input
            type="checkbox"
            checked={snapEdges}
            onChange={(e) => onSnapEdgesChange(e.target.checked)}
            className="accent-emerald-500"
          />
        </label>

        <div className="flex items-center justify-between gap-2">
          <span className="text-slate-300">Padding: {paddingPx}px</span>
          <input
            type="range"
            min={0}
            max={10}
            step={1}
            value={paddingPx}
            onChange={(e) => onPaddingChange(Number(e.target.value))}
            className="w-28 accent-emerald-500"
          />
        </div>

        <div className="flex items-center justify-between gap-2">
          <label className="flex items-center gap-1.5 cursor-pointer">
            <input
              type="checkbox"
              checked={magnifierEnabled}
              onChange={(e) => onMagnifierToggle(e.target.checked)}
              className="accent-sky-500"
            />
            <span className="text-slate-300">Small-Object Magnifier</span>
          </label>
          {magnifierEnabled && (
            <select
              value={magnifierZoom}
              onChange={(e) => onMagnifierZoomChange(Number(e.target.value))}
              className="bg-slate-800 border border-slate-700 rounded px-1 py-0.5 text-[11px] text-slate-200"
            >
              <option value={2}>2x</option>
              <option value={4}>4x</option>
              <option value={6}>6x</option>
            </select>
          )}
        </div>
      </div>

      {/* Magnifier Loupe */}
      {magnifierEnabled && (
        <div className="flex flex-col items-center gap-1 pt-1 border-t border-slate-800">
          <canvas
            ref={loupeCanvasRef}
            width={160}
            height={160}
            className="rounded border border-sky-500/50 bg-slate-950"
          />
          <span className="text-[10px] text-slate-400">
            {magnifierPos
              ? `Orig px: (${Math.round(magnifierPos.x)}, ${Math.round(magnifierPos.y)}) · ${magnifierZoom}x`
              : 'Hover canvas or select a box'}
          </span>
        </div>
      )}

      {/* Before / After Preview & Confirmation */}
      {pendingPreviews.length > 0 && (
        <div className="rounded border border-amber-500/50 bg-slate-950/90 p-2 space-y-1.5">
          <div className="flex items-center justify-between">
            <span className="font-semibold text-amber-300 text-[11px]">
              Before / After Preview ({refinedCount} refined{warningCount > 0 ? `, ${warningCount} review` : ''})
            </span>
          </div>
          <div className="max-h-32 overflow-y-auto space-y-1 pr-0.5">
            {pendingPreviews.map((item) => (
              <div
                key={item.index}
                className="rounded bg-slate-900 border border-slate-800 p-1.5 text-[10px] space-y-0.5"
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-slate-200">
                    #{item.index + 1} {item.yolo_class}
                  </span>
                  <span
                    className={
                      item.status === 'refined'
                        ? 'text-emerald-400 font-medium'
                        : item.status === 'manual_review'
                        ? 'text-amber-400 font-medium'
                        : 'text-slate-400'
                    }
                  >
                    {item.status === 'refined'
                      ? 'Refined'
                      : item.status === 'manual_review'
                      ? 'Manual Review'
                      : 'Unchanged'}
                  </span>
                </div>
                <div className="text-slate-400">
                  Before: ({Math.round(item.original_box.x)}, {Math.round(item.original_box.y)},{' '}
                  {Math.round(item.original_box.w)}×{Math.round(item.original_box.h)})
                </div>
                <div className="text-emerald-300">
                  After: ({Math.round(item.refined_box.x)}, {Math.round(item.refined_box.y)},{' '}
                  {Math.round(item.refined_box.w)}×{Math.round(item.refined_box.h)})
                </div>
                <div className="text-slate-500 font-mono truncate" title={item.refined_yolo.yolo_line}>
                  YOLO: {item.refined_yolo.yolo_line}
                </div>
                {item.warning && (
                  <div className="text-amber-300 bg-amber-950/50 border border-amber-700/40 rounded px-1 py-0.5">
                    ⚠ {item.warning}
                  </div>
                )}
              </div>
            ))}
          </div>
          <div className="grid grid-cols-2 gap-1.5 pt-1">
            <button
              type="button"
              onClick={onDiscardPreviews}
              className="px-2 py-1 rounded bg-slate-700 hover:bg-slate-600 text-slate-200 font-medium text-[11px]"
            >
              Hide Before/After
            </button>
            <button
              type="button"
              onClick={onUndo}
              className="px-2 py-1 rounded bg-amber-700/80 hover:bg-amber-600 text-white text-[11px]"
            >
              Revert (Ctrl+Z)
            </button>
          </div>
        </div>
      )}

      {/* Undo & Reset */}
      <div className="grid grid-cols-2 gap-1.5 pt-1 border-t border-slate-800">
        <button
          type="button"
          onClick={onUndo}
          className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 text-[11px]"
        >
          Undo (Ctrl+Z)
        </button>
        <button
          type="button"
          disabled={!canReset}
          onClick={onResetOriginal}
          className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 disabled:opacity-40 text-amber-300 text-[11px]"
        >
          Reset to Pre-Fit
        </button>
      </div>
    </div>
  );
}
