'use client';

import React, { useEffect, useState } from 'react';

export interface PolygonBoxLike {
  x: number;
  y: number;
  w: number;
  h: number;
  label: string;
  text: string;
  polygon_points?: [number, number][];
  rotation_angle?: number;
  overlap_flagged?: boolean;
}

interface Props {
  apiBase: string;
  relativePath: string;
  selectedBox: PolygonBoxLike | null;
  allBoxes: PolygonBoxLike[];
  onUpdateBox: (patch: Partial<PolygonBoxLike>) => void;
  onFlagOverlaps?: (flaggedIndices: number[]) => void;
}

export function PolygonCropPreviewPanel({
  apiBase,
  relativePath,
  selectedBox,
  allBoxes,
  onUpdateBox,
  onFlagOverlaps,
}: Props) {
  const [shapeMode, setShapeMode] = useState<'rect' | 'rotated' | 'polygon'>('rect');
  const [previewSrc, setPreviewSrc] = useState<string>('');
  const [cropDims, setCropDims] = useState<{ w: number; h: number } | null>(null);
  const [loading, setLoading] = useState(false);
  const [overlapCount, setOverlapCount] = useState<number | null>(null);

  // Keyboard shortcuts: R = Rotate, P = 4-Pt Polygon (disabled while typing in inputs)
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const k = e.key.toLowerCase();
      if (k === 'r') setShapeMode('rotated');
      else if (k === 'p') setShapeMode('polygon');
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  useEffect(() => {
    if (!selectedBox || !relativePath) {
      setPreviewSrc('');
      setCropDims(null);
      return;
    }
    let cancelled = false;
    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const res = await fetch(`${apiBase}/annotator/crop_preview`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            relative_path: relativePath,
            polygon_points:
              selectedBox.polygon_points && selectedBox.polygon_points.length === 4
                ? selectedBox.polygon_points
                : undefined,
            x: selectedBox.x,
            y: selectedBox.y,
            w: selectedBox.w,
            h: selectedBox.h,
            rotation_angle: selectedBox.rotation_angle ?? 0,
          }),
        });
        if (!res.ok) return;
        const data = await res.json();
        if (!cancelled && data.crop_base64) {
          setPreviewSrc(data.crop_base64);
          setCropDims({ w: data.crop_width, h: data.crop_height });
        }
      } catch {
        // Ignore transient preview errors while dragging
      } finally {
        if (!cancelled) setLoading(false);
      }
    }, 180);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [
    apiBase,
    relativePath,
    selectedBox?.x,
    selectedBox?.y,
    selectedBox?.w,
    selectedBox?.h,
    selectedBox?.rotation_angle,
    JSON.stringify(selectedBox?.polygon_points ?? []),
  ]);

  const handleAuditOverlaps = async () => {
    try {
      const res = await fetch(`${apiBase}/annotator/audit_overlaps`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ boxes: allBoxes, iou_threshold: 0.2 }),
      });
      if (!res.ok) return;
      const data = await res.json();
      setOverlapCount(data.flagged_count ?? 0);
      if (onFlagOverlaps && Array.isArray(data.boxes)) {
        const flaggedIdx = data.boxes
          .map((b: { overlap_flagged?: boolean }, i: number) => (b.overlap_flagged ? i : -1))
          .filter((i: number) => i >= 0);
        onFlagOverlaps(flaggedIdx);
      }
    } catch {
      // ignore
    }
  };

  if (!selectedBox) {
    return (
      <div className="rounded-lg border border-slate-700 bg-slate-900/70 p-3 text-xs text-slate-400">
        <div className="flex items-center justify-between">
          <span className="font-semibold text-slate-200">Polygon &amp; Deskewed Crop Preview</span>
          <button
            type="button"
            onClick={handleAuditOverlaps}
            className="rounded bg-amber-600/80 px-2 py-1 text-[11px] font-medium text-white hover:bg-amber-500"
          >
            Audit Overlaps
          </button>
        </div>
        <p className="mt-1">Select a box to adjust rotation, edit 4-point corners, or preview the warpPerspective crop.</p>
        {overlapCount !== null && (
          <p className="mt-1 text-amber-300">Overlapping boxes flagged: {overlapCount}</p>
        )}
      </div>
    );
  }

  const angle = selectedBox.rotation_angle ?? 0;

  return (
    <div className="rounded-lg border border-slate-700 bg-slate-900/80 p-3 text-xs text-slate-200 space-y-2.5">
      <div className="flex items-center justify-between">
        <span className="font-semibold text-sky-300">Geometry &amp; Deskewed Crop Preview</span>
        <div className="flex gap-1">
          {(['rect', 'rotated', 'polygon'] as const).map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => setShapeMode(m)}
              className={`rounded px-2 py-0.5 text-[11px] font-medium ${
                shapeMode === m ? 'bg-sky-600 text-white' : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
              }`}
            >
              {m === 'rect' ? 'Rect' : m === 'rotated' ? 'Rotate' : '4-Pt Poly'}
            </button>
          ))}
        </div>
      </div>

      {shapeMode === 'rotated' && (
        <div className="flex items-center gap-2">
          <span className="text-slate-400 w-16">Angle: {angle.toFixed(1)}°</span>
          <input
            type="range"
            min={-15}
            max={15}
            step={0.5}
            value={angle}
            onChange={(e) => onUpdateBox({ rotation_angle: parseFloat(e.target.value) })}
            className="flex-1 accent-sky-500"
          />
          <button
            type="button"
            onClick={() => onUpdateBox({ rotation_angle: 0 })}
            className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] hover:bg-slate-700"
          >
            0°
          </button>
        </div>
      )}

      {shapeMode === 'polygon' && (
        <div className="grid grid-cols-2 gap-1.5 text-[11px]">
          {(['TL', 'TR', 'BR', 'BL'] as const).map((corner, idx) => {
            const pts: [number, number][] =
              selectedBox.polygon_points && selectedBox.polygon_points.length === 4
                ? selectedBox.polygon_points
                : [
                    [selectedBox.x, selectedBox.y],
                    [selectedBox.x + selectedBox.w, selectedBox.y],
                    [selectedBox.x + selectedBox.w, selectedBox.y + selectedBox.h],
                    [selectedBox.x, selectedBox.y + selectedBox.h],
                  ];
            return (
              <div key={corner} className="flex items-center gap-1 rounded bg-slate-800/80 px-1.5 py-1">
                <span className="font-mono text-sky-400 w-5">{corner}</span>
                <input
                  type="number"
                  value={Math.round(pts[idx][0])}
                  onChange={(e) => {
                    const next = pts.map((p) => [...p] as [number, number]);
                    next[idx][0] = Number(e.target.value);
                    onUpdateBox({ polygon_points: next });
                  }}
                  className="w-12 rounded bg-slate-900 px-1 text-right"
                />
                <input
                  type="number"
                  value={Math.round(pts[idx][1])}
                  onChange={(e) => {
                    const next = pts.map((p) => [...p] as [number, number]);
                    next[idx][1] = Number(e.target.value);
                    onUpdateBox({ polygon_points: next });
                  }}
                  className="w-12 rounded bg-slate-900 px-1 text-right"
                />
              </div>
            );
          })}
        </div>
      )}

      <div className="rounded border border-slate-700 bg-black/50 p-2">
        <div className="mb-1 flex items-center justify-between text-[11px] text-slate-400">
          <span>warpPerspective Crop {cropDims ? `(${cropDims.w}×${cropDims.h})` : ''}</span>
          <button
            type="button"
            onClick={handleAuditOverlaps}
            className="text-amber-400 hover:underline"
          >
            Audit Overlaps{overlapCount !== null ? ` (${overlapCount})` : ''}
          </button>
        </div>
        {loading ? (
          <div className="py-3 text-center text-slate-500">Extracting deskewed crop…</div>
        ) : previewSrc ? (
          <img
            src={previewSrc}
            alt="Deskewed OCR crop preview"
            className="max-h-24 w-full object-contain rounded bg-white"
          />
        ) : (
          <div className="py-3 text-center text-slate-500">No preview</div>
        )}
        <div className="mt-1.5 truncate rounded bg-slate-800/90 px-2 py-1 font-mono text-[11px] text-emerald-300">
          GT: {selectedBox.text || '(empty transcription)'}
        </div>
      </div>
    </div>
  );
}
