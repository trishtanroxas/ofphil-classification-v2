'use client';

import React, { useEffect, useRef, useState } from 'react';
import { PolygonBoxLike } from './PolygonCropPreviewPanel';

interface Props {
  apiBase: string;
  fileName: string;
  relativePath: string;
  boxIndex: number | null;
  selectedBox: PolygonBoxLike | null;
}

interface SegResult {
  segmentation_quality_score: number;
  needs_manual_correction: boolean;
  ink_ratio: number;
  connected_components_kept: number;
  previews: {
    original_crop_b64: string;
    mask_b64: string;
    isolated_signature_b64: string;
    skeleton_b64: string;
  };
  stroke_features: Record<string, number | string>;
}

export function AnnotatorV3SignaturePanel({
  apiBase,
  fileName,
  relativePath,
  boxIndex,
  selectedBox,
}: Props) {
  const [seg, setSeg] = useState<SegResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [showMask, setShowMask] = useState(true);
  const [editMode, setEditMode] = useState(false);
  const [tool, setTool] = useState<'brush' | 'eraser'>('brush');
  const [brushSize, setBrushSize] = useState(6);
  const [maskOpacity, setMaskOpacity] = useState(0.65);
  const [showSkeleton, setShowSkeleton] = useState(true);
  const [saveMsg, setSaveMsg] = useState('');

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const drawingRef = useRef(false);
  const undoStackRef = useRef<ImageData[]>([]);

  const runAutoSegment = async () => {
    if (!selectedBox || !relativePath) return;
    setLoading(true);
    setSaveMsg('');
    try {
      const res = await fetch(`${apiBase}/annotator/v3/segment_signature`, {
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
      if (!res.ok) {
        const errText = await res.text();
        setSaveMsg(`Segment failed (${res.status}): ${errText.slice(0, 120)}`);
        return;
      }
      const data = await res.json();
      setSeg(data);
    } catch (err) {
      setSaveMsg(`Backend unreachable (${String(err)}). Make sure FastAPI is running on ${apiBase}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!editMode || !seg?.previews.mask_b64 || !canvasRef.current) return;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const img = new Image();
    img.onload = () => {
      canvas.width = img.width;
      canvas.height = img.height;
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(img, 0, 0);
      undoStackRef.current = [ctx.getImageData(0, 0, canvas.width, canvas.height)];
    };
    img.src = seg.previews.mask_b64;
  }, [editMode, seg?.previews.mask_b64]);

  const paintAt = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const rect = canvas.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width) * canvas.width;
    const y = ((e.clientY - rect.top) / rect.height) * canvas.height;
    ctx.fillStyle = tool === 'brush' ? '#ffffff' : '#000000';
    ctx.beginPath();
    ctx.arc(x, y, brushSize, 0, Math.PI * 2);
    ctx.fill();
  };

  const handleUndoMask = () => {
    const canvas = canvasRef.current;
    if (!canvas || undoStackRef.current.length <= 1) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    undoStackRef.current.pop();
    const prev = undoStackRef.current[undoStackRef.current.length - 1];
    ctx.putImageData(prev, 0, 0);
  };

  const handleSaveVerifiedMask = async () => {
    if (!selectedBox || !seg || boxIndex === null) return;
    const maskB64 =
      editMode && canvasRef.current
        ? canvasRef.current.toDataURL('image/png')
        : seg.previews.mask_b64;
    const res = await fetch(`${apiBase}/annotator/v3/save_signature_mask`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        file_name: fileName,
        relative_path: relativePath,
        box_index: boxIndex,
        mask_png_b64: maskB64,
        x: selectedBox.x,
        y: selectedBox.y,
        w: selectedBox.w,
        h: selectedBox.h,
        rotation_angle: selectedBox.rotation_angle ?? 0,
        polygon_points: selectedBox.polygon_points,
        verification_status: 'VERIFIED',
      }),
    });
    if (res.ok) {
      setSaveMsg('Verified mask & stroke features saved!');
    }
  };

  if (!selectedBox) return null;

  return (
    <div className="rounded-lg border border-indigo-700/60 bg-slate-900/90 p-3 text-xs text-slate-200 space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-1.5">
        <span className="font-semibold text-indigo-300">V3 Signature Segmentation &amp; Mask Tools</span>
        <div className="flex flex-wrap gap-1">
          <button
            type="button"
            disabled={loading}
            onClick={runAutoSegment}
            className="rounded bg-indigo-600 px-2 py-1 text-[11px] font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
          >
            {loading ? 'Segmenting…' : 'Auto Segment'}
          </button>
          <button
            type="button"
            onClick={() => setShowMask((v) => !v)}
            className="rounded bg-slate-800 px-2 py-1 text-[11px] hover:bg-slate-700"
          >
            {showMask ? 'Hide Masks' : 'Show Masks'}
          </button>
          <button
            type="button"
            onClick={() => setShowSkeleton((v) => !v)}
            className="rounded bg-slate-800 px-2 py-1 text-[11px] hover:bg-slate-700"
          >
            {showSkeleton ? 'Hide Skeleton' : 'Preview Skeleton'}
          </button>
          {seg && (
            <button
              type="button"
              onClick={() => setEditMode((v) => !v)}
              className={`rounded px-2 py-1 text-[11px] font-medium ${
                editMode ? 'bg-emerald-600 text-white' : 'bg-slate-800 hover:bg-slate-700'
              }`}
            >
              {editMode ? 'Editing Mask' : 'Edit Mask'}
            </button>
          )}
        </div>
      </div>

      {seg && (
        <>
          <div className="flex items-center justify-between rounded bg-slate-800/80 px-2 py-1 text-[11px]">
            <span>
              Quality:{' '}
              <strong className={seg.needs_manual_correction ? 'text-amber-400' : 'text-emerald-400'}>
                {(seg.segmentation_quality_score * 100).toFixed(1)}%
              </strong>
              {seg.needs_manual_correction ? ' (Review Flagged)' : ' (Reliable)'}
            </span>
            <span>
              Ink: {(seg.ink_ratio * 100).toFixed(1)}% | CC: {seg.connected_components_kept}
            </span>
          </div>

          {editMode && (
            <div className="space-y-1.5 rounded border border-emerald-700/50 bg-slate-950/80 p-2">
              <div className="flex flex-wrap items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => setTool('brush')}
                  className={`rounded px-2 py-0.5 text-[11px] ${tool === 'brush' ? 'bg-sky-600 text-white' : 'bg-slate-800'}`}
                >
                  Brush
                </button>
                <button
                  type="button"
                  onClick={() => setTool('eraser')}
                  className={`rounded px-2 py-0.5 text-[11px] ${tool === 'eraser' ? 'bg-rose-600 text-white' : 'bg-slate-800'}`}
                >
                  Eraser
                </button>
                <span className="text-[10px] text-slate-400">Size:{brushSize}px</span>
                <input
                  type="range"
                  min={2}
                  max={20}
                  value={brushSize}
                  onChange={(e) => setBrushSize(Number(e.target.value))}
                  className="w-16 accent-sky-500"
                />
                <span className="text-[10px] text-slate-400">Opacity</span>
                <input
                  type="range"
                  min={0.2}
                  max={1}
                  step={0.1}
                  value={maskOpacity}
                  onChange={(e) => setMaskOpacity(Number(e.target.value))}
                  className="w-14 accent-sky-500"
                />
                <button type="button" onClick={handleUndoMask} className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px]">
                  Undo
                </button>
                <button type="button" onClick={runAutoSegment} className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px]">
                  Reset
                </button>
              </div>
              <canvas
                ref={canvasRef}
                style={{ opacity: maskOpacity }}
                onMouseDown={(e) => {
                  drawingRef.current = true;
                  paintAt(e);
                }}
                onMouseMove={(e) => {
                  if (drawingRef.current) paintAt(e);
                }}
                onMouseUp={() => {
                  drawingRef.current = false;
                  const c = canvasRef.current;
                  const ctx = c?.getContext('2d');
                  if (c && ctx) undoStackRef.current.push(ctx.getImageData(0, 0, c.width, c.height));
                }}
                className="max-h-32 w-full cursor-crosshair rounded border border-slate-700 bg-black object-contain"
              />
            </div>
          )}

          {showMask && (
            <div className="grid grid-cols-2 gap-1.5">
              <div className="rounded bg-black/40 p-1">
                <div className="text-[10px] text-slate-400 mb-0.5">1. Original Crop</div>
                <img src={seg.previews.original_crop_b64} alt="Original" className="max-h-20 w-full object-contain bg-white rounded" />
              </div>
              <div className="rounded bg-black/40 p-1">
                <div className="text-[10px] text-slate-400 mb-0.5">2. Segmentation Mask</div>
                <img src={seg.previews.mask_b64} alt="Mask" className="max-h-20 w-full object-contain bg-black rounded" />
              </div>
              <div className="rounded bg-black/40 p-1">
                <div className="text-[10px] text-slate-400 mb-0.5">3. Isolated Signature</div>
                <img src={seg.previews.isolated_signature_b64} alt="Isolated" className="max-h-20 w-full object-contain bg-white rounded" />
              </div>
              {showSkeleton && (
                <div className="rounded bg-black/40 p-1">
                  <div className="text-[10px] text-slate-400 mb-0.5">4. Skeletonized</div>
                  <img src={seg.previews.skeleton_b64} alt="Skeleton" className="max-h-20 w-full object-contain bg-black rounded" />
                </div>
              )}
            </div>
          )}

          <div className="flex items-center justify-between">
            <span className="text-[10px] text-slate-400">
              Stroke W: {seg.stroke_features.stroke_width_mean_px}px | Skel: {seg.stroke_features.skeleton_length_px}px | End/Junc: {seg.stroke_features.endpoint_count}/{seg.stroke_features.junction_count}
            </span>
            <button
              type="button"
              onClick={handleSaveVerifiedMask}
              className="rounded bg-emerald-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-emerald-500"
            >
              Accept &amp; Save Mask
            </button>
          </div>
          {saveMsg && <div className="text-[11px] text-emerald-400">{saveMsg}</div>}
        </>
      )}
    </div>
  );
}
