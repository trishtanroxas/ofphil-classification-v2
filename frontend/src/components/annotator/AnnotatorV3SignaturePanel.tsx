'use client';

import React, { useEffect, useRef, useState } from 'react';
import { PolygonBoxLike } from './PolygonCropPreviewPanel';

interface Props {
  apiBase: string;
  elementType?: 'signature' | 'stamp' | 'seal' | 'logo';
  fileName: string;
  relativePath: string;
  boxIndex: number | null;
  selectedBox: PolygonBoxLike | null;
  printedBoxes?: { x: number; y: number; w: number; h: number }[];
  onMaskSaved?: () => void;
}

interface SegResult {
  quality_status: 'UNVERIFIED_CLEAN' | 'MANUALLY_EDITED' | 'NEEDS_REVIEW' | 'INCONCLUSIVE' | 'RELIABLE';
  segmentation_quality_score: number;
  needs_manual_correction: boolean;
  printed_text_contamination_ratio: number;
  printed_text_removed_ratio?: number;
  ambiguous_overlap_ratio: number;
  ink_ratio: number;
  connected_components_kept: number;
  seal_type?: string;
  estimated_seal_type?: string;
  quality_warnings?: string[];
  previews: {
    original_crop_b64: string;
    mask_b64: string;
    overlay_b64?: string;
    isolated_signature_b64: string;
    skeleton_b64: string;
    contrast_enhanced_b64?: string;
    gradient_magnitude_b64?: string;
    edge_map_b64?: string;
    contour_edge_b64?: string;
  };
  stroke_features: Record<string, number | string>;
}

