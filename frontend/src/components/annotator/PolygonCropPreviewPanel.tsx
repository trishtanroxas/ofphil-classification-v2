'use client';

import React, { useEffect, useState } from 'react';

export interface SplitLinePreview {
  line_index: number;
  text: string;
  text_modality?: string;
  box_type?: string;
  crop_base64?: string;
  crop_width?: number;
  crop_height?: number;
  transcription_aligned?: boolean;
}

export interface PolygonBoxLike {
  x: number;
  y: number;
  w: number;
  h: number;
  label: string;
  box_type?: string;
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
  onAutoSplitLines?: () => void;
  isSplittingLines?: boolean;
  splitLinePreviews?: SplitLinePreview[];
}

export function PolygonCropPreviewPanel({
  apiBase,
  relativePath,
  selectedBox,
  allBoxes,
  onUpdateBox,
  onFlagOverlaps,
  onAutoSplitLines,
  isSplittingLines = false,
  splitLinePreviews = [],
}: Props) {
  const [shapeMode, setShapeMode] = useState<'rect' | 'rotated' | 'polygon'>('rect');
  const [previewSrc, setPreviewSrc] = useState<string>('');
  const [cropDims, setCropDims] = useState<{ w: number; h: number } | null>(null);
  const [loading, setLoading] = useState(false);
  const [overlapCount, setOverlapCount] = useState<number | null>(null);
  const [detectedLineCount, setDetectedLineCount] = useState<number>(0);
  const [multilineWarning, setMultilineWarning] = useState<string>('');

  // Keep shapeMode button/controls in sync when selecting an existing polygon or rotated box
  useEffect(() => {
    if (!selectedBox) return;
    if (selectedBox.polygon_points && selectedBox.polygon_points.length >= 4) {
      setShapeMode('polygon');
    } else if (Math.abs(selectedBox.rotation_angle ?? 0) > 0.05) {
      setShapeMode('rotated');
    } else {
      setShapeMode('rect');
    }
  }, [selectedBox?.x, selectedBox?.y, selectedBox?.w, selectedBox?.h, selectedBox?.label, selectedBox?.polygon_points?.length, selectedBox?.rotation_angle]);

  const applyShapeMode = (m: 'rect' | 'rotated' | 'polygon') => {
    setShapeMode(m);
    if (!selectedBox) return;
    if (m === 'rect') {
      // Clear 4-pt polygon & rotation so only standard rectangle handles move/resize
      if ((selectedBox.polygon_points && selectedBox.polygon_points.length > 0) || (selectedBox.rotation_angle ?? 0) !== 0) {
        onUpdateBox({ polygon_points: undefined, rotation_angle: 0 });
      }
    } else if (m === 'rotated') {
      // Clear 4-pt polygon so the circular rotation handle appears & works
      if (selectedBox.polygon_points && selectedBox.polygon_points.length > 0) {
        onUpdateBox({ polygon_points: undefined, rotation_angle: selectedBox.rotation_angle ?? 0 });
      }
    } else if (m === 'polygon') {
      // Initialize 6-pt polygon vertices [P1(TL), P2(TM), P3(TR), P4(BR), P5(BM), P6(BL)]
      if (!selectedBox.polygon_points || selectedBox.polygon_points.length !== 6) {
        if (selectedBox.polygon_points && selectedBox.polygon_points.length === 4) {
          // Upgrade legacy 4-pt polygon safely by inserting top-mid and bottom-mid
          const [tl, tr, br, bl] = selectedBox.polygon_points;
          const tm: [number, number] = [Math.round((tl[0] + tr[0]) / 2), Math.round((tl[1] + tr[1]) / 2)];
          const bm: [number, number] = [Math.round((br[0] + bl[0]) / 2), Math.round((br[1] + bl[1]) / 2)];
          onUpdateBox({ polygon_points: [tl, tm, tr, br, bm, bl], rotation_angle: 0 });
        } else {
          const { x, y, w, h } = selectedBox;
          const rad = ((selectedBox.rotation_angle ?? 0) * Math.PI) / 180;
          const cx = x + w / 2;
          const cy = y + h / 2;
          const rot = (dx: number, dy: number): [number, number] => [
            Math.round(cx + dx * Math.cos(rad) - dy * Math.sin(rad)),
            Math.round(cy + dx * Math.sin(rad) + dy * Math.cos(rad)),
          ];
          onUpdateBox({
            polygon_points: [
              rot(-w / 2, -h / 2), // P1 Top-Left
              rot(0, -h / 2),      // P2 Top-Middle
              rot(w / 2, -h / 2),  // P3 Top-Right
              rot(w / 2, h / 2),   // P4 Bottom-Right
              rot(0, h / 2),       // P5 Bottom-Middle
              rot(-w / 2, h / 2),  // P6 Bottom-Left
            ],
            rotation_angle: 0,
          });
        }
      }
    }
  };

  // Keyboard shortcuts: R = Rotate, P = 4-Pt Polygon (disabled while typing in inputs)
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const k = e.key.toLowerCase();
      if (k === 'r') applyShapeMode('rotated');
      else if (k === 'p') applyShapeMode('polygon');
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [selectedBox]);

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
              selectedBox.polygon_points && selectedBox.polygon_points.length >= 4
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

        // Automatic multiline text-line detection for recognition annotations
        const bt = (selectedBox.box_type || 'FORM_SECTION').toUpperCase();
        const isNonRec = ['SIGNATURE', 'SEAL', 'STAMP', 'STAMP_OR_SEAL', 'LOGO', 'THUMBMARK', 'CHECKMARK_OR_CHECKBOX'].includes(bt);
        if (!isNonRec) {
          const detRes = await fetch(`${apiBase}/annotator/detect_lines`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              relative_path: relativePath,
              box: selectedBox,
              use_paddle: true,
              include_previews: false,
            }),
          });
          if (detRes.ok && !cancelled) {
            const detData = await detRes.json();
            setDetectedLineCount(detData.line_count ?? 0);
            setMultilineWarning(detData.is_multiline ? (detData.warning || 'Multiple text lines detected.') : '');
          }
        } else if (!cancelled) {
          setDetectedLineCount(0);
          setMultilineWarning('');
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
              onClick={() => applyShapeMode(m)}
              className={`rounded px-2 py-0.5 text-[11px] font-medium ${
                shapeMode === m ? 'bg-sky-600 text-white' : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
              }`}
            >
              {m === 'rect' ? 'Rect' : m === 'rotated' ? 'Rotate' : '6-Pt Poly'}
            </button>
          ))}
        </div>
      </div>

      {shapeMode === 'rotated' && (
        <div className="flex items-center gap-2">
          <span className="text-slate-400 w-16">Angle: {angle.toFixed(1)}°</span>
          <input
            type="range"
            min={-180}
            max={180}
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
          {(['P1', 'P2', 'P3', 'P4', 'P5', 'P6'] as const).map((corner, idx) => {
            const pts: [number, number][] =
              selectedBox.polygon_points && selectedBox.polygon_points.length === 6
                ? selectedBox.polygon_points
                : [
                    [selectedBox.x, selectedBox.y],
                    [selectedBox.x + selectedBox.w / 2, selectedBox.y],
                    [selectedBox.x + selectedBox.w, selectedBox.y],
                    [selectedBox.x + selectedBox.w, selectedBox.y + selectedBox.h],
                    [selectedBox.x + selectedBox.w / 2, selectedBox.y + selectedBox.h],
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

      {/* Multiline Detection Warning & Auto Split Lines Action */}
      {(multilineWarning || detectedLineCount > 1) && (
        <div className="rounded border border-amber-500/60 bg-amber-950/50 p-2 text-[11px] text-amber-200 space-y-1.5">
          <div className="flex items-start justify-between gap-2">
            <span className="font-semibold text-amber-300">
              ⚠ Multiline Crop ({detectedLineCount > 1 ? `${detectedLineCount} lines` : 'newline text'})
            </span>
          </div>
          <p className="text-[10px] leading-snug text-amber-100/90">{multilineWarning}</p>
        </div>
      )}

      {onAutoSplitLines && (
        <button
          type="button"
          onClick={onAutoSplitLines}
          disabled={isSplittingLines}
          title="Detect actual text-line boundaries and split into single-line polygons (Alt+S)"
          className="w-full rounded bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 px-2.5 py-1.5 text-[11px] font-semibold text-white flex items-center justify-center gap-1.5"
        >
          <span>{isSplittingLines ? 'Splitting Lines…' : 'Auto Split Lines'}</span>
          <kbd className="rounded bg-indigo-800/80 px-1 py-0.5 text-[9px] font-mono text-indigo-100">Alt+S</kbd>
        </button>
      )}

      {splitLinePreviews.length > 0 && (
        <div className="rounded border border-indigo-500/40 bg-slate-950/70 p-2 space-y-1.5">
          <div className="text-[10px] font-semibold text-indigo-300">
            Split Line Previews ({splitLinePreviews.length})
          </div>
          <div className="max-h-40 overflow-y-auto space-y-1.5">
            {splitLinePreviews.map((lp) => (
              <div key={lp.line_index} className="rounded border border-slate-800 bg-slate-900/80 p-1.5 space-y-1">
                <div className="flex items-center justify-between text-[10px] text-slate-400">
                  <span>Line #{lp.line_index + 1} ({lp.text_modality || 'printed'})</span>
                  <span>
                    {lp.crop_width && lp.crop_height ? `${lp.crop_width}×${lp.crop_height}` : ''}
                    {lp.transcription_aligned ? ' · ✓ aligned' : ''}
                  </span>
                </div>
                {lp.crop_base64 && (
                  <img
                    src={lp.crop_base64}
                    alt={`Split line ${lp.line_index + 1}`}
                    className="max-h-12 w-full object-contain rounded bg-white"
                  />
                )}
                {lp.text && (
                  <div className="truncate font-mono text-[10px] text-emerald-300">{lp.text}</div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