export function AnnotatorV3SignaturePanel({
  apiBase,
  elementType = 'signature',
  fileName,
  relativePath,
  boxIndex,
  selectedBox,
  printedBoxes = [],
  onMaskSaved,
}: Props) {
  const [seg, setSeg] = useState<SegResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [showMask, setShowMask] = useState(true);
  const [editMode, setEditMode] = useState(false);
  const [tool, setTool] = useState<'brush' | 'eraser'>('brush');
  const [brushRadius, setBrushRadius] = useState(10);
  const [maskOpacity, setMaskOpacity] = useState(0.75);
  const [showSkeleton, setShowSkeleton] = useState(true);
  const [beforeAfter, setBeforeAfter] = useState(false);
  const [fullScreen, setFullScreen] = useState(false);
  const [maskZoom, setMaskZoom] = useState(1);
  const [maskPan, setMaskPan] = useState({ x: 0, y: 0 });
  const [spaceDown, setSpaceDown] = useState(false);
  const [isPanning, setIsPanning] = useState(false);
  const [saveMsg, setSaveMsg] = useState('');
  const [sealTypeOverride, setSealTypeOverride] = useState<string>('AUTO');
  const [captureType, setCaptureType] = useState<string>('ORIGINAL');
  const [manipulationLabel, setManipulationLabel] = useState<'UNVERIFIED' | 'AUTHENTIC' | 'MANIPULATED'>('UNVERIFIED');
  const [savedInfo, setSavedInfo] = useState<{
    exists: boolean;
    mask_path?: string;
    csv_path?: string;
    mask_b64?: string;
    record?: Record<string, number | string> | null;
  } | null>(null);
  const [cursorPos, setCursorPos] = useState<{ x: number; y: number; visible: boolean }>({
    x: 0,
    y: 0,
    visible: false,
  });

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const viewportRef = useRef<HTMLDivElement | null>(null);
  const drawingRef = useRef(false);
  const panStartRef = useRef<{ x: number; y: number; panX: number; panY: number } | null>(null);
  const lastPtRef = useRef<{ x: number; y: number } | null>(null);
  const undoStackRef = useRef<ImageData[]>([]);
  const redoStackRef = useRef<ImageData[]>([]);
  const abortRef = useRef<AbortController | null>(null);
  const syncTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Immediately clear stale state, abort outdated requests, and check if a saved mask already exists
  useEffect(() => {
    abortRef.current?.abort();
    if (syncTimerRef.current) clearTimeout(syncTimerRef.current);
    setSeg(null);
    setEditMode(false);
    setBeforeAfter(false);
    setFullScreen(false);
    setMaskZoom(1);
    setMaskPan({ x: 0, y: 0 });
    setSpaceDown(false);
    setIsPanning(false);
    setSaveMsg('');
    setSavedInfo(null);
    undoStackRef.current = [];
    redoStackRef.current = [];
    if (!fileName || boxIndex === null) return;
    fetch(
      `${apiBase}/annotations/element/saved-mask?element_type=${encodeURIComponent(elementType)}&file_name=${encodeURIComponent(fileName)}&box_index=${boxIndex}`
    )
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d) setSavedInfo(d);
      })
      .catch(() => {});
  }, [apiBase, elementType, fileName, boxIndex]);

  // Keyboard shortcuts: B=Brush, E=Eraser, [/]=Radius, +/-/0=Zoom, Space=Pan, Ctrl+Z/Y=Undo/Redo, F=FullScreen, Esc=Exit
  useEffect(() => {
    if (!editMode && !fullScreen) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      if (e.code === 'Space') {
        e.preventDefault();
        setSpaceDown(true);
        return;
      }
      const k = e.key.toLowerCase();
      if ((e.ctrlKey || e.metaKey) && k === 'z') {
        e.preventDefault();
        if (e.shiftKey) handleRedoMask();
        else handleUndoMask();
        return;
      }
      if ((e.ctrlKey || e.metaKey) && k === 'y') {
        e.preventDefault();
        handleRedoMask();
        return;
      }
      if (editMode && k === 'b') setTool('brush');
      else if (editMode && k === 'e') setTool('eraser');
      else if (editMode && e.key === '[') setBrushRadius((r) => Math.max(1, r - 2));
      else if (editMode && e.key === ']') setBrushRadius((r) => Math.min(100, r + 2));
      else if (e.key === '+' || e.key === '=') {
        e.preventDefault();
        setMaskZoom((z) => Math.min(8, Number((z * 1.25).toFixed(2))));
      } else if (e.key === '-' || e.key === '_') {
        e.preventDefault();
        setMaskZoom((z) => Math.max(0.5, Number((z / 1.25).toFixed(2))));
      } else if (e.key === '0') {
        e.preventDefault();
        setMaskZoom(1);
        setMaskPan({ x: 0, y: 0 });
      } else if (k === 'f') {
        setFullScreen((v) => !v);
      } else if (e.key === 'Escape') {
        if (fullScreen) setFullScreen(false);
        else setEditMode(false);
      }
    };
    const onKeyUp = (e: KeyboardEvent) => {
      if (e.code === 'Space') {
        setSpaceDown(false);
        setIsPanning(false);
        panStartRef.current = null;
      }
    };
    window.addEventListener('keydown', onKeyDown);
    window.addEventListener('keyup', onKeyUp);
    return () => {
      window.removeEventListener('keydown', onKeyDown);
      window.removeEventListener('keyup', onKeyUp);
    };
  }, [editMode, fullScreen]);

  const callSegmentApi = async (autoClean: boolean) => {
    if (!selectedBox || !relativePath) return;
    abortRef.current?.abort();
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    setLoading(true);
    setSaveMsg('');
    try {
      const res = await fetch(`${apiBase}/annotations/element/auto-segment`, {
        method: 'POST',
        signal: ctrl.signal,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          element_type: elementType,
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
          auto_clean: autoClean,
          printed_boxes: printedBoxes,
          seal_type: elementType === 'seal' && sealTypeOverride !== 'AUTO' ? sealTypeOverride : undefined,
          capture_condition:
            elementType === 'seal' || elementType === 'logo'
              ? { document_capture_type: captureType }
              : undefined,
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
      if ((err as Error)?.name !== 'AbortError') {
        setSaveMsg(`Backend unreachable (${String(err)}).`);
      }
    } finally {
      setLoading(false);
    }
  };

  // Authoritative sync: recompute element-specific previews + features + quality from edited canvas mask
  const scheduleRecomputeFromCanvas = () => {
    if (!selectedBox || !canvasRef.current || !relativePath) return;
    if (syncTimerRef.current) clearTimeout(syncTimerRef.current);
    const maskB64 = canvasRef.current.toDataURL('image/png');
    syncTimerRef.current = setTimeout(async () => {
      setSyncing(true);
      try {
        const activeSealType =
          elementType === 'seal'
            ? sealTypeOverride !== 'AUTO'
              ? sealTypeOverride
              : seg?.seal_type
            : undefined;
        const res = await fetch(`${apiBase}/annotations/element/recompute-from-mask`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            element_type: elementType,
            relative_path: relativePath,
            mask_png_b64: maskB64,
            polygon_points:
              selectedBox.polygon_points && selectedBox.polygon_points.length === 4
                ? selectedBox.polygon_points
                : undefined,
            x: selectedBox.x,
            y: selectedBox.y,
            w: selectedBox.w,
            h: selectedBox.h,
            rotation_angle: selectedBox.rotation_angle ?? 0,
            printed_boxes: printedBoxes,
            seal_type: activeSealType,
            capture_condition:
              elementType === 'seal' || elementType === 'logo'
                ? { document_capture_type: captureType }
                : undefined,
          }),
        });
        if (!res.ok) return;
        const data = await res.json();
        setSeg(data);
      } catch {
        // ignore transient sync errors
      } finally {
        setSyncing(false);
      }
    }, 250);
  };

  useEffect(() => {
    if (!editMode || !seg?.previews.mask_b64 || !canvasRef.current) return;
    if (undoStackRef.current.length > 0) return; // Don't overwrite active canvas during live edits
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
      redoStackRef.current = [];
    };
    img.src = seg.previews.mask_b64;
  }, [editMode, seg?.previews.mask_b64]);

  const toCanvasCoords = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current!;
    const rect = canvas.getBoundingClientRect();
    return {
      x: ((e.clientX - rect.left) * canvas.width) / Math.max(1, rect.width),
      y: ((e.clientY - rect.top) * canvas.height) / Math.max(1, rect.height),
    };
  };

  const paintInterpolated = (pt: { x: number; y: number }) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const color = tool === 'brush' ? '#ffffff' : '#000000';
    ctx.strokeStyle = color;
    ctx.fillStyle = color;
    ctx.lineWidth = brushRadius * 2;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    if (lastPtRef.current) {
      ctx.beginPath();
      ctx.moveTo(lastPtRef.current.x, lastPtRef.current.y);
      ctx.lineTo(pt.x, pt.y);
      ctx.stroke();
    } else {
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, brushRadius, 0, Math.PI * 2);
      ctx.fill();
    }
    lastPtRef.current = pt;
  };

  const handleUndoMask = () => {
    const canvas = canvasRef.current;
    if (!canvas || undoStackRef.current.length <= 1) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const popped = undoStackRef.current.pop();
    if (popped) redoStackRef.current.push(popped);
    ctx.putImageData(undoStackRef.current[undoStackRef.current.length - 1], 0, 0);
    scheduleRecomputeFromCanvas();
  };

  const handleRedoMask = () => {
    const canvas = canvasRef.current;
    if (!canvas || redoStackRef.current.length === 0) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const next = redoStackRef.current.pop();
    if (next) {
      undoStackRef.current.push(next);
      ctx.putImageData(next, 0, 0);
      scheduleRecomputeFromCanvas();
    }
  };

  const handleSaveVerifiedMask = async () => {
    if (!selectedBox || !seg || boxIndex === null) return;
    const maskB64 =
      editMode && canvasRef.current
        ? canvasRef.current.toDataURL('image/png')
        : seg.previews.mask_b64;
    try {
      const res = await fetch(`${apiBase}/annotations/element/save-mask`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          element_type: elementType,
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
          manipulation_label: manipulationLabel,
          seal_type:
            elementType === 'seal'
              ? sealTypeOverride !== 'AUTO'
                ? sealTypeOverride
                : seg?.seal_type
              : undefined,
          capture_condition:
            elementType === 'seal' || elementType === 'logo'
              ? { document_capture_type: captureType }
              : undefined,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        const rec = data?.record || {};
        const savedElem = String(rec.element_type || elementType);
        const recQual = String(rec.segmentation_quality || seg.quality_status);
        setSeg((prev) =>
          prev
            ? {
                ...prev,
                quality_status: (recQual === 'CLEAN' ? 'UNVERIFIED_CLEAN' : recQual) as SegResult['quality_status'],
              }
            : prev
        );
        setSaveMsg(`Saved! Quality=${recQual} · Mask=VERIFIED · Auth=${manipulationLabel}`);
        setSavedInfo({
          exists: true,
          mask_path: rec.mask_path,
          csv_path:
            savedElem === 'signature'
              ? 'data/interim/document_processing/element_masks/signature/signature_stroke_features.csv'
              : `data/interim/document_processing/element_masks/${savedElem}/${savedElem}_features.csv`,
          mask_b64: maskB64,
          record: rec,
        });
        onMaskSaved?.();
      }
    } catch (err) {
      setSaveMsg(`Save failed: ${String(err)}`);
    }
  };

  const handleDeleteSavedRecord = async () => {
    if (!fileName || boxIndex === null) return;
    if (!window.confirm(`Delete saved ${elementType} segmentation record for ${fileName} #${boxIndex}?`)) return;
    try {
      const res = await fetch(
        `${apiBase}/annotations/element/delete-record?element_type=${encodeURIComponent(elementType)}&file_name=${encodeURIComponent(fileName)}&box_index=${boxIndex}`,
        { method: 'DELETE' }
      );
      if (res.ok) {
        setSavedInfo(null);
        setSaveMsg(`Deleted ${elementType} segmentation record.`);
        onMaskSaved?.();
      } else {
        setSaveMsg(`Delete failed (${res.status}).`);
      }
    } catch (err) {
      setSaveMsg(`Delete failed: ${String(err)}`);
    }
  };

  if (!selectedBox) return null;

  const badgeColor =
    seg?.quality_status === 'MANUALLY_EDITED' || seg?.quality_status === 'UNVERIFIED_CLEAN'
      ? 'bg-emerald-700/70 text-emerald-200'
      : seg?.quality_status === 'NEEDS_REVIEW'
      ? 'bg-amber-700/70 text-amber-200'
      : 'bg-rose-700/70 text-rose-200';

  return (
    <div
      className={
        fullScreen
          ? 'fixed inset-0 z-50 flex flex-col overflow-y-auto bg-slate-950/95 p-5 text-xs text-slate-200 space-y-3'
          : 'rounded-lg border border-indigo-700/60 bg-slate-900/90 p-3 text-xs text-slate-200 space-y-2.5'
      }
    >
      <div className="flex flex-wrap items-center justify-between gap-1">
        <span className={`font-semibold text-indigo-300 ${fullScreen ? 'text-sm' : ''}`}>
          V3 {elementType.charAt(0).toUpperCase() + elementType.slice(1)} Segmentation &amp; Mask Editor
        </span>
        <div className="flex flex-wrap gap-1">
          <button
            type="button"
            onClick={() => setFullScreen((v) => !v)}
            className={`rounded px-2 py-1 text-[11px] font-medium ${
              fullScreen ? 'bg-rose-600 text-white hover:bg-rose-500' : 'bg-slate-800 text-sky-300 hover:bg-slate-700'
            }`}
            title={fullScreen ? 'Exit Full Screen (Esc)' : 'Open Full Screen Mask Editor'}
          >
            {fullScreen ? '✕ Exit Full Screen' : '⛶ Full Screen'}
          </button>
          <button
            type="button"
            disabled={loading}
            onClick={() => {
              undoStackRef.current = [];
              callSegmentApi(false);
            }}
            className="rounded bg-indigo-600 px-2 py-1 text-[11px] font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
          >
            {loading ? 'Working…' : 'Auto Segment'}
          </button>
          <button
            type="button"
            disabled={loading}
            onClick={() => {
              undoStackRef.current = [];
              callSegmentApi(true);
            }}
            className="rounded bg-amber-600 px-2 py-1 text-[11px] font-medium text-white hover:bg-amber-500 disabled:opacity-50"
          >
            Auto Clean
          </button>
          <button
            type="button"
            onClick={() => setShowMask((v) => !v)}
            className="rounded bg-slate-800 px-2 py-1 text-[11px] hover:bg-slate-700"
          >
            {showMask ? 'Hide Masks' : 'Show Masks'}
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
          <div className="flex flex-wrap items-center justify-between gap-1 rounded bg-slate-800/80 px-2 py-1 text-[11px]">
            <span className={`rounded px-1.5 py-0.5 font-semibold ${badgeColor}`}>
              {seg.quality_status} ({(seg.segmentation_quality_score * 100).toFixed(0)}%)
              {syncing ? ' · syncing…' : ''}
            </span>
            <span className="text-slate-300">
              Removed Printed: {((seg.printed_text_removed_ratio ?? 0) * 100).toFixed(0)}% | Overlap:{' '}
              {(seg.ambiguous_overlap_ratio * 100).toFixed(0)}%
            </span>
          </div>
          {(seg.printed_text_removed_ratio ?? 0) < 0.02 && seg.printed_text_contamination_ratio > 0.05 && (
            <div className="rounded border border-amber-600/60 bg-amber-950/50 px-2 py-1 text-[11px] text-amber-300">
              Warning: Auto Clean could not separate all printed text automatically. Use the circular Eraser (E) to clean remaining text.
            </div>
          )}

          {editMode && (
            <div className="space-y-1.5 rounded border border-emerald-700/50 bg-slate-950/80 p-2">
              <div className="flex flex-wrap items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => setTool('brush')}
                  className={`rounded px-2 py-0.5 text-[11px] ${tool === 'brush' ? 'bg-sky-600 text-white' : 'bg-slate-800'}`}
                >
                  Brush (B)
                </button>
                <button
                  type="button"
                  onClick={() => setTool('eraser')}
                  className={`rounded px-2 py-0.5 text-[11px] ${tool === 'eraser' ? 'bg-rose-600 text-white' : 'bg-slate-800'}`}
                >
                  Eraser (E)
                </button>
                <span className="text-[10px] text-slate-400">R:{brushRadius}px</span>
                <input
                  type="range"
                  min={1}
                  max={100}
                  value={brushRadius}
                  onChange={(e) => setBrushRadius(Number(e.target.value))}
                  className="w-16 accent-sky-500"
                />
                <input
                  type="range"
                  min={0.2}
                  max={1}
                  step={0.1}
                  value={maskOpacity}
                  onChange={(e) => setMaskOpacity(Number(e.target.value))}
                  className="w-12 accent-sky-500"
                  title="Mask Opacity"
                />
                <button type="button" onClick={handleUndoMask} className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px]">
                  Undo
                </button>
                <button type="button" onClick={handleRedoMask} className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px]">
                  Redo
                </button>
                <button
                  type="button"
                  onClick={() => {
                    undoStackRef.current = [];
                    callSegmentApi(true);
                  }}
                  className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px]"
                >
                  Reset
                </button>
                <button
                  type="button"
                  onClick={() => setBeforeAfter((v) => !v)}
                  className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px]"
                >
                  {beforeAfter ? 'After' : 'Before'}
                </button>
                <div className="flex items-center gap-0.5 rounded bg-slate-800/80 px-1 py-0.5">
                  <button
                    type="button"
                    onClick={() => setMaskZoom((z) => Math.max(0.5, Number((z / 1.25).toFixed(2))))}
                    className="rounded px-1 text-[11px] hover:bg-slate-700"
                    title="Zoom Out (-)"
                  >
                    −
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setMaskZoom(1);
                      setMaskPan({ x: 0, y: 0 });
                    }}
                    className="px-1 text-[10px] font-mono text-slate-300 hover:text-white"
                    title="Reset Zoom & Pan (0)"
                  >
                    {Math.round(maskZoom * 100)}%
                  </button>
                  <button
                    type="button"
                    onClick={() => setMaskZoom((z) => Math.min(8, Number((z * 1.25).toFixed(2))))}
                    className="rounded px-1 text-[11px] hover:bg-slate-700"
                    title="Zoom In (+)"
                  >
                    +
                  </button>
                </div>
                {fullScreen && (
                  <span className="text-[10px] text-slate-400">
                    B:Brush · E:Eraser · [/]:Size · +/-/0:Zoom · Space+Drag:Pan · Ctrl+Z/Y:Undo/Redo · F:FullScreen
                  </span>
                )}
                <button
                  type="button"
                  onClick={() => setFullScreen((v) => !v)}
                  className={`ml-auto rounded px-2 py-0.5 text-[10px] font-medium ${
                    fullScreen ? 'bg-rose-600 text-white hover:bg-rose-500' : 'bg-sky-700 text-white hover:bg-sky-600'
                  }`}
                  title={fullScreen ? 'Exit Full Screen (Esc / F)' : 'Expand Mask Editor to Full Screen (F)'}
                >
                  {fullScreen ? '✕ Exit Full Screen' : '⛶ Full Screen'}
                </button>
              </div>
              <div
                ref={viewportRef}
                className="relative flex items-center justify-center overflow-hidden rounded border border-slate-700 bg-black select-none"
                style={{ cursor: spaceDown ? (isPanning ? 'grabbing' : 'grab') : undefined }}
                onWheel={(e) => {
                  e.preventDefault();
                  if (e.ctrlKey || e.metaKey) {
                    setMaskZoom((z) =>
                      e.deltaY < 0
                        ? Math.min(8, Number((z * 1.15).toFixed(2)))
                        : Math.max(0.5, Number((z / 1.15).toFixed(2)))
                    );
                  } else {
                    setBrushRadius((r) => Math.max(1, Math.min(100, r + (e.deltaY < 0 ? 2 : -2))));
                  }
                }}
                onMouseDown={(e) => {
                  if (spaceDown || e.button === 1) {
                    e.preventDefault();
                    setIsPanning(true);
                    panStartRef.current = { x: e.clientX, y: e.clientY, panX: maskPan.x, panY: maskPan.y };
                  }
                }}
                onMouseMove={(e) => {
                  const vp = viewportRef.current;
                  if (vp) {
                    const vpRect = vp.getBoundingClientRect();
                    setCursorPos({ x: e.clientX - vpRect.left, y: e.clientY - vpRect.top, visible: !spaceDown });
                  }
                  if (panStartRef.current) {
                    setMaskPan({
                      x: panStartRef.current.panX + (e.clientX - panStartRef.current.x),
                      y: panStartRef.current.panY + (e.clientY - panStartRef.current.y),
                    });
                  }
                }}
                onMouseUp={() => {
                  if (panStartRef.current) {
                    panStartRef.current = null;
                    setIsPanning(false);
                  }
                }}
                onMouseLeave={() => {
                  if (panStartRef.current) {
                    panStartRef.current = null;
                    setIsPanning(false);
                  }
                  setCursorPos((c) => ({ ...c, visible: false }));
                }}
              >
                <div
                  className="inline-block leading-none"
                  style={{
                    transform: `translate(${maskPan.x}px, ${maskPan.y}px) scale(${maskZoom})`,
                    transformOrigin: 'center center',
                  }}
                >
                  {beforeAfter ? (
                    <img
                      src={seg.previews.original_crop_b64}
                      alt="Before original"
                      className={`${fullScreen ? 'max-h-[70vh]' : 'max-h-36'} max-w-full w-auto h-auto object-contain bg-white pointer-events-none`}
                    />
                  ) : (
                    <canvas
                      ref={canvasRef}
                      style={{ opacity: maskOpacity, cursor: spaceDown ? (isPanning ? 'grabbing' : 'grab') : 'none' }}
                      onMouseLeave={() => {
                        if (drawingRef.current) {
                          drawingRef.current = false;
                          lastPtRef.current = null;
                          scheduleRecomputeFromCanvas();
                        }
                      }}
                      onMouseDown={(e) => {
                        if (spaceDown || e.button !== 0) return;
                        drawingRef.current = true;
                        lastPtRef.current = null;
                        paintInterpolated(toCanvasCoords(e));
                      }}
                      onMouseMove={(e) => {
                        if (spaceDown || panStartRef.current) return;
                        if (drawingRef.current) paintInterpolated(toCanvasCoords(e));
                      }}
                      onMouseUp={() => {
                        if (!drawingRef.current) return;
                        drawingRef.current = false;
                        lastPtRef.current = null;
                        const c = canvasRef.current;
                        const ctx = c?.getContext('2d');
                        if (c && ctx) {
                          undoStackRef.current.push(ctx.getImageData(0, 0, c.width, c.height));
                          redoStackRef.current = [];
                        }
                        scheduleRecomputeFromCanvas();
                      }}
                      className={`${fullScreen ? 'max-h-[70vh]' : 'max-h-36'} max-w-full w-auto h-auto block`}
                    />
                  )}
                </div>
                {cursorPos.visible && !beforeAfter && !spaceDown && (() => {
                  const c = canvasRef.current;
                  const rect = c?.getBoundingClientRect();
                  const scale = c && rect && c.width > 0 ? rect.width / c.width : 1;
                  const visualR = Math.max(2, brushRadius * scale);
                  return (
                    <div
                      style={{
                        position: 'absolute',
                        left: cursorPos.x - visualR,
                        top: cursorPos.y - visualR,
                        width: visualR * 2,
                        height: visualR * 2,
                        borderRadius: '9999px',
                        border: `2px solid ${tool === 'brush' ? '#38bdf8' : '#fb7185'}`,
                        pointerEvents: 'none',
                      }}
                    />
                  );
                })()}
              </div>
            </div>
          )}

          {showMask && elementType === 'seal' && (
            <div className="space-y-1.5">
              <div className="flex flex-wrap items-center gap-1.5 text-[10px]">
                <label className="text-slate-400">Seal Type:</label>
                <select
                  value={sealTypeOverride}
                  onChange={(e) => setSealTypeOverride(e.target.value)}
                  className="rounded bg-slate-800 border border-slate-700 px-1.5 py-0.5 text-[10px] text-slate-200"
                >
                  <option value="AUTO">Auto ({seg.estimated_seal_type || 'Detect'})</option>
                  <option value="INKED_SEAL">INKED_SEAL</option>
                  <option value="DRY_EMBOSSED_SEAL">DRY_EMBOSSED_SEAL</option>
                  <option value="PRINTED_SEAL">PRINTED_SEAL</option>
                  <option value="PHOTOCOPIED_SEAL">PHOTOCOPIED_SEAL</option>
                  <option value="UNKNOWN">UNKNOWN</option>
                </select>
                <select
                  value={captureType}
                  onChange={(e) => setCaptureType(e.target.value)}
                  className="rounded bg-slate-800 border border-slate-700 px-1.5 py-0.5 text-[10px] text-slate-200"
                >
                  <option value="ORIGINAL">Original</option>
                  <option value="PHOTOCOPIED">Photocopied</option>
                  <option value="SCANNED">Scanned</option>
                  <option value="MULTI_ANGLE_PHOTO">Multi-angle Photo</option>
                </select>
              </div>
              {seg.quality_warnings && seg.quality_warnings.length > 0 && (
                <div className="rounded bg-amber-950/50 border border-amber-700/60 px-2 py-1 text-[10px] text-amber-200">
                  {seg.quality_warnings.join(' ')}
                </div>
              )}
              <div className={`grid ${fullScreen ? 'grid-cols-3 gap-3' : 'grid-cols-2 gap-1.5'}`}>
                <div className="rounded bg-black/40 p-1">
                  <div className="text-[10px] text-slate-400 mb-0.5">1. Original Seal Crop</div>
                  <img src={seg.previews.original_crop_b64} alt="Original seal" className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-white rounded`} />
                </div>
                <div className="rounded bg-black/40 p-1">
                  <div className="text-[10px] text-slate-400 mb-0.5">2. Contrast-Enhanced (CLAHE)</div>
                  <img src={seg.previews.contrast_enhanced_b64 || seg.previews.original_crop_b64} alt="CLAHE" className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-black rounded`} />
                </div>
                <div className="rounded bg-black/40 p-1">
                  <div className="text-[10px] text-slate-400 mb-0.5">3. Gradient Magnitude</div>
                  <img src={seg.previews.gradient_magnitude_b64 || seg.previews.skeleton_b64} alt="Gradient" className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-black rounded`} />
                </div>
                <div className="rounded bg-black/40 p-1">
                  <div className="text-[10px] text-slate-400 mb-0.5">4. Edge Map (Canny)</div>
                  <img src={seg.previews.edge_map_b64 || seg.previews.skeleton_b64} alt="Edge map" className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-black rounded`} />
                </div>
                <div className="rounded bg-black/40 p-1">
                  <div className="text-[10px] text-slate-400 mb-0.5">5. Segmentation Mask</div>
                  <img src={seg.previews.mask_b64} alt="Mask" className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-black rounded`} />
                </div>
                <div className="rounded bg-black/40 p-1">
                  <div className="text-[10px] text-slate-400 mb-0.5">6. Isolated Visible Seal</div>
                  <img src={seg.previews.isolated_signature_b64} alt="Isolated seal" className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-white rounded`} />
                </div>
              </div>
            </div>
          )}

          {showMask && elementType === 'logo' && (
            <div className="space-y-1.5">
              <div className="flex flex-wrap items-center gap-1.5 text-[10px]">
                <label className="text-slate-400">Capture:</label>
                <select
                  value={captureType}
                  onChange={(e) => setCaptureType(e.target.value)}
                  className="rounded bg-slate-800 border border-slate-700 px-1.5 py-0.5 text-[10px] text-slate-200"
                >
                  <option value="ORIGINAL">Original</option>
                  <option value="PHOTOCOPIED">Photocopied</option>
                  <option value="SCANNED">Scanned</option>
                  <option value="MULTI_ANGLE_PHOTO">Multi-angle Photo</option>
                </select>
                {seg.stroke_features?.logo_color_mode && (
                  <span className="rounded bg-slate-800 px-1.5 py-0.5 text-slate-300">
                    {String(seg.stroke_features.logo_color_mode)}
                  </span>
                )}
              </div>
              {seg.quality_warnings && seg.quality_warnings.length > 0 && (
                <div className="rounded bg-amber-950/50 border border-amber-700/60 px-2 py-1 text-[10px] text-amber-200">
                  {seg.quality_warnings.join(' ')}
                </div>
              )}
              <div className={`grid ${fullScreen ? 'grid-cols-5 gap-2' : 'grid-cols-2 gap-1.5'}`}>
                <div className="rounded bg-black/40 p-1">
                  <div className="text-[10px] text-slate-400 mb-0.5">1. Original Logo Crop</div>
                  <img src={seg.previews.original_crop_b64} alt="Original logo" className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-white rounded`} />
                </div>
                <div className="rounded bg-black/40 p-1">
                  <div className="text-[10px] text-slate-400 mb-0.5">2. Segmentation Overlay</div>
                  <img src={seg.previews.overlay_b64 || seg.previews.original_crop_b64} alt="Overlay" className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-white rounded`} />
                </div>
                <div className="rounded bg-black/40 p-1">
                  <div className="text-[10px] text-slate-400 mb-0.5">3. Binary Mask</div>
                  <img src={seg.previews.mask_b64} alt="Mask" className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-black rounded`} />
                </div>
                <div className="rounded bg-black/40 p-1">
                  <div className="text-[10px] text-slate-400 mb-0.5">4. Isolated Logo (Color)</div>
                  <img src={seg.previews.isolated_signature_b64} alt="Isolated logo" className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-white rounded`} />
                </div>
                <div className="rounded bg-black/40 p-1">
                  <div className="text-[10px] text-slate-400 mb-0.5">5. Contour &amp; Edge</div>
                  <img src={seg.previews.contour_edge_b64 || seg.previews.skeleton_b64} alt="Contour edge" className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-black rounded`} />
                </div>
              </div>
            </div>
          )}

          {showMask && elementType !== 'seal' && elementType !== 'logo' && (
            <div className={`grid ${fullScreen ? 'grid-cols-4 gap-3' : 'grid-cols-2 gap-1.5'}`}>
              <div className="rounded bg-black/40 p-1">
                <div className="text-[10px] text-slate-400 mb-0.5">1. Overlay (G=Sig, R=Print, Y=Overlap)</div>
                <img
                  src={seg.previews.overlay_b64 || seg.previews.original_crop_b64}
                  alt="Overlay"
                  className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-white rounded`}
                />
              </div>
              <div className="rounded bg-black/40 p-1">
                <div className="text-[10px] text-slate-400 mb-0.5">2. Binary Mask</div>
                <img src={seg.previews.mask_b64} alt="Mask" className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-black rounded`} />
              </div>
              <div className="rounded bg-black/40 p-1">
                <div className="text-[10px] text-slate-400 mb-0.5">3. Isolated {elementType.charAt(0).toUpperCase() + elementType.slice(1)}</div>
                <img src={seg.previews.isolated_signature_b64} alt="Isolated" className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-white rounded`} />
              </div>
              {showSkeleton && (
                <div className="rounded bg-black/40 p-1">
                  <div className="text-[10px] text-slate-400 mb-0.5">4. Skeletonized</div>
                  <img src={seg.previews.skeleton_b64} alt="Skeleton" className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-black rounded`} />
                </div>
              )}
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-1.5">
            <div className="flex items-center gap-1 text-[10px]">
              <span className="text-slate-400">Label:</span>
              {(['UNVERIFIED', 'AUTHENTIC', 'MANIPULATED'] as const).map((lbl) => (
                <button
                  key={lbl}
                  type="button"
                  onClick={() => setManipulationLabel(lbl)}
                  className={`rounded px-1.5 py-0.5 font-semibold ${
                    manipulationLabel === lbl
                      ? lbl === 'AUTHENTIC'
                        ? 'bg-emerald-600 text-white'
                        : lbl === 'MANIPULATED'
                        ? 'bg-rose-600 text-white'
                        : 'bg-slate-600 text-white'
                      : 'bg-slate-800 text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {lbl}
                </button>
              ))}
            </div>
            <button
              type="button"
              onClick={handleSaveVerifiedMask}
              className="rounded bg-emerald-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-emerald-500"
            >
              Accept &amp; Save Mask
            </button>
          </div>
        </>
      )}
      {saveMsg && <div className="text-[11px] text-amber-300">{saveMsg}</div>}
      {savedInfo?.exists && (
        <div className="rounded border border-emerald-700/60 bg-emerald-950/40 p-2 text-[10px] text-emerald-200 space-y-1">
          <div className="flex flex-wrap items-center justify-between gap-1">
            <div className="flex flex-wrap items-center gap-1">
              <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[9px] text-slate-200">
                Quality: {String(savedInfo.record?.segmentation_quality || 'UNSCORED')}
              </span>
              <span className="rounded bg-emerald-800/80 px-1.5 py-0.5 text-[9px] font-semibold text-emerald-100">
                Mask: {String(savedInfo.record?.mask_verification_status || savedInfo.record?.verification_status || 'UNVERIFIED')}
              </span>
              <span className="rounded bg-sky-900/80 px-1.5 py-0.5 text-[9px] font-semibold text-sky-100">
                Auth: {String(savedInfo.record?.authenticity_label || savedInfo.record?.verified_manipulation_label || 'UNVERIFIED')}
              </span>
            </div>
            <div className="flex items-center gap-2">
              {elementType === 'signature' && (
                <a
                  href={`${apiBase}/annotator/v3/export_features`}
                  target="_blank"
                  rel="noreferrer"
                  className="text-sky-300 underline hover:text-sky-200"
                >
                  CSV
                </a>
              )}
              <button
                type="button"
                onClick={handleDeleteSavedRecord}
                className="rounded bg-rose-800/80 px-1.5 py-0.5 text-[9px] font-semibold text-rose-100 hover:bg-rose-700"
              >
                Delete Record
              </button>
            </div>
          </div>
          {savedInfo.mask_b64 && !seg && (
            <img src={savedInfo.mask_b64} alt="Saved mask" className="max-h-16 w-full object-contain bg-black rounded" />
          )}
          {savedInfo.record && (
            <div className="grid grid-cols-2 gap-x-2 gap-y-0.5 text-[10px] text-emerald-100/90">
              {savedInfo.record.stroke_width_mean_px !== undefined && (
                <span>Width: {savedInfo.record.stroke_width_mean_px}px</span>
              )}
              {savedInfo.record.skeleton_length_px !== undefined && (
                <span>Skeleton: {savedInfo.record.skeleton_length_px}px</span>
              )}
              {savedInfo.record.ink_density !== undefined && (
                <span>Ink: {(Number(savedInfo.record.ink_density) * 100).toFixed(1)}%</span>
              )}
              {savedInfo.record.connected_component_count !== undefined && (
                <span>Components: {savedInfo.record.connected_component_count}</span>
              )}
            </div>
          )}
          {savedInfo.mask_path && (
            <div className="truncate font-mono text-slate-300" title={savedInfo.mask_path}>
              Mask: {savedInfo.mask_path}
            </div>
          )}
          <div className="truncate font-mono text-slate-300" title={savedInfo.csv_path}>
            CSV: {savedInfo.csv_path}
          </div>
        </div>
      )}
    </div>
  );
}
