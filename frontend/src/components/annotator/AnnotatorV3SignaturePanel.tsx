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
  const [tool, setTool] = useState<'brush' | 'eraser' | 'rect_eraser' | 'click_erase'>('brush');
  const [viewMode, setViewMode] = useState<
    'bw_mask' | 'colored_overlay' | 'original' | 'enhanced_gray' | 'inverted_mask' | 'clahe' | 'gradient' | 'edge_map' | 'isolated'
  >('colored_overlay');
  const [showEnhance, setShowEnhance] = useState(false);
  const [enhBrightness, setEnhBrightness] = useState(100);
  const [enhContrast, setEnhContrast] = useState(100);
  const [enhInvert, setEnhInvert] = useState(false);
  const [showMaskOverlay, setShowMaskOverlay] = useState(true);
  const [noiseLevel, setNoiseLevel] = useState<'OFF' | 'LOW' | 'MEDIUM' | 'HIGH' | 'CUSTOM'>('OFF');
  const [noiseStrength, setNoiseStrength] = useState(25);
  const [deleteDisplayMode, setDeleteDisplayMode] = useState<'mask_only' | 'red_highlight' | 'transparent' | 'black' | 'white'>('red_highlight');
  const [showDeletedPixels, setShowDeletedPixels] = useState(true);
  const [clickEraseTol, setClickEraseTol] = useState(6);
  const [rectEraseStart, setRectEraseStart] = useState<{ x: number; y: number } | null>(null);
  const [rectEraseCur, setRectEraseCur] = useState<{ x: number; y: number } | null>(null);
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
  const deletedOverlayRef = useRef<HTMLCanvasElement | null>(null);
  const viewportRef = useRef<HTMLDivElement | null>(null);
  const drawingRef = useRef(false);
  const panStartRef = useRef<{ x: number; y: number; panX: number; panY: number } | null>(null);
  const lastPtRef = useRef<{ x: number; y: number } | null>(null);
  const undoStackRef = useRef<ImageData[]>([]);
  const redoStackRef = useRef<ImageData[]>([]);
  const preNoiseMaskRef = useRef<ImageData | null>(null);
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
    let cancelled = false;
    fetch(
      `${apiBase}/annotations/element/saved-mask?element_type=${encodeURIComponent(elementType)}&file_name=${encodeURIComponent(fileName)}&box_index=${boxIndex}`
    )
      .then((r) => (r.ok ? r.json() : null))
      .then(async (d) => {
        if (cancelled) return;
        if (d) setSavedInfo(d);
        // Automatically load saved mask (editable) or run auto-segment so panel & Full Screen are never blank
        if (d?.exists && d?.mask_b64 && selectedBox && relativePath) {
          try {
            const res = await fetch(`${apiBase}/annotations/element/recompute-from-mask`, {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({
                element_type: elementType,
                relative_path: relativePath,
                mask_png_b64: d.mask_b64,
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
              }),
            });
            if (res.ok && !cancelled) {
              setSeg(await res.json());
              return;
            }
          } catch {
            // fallback to auto-segment below
          }
        }
        if (!cancelled && selectedBox && relativePath) {
          callSegmentApi(false);
        }
      })
      .catch(() => {
        if (!cancelled && selectedBox && relativePath) callSegmentApi(false);
      });
    return () => {
      cancelled = true;
    };
  }, [
    apiBase,
    elementType,
    fileName,
    boxIndex,
    selectedBox?.rotation_angle,
    JSON.stringify(selectedBox?.polygon_points ?? []),
  ]);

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
      else if (editMode && k === 'x') setTool('rect_eraser');
      else if (editMode && k === 'w') setTool('click_erase');
      else if (editMode && (e.key === '[' || e.key === '<' || e.key === ',')) setBrushRadius((r) => Math.max(1, r - 2));
      else if (editMode && (e.key === ']' || e.key === '>' || e.key === '.')) setBrushRadius((r) => Math.min(200, r + 2));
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
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    // If we already have an active edited mask in undoStack (e.g. after toggling Full Screen), restore it directly
    if (undoStackRef.current.length > 0) {
      const latest = undoStackRef.current[undoStackRef.current.length - 1];
      canvas.width = latest.width;
      canvas.height = latest.height;
      ctx.putImageData(latest, 0, 0);
      return;
    }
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
  }, [editMode, fullScreen, seg?.previews.mask_b64]);

  // Native Ctrl+Scroll zooms ONLY the signature canvas (prevents whole-page browser zoom)
  useEffect(() => {
    const vp = viewportRef.current;
    if (!vp || !editMode) return;
    const onWheel = (e: WheelEvent) => {
      if (e.ctrlKey || e.metaKey) {
        e.preventDefault();
        e.stopPropagation();
        setMaskZoom((z) => {
          const factor = e.deltaY < 0 ? 1.18 : 1 / 1.18;
          return Math.min(10, Math.max(0.5, Number((z * factor).toFixed(2))));
        });
      }
    };
    vp.addEventListener('wheel', onWheel, { passive: false });
    return () => vp.removeEventListener('wheel', onWheel);
  }, [editMode, fullScreen]);

  // Connected-component flood-fill erase on single click
  const eraseConnectedComponentAt = (pt: { x: number; y: number }) => {
    const c = canvasRef.current;
    const ctx = c?.getContext('2d');
    if (!c || !ctx) return;
    const w = c.width;
    const h = c.height;
    const sx = Math.max(0, Math.min(w - 1, Math.round(pt.x)));
    const sy = Math.max(0, Math.min(h - 1, Math.round(pt.y)));
    const imgData = ctx.getImageData(0, 0, w, h);
    const data = imgData.data;

    // Search a tiny 5px radius around click in case user clicked right next to a thin stroke/dot
    let seedX = -1;
    let seedY = -1;
    for (let rad = 0; rad <= 5 && seedX < 0; rad++) {
      for (let dy = -rad; dy <= rad && seedX < 0; dy++) {
        for (let dx = -rad; dx <= rad && seedX < 0; dx++) {
          const nx = sx + dx;
          const ny = sy + dy;
          if (nx >= 0 && nx < w && ny >= 0 && ny < h) {
            if (data[(ny * w + nx) * 4] > 127) {
              seedX = nx;
              seedY = ny;
            }
          }
        }
      }
    }
    if (seedX < 0) return;

    const visited = new Uint8Array(w * h);
    const stack: number[] = [seedY * w + seedX];
    visited[seedY * w + seedX] = 1;
    const compPixels: number[] = [];
    let totalFg = 0;
    for (let i = 0; i < w * h; i++) {
      if (data[i * 4] > 127) totalFg++;
    }
    const maxSafeErase = Math.max(400, Math.floor(totalFg * 0.65));

    while (stack.length > 0) {
      const idx = stack.pop()!;
      compPixels.push(idx);
      if (compPixels.length > maxSafeErase) break;
      const cx = idx % w;
      const cy = (idx - cx) / w;
      for (let ny = cy - 1; ny <= cy + 1; ny++) {
        if (ny < 0 || ny >= h) continue;
        for (let nx = cx - 1; nx <= cx + 1; nx++) {
          if (nx < 0 || nx >= w) continue;
          const nIdx = ny * w + nx;
          if (!visited[nIdx] && data[nIdx * 4] > 127) {
            visited[nIdx] = 1;
            stack.push(nIdx);
          }
        }
      }
    }

    if (compPixels.length > maxSafeErase) {
      // Safety guard: component is connected to main seal/signature; perform safe local erase instead
      ctx.fillStyle = '#000000';
      ctx.beginPath();
      ctx.arc(seedX, seedY, Math.max(8, brushRadius * 1.5), 0, Math.PI * 2);
      ctx.fill();
    } else {
      for (const idx of compPixels) {
        const p4 = idx * 4;
        data[p4] = 0;
        data[p4 + 1] = 0;
        data[p4 + 2] = 0;
      }
      ctx.putImageData(imgData, 0, 0);
    }
    undoStackRef.current.push(ctx.getImageData(0, 0, w, h));
    redoStackRef.current = [];
    scheduleRecomputeFromCanvas();
  };

  // Non-destructive connected-component noise removal (always filters from preNoiseMaskRef; OFF restores it)
  const applyNoiseClean = (level: 'OFF' | 'LOW' | 'MEDIUM' | 'HIGH' | 'CUSTOM', customStrength: number) => {
    const c = canvasRef.current;
    const ctx = c?.getContext('2d');
    if (!c || !ctx) return;

    if (level === 'OFF') {
      if (preNoiseMaskRef.current) {
        ctx.putImageData(preNoiseMaskRef.current, 0, 0);
        undoStackRef.current.push(ctx.getImageData(0, 0, c.width, c.height));
        redoStackRef.current = [];
        preNoiseMaskRef.current = null;
        scheduleRecomputeFromCanvas();
      }
      return;
    }

    if (!preNoiseMaskRef.current) {
      preNoiseMaskRef.current = ctx.getImageData(0, 0, c.width, c.height);
    }
    const base = preNoiseMaskRef.current;
    const minArea =
      level === 'LOW' ? 20 : level === 'MEDIUM' ? 60 : level === 'HIGH' ? 160 : Math.max(1, Math.round(customStrength * 3.0));
    const w = base.width;
    const h = base.height;
    const imgData = new ImageData(new Uint8ClampedArray(base.data), w, h);
    const data = imgData.data;
    const visited = new Uint8Array(w * h);

    for (let i = 0; i < w * h; i++) {
      if (visited[i] || data[i * 4] <= 127) continue;
      const stack: number[] = [i];
      const comp: number[] = [];
      visited[i] = 1;
      while (stack.length > 0) {
        const idx = stack.pop()!;
        comp.push(idx);
        const cx = idx % w;
        const cy = (idx - cx) / w;
        for (let ny = cy - 1; ny <= cy + 1; ny++) {
          if (ny < 0 || ny >= h) continue;
          for (let nx = cx - 1; nx <= cx + 1; nx++) {
            if (nx < 0 || nx >= w) continue;
            const nIdx = ny * w + nx;
            if (!visited[nIdx] && data[nIdx * 4] > 127) {
              visited[nIdx] = 1;
              stack.push(nIdx);
            }
          }
        }
      }
      if (comp.length < minArea) {
        for (const p of comp) {
          const p4 = p * 4;
          data[p4] = 0;
          data[p4 + 1] = 0;
          data[p4 + 2] = 0;
        }
      }
    }
    ctx.putImageData(imgData, 0, 0);
    undoStackRef.current.push(ctx.getImageData(0, 0, w, h));
    redoStackRef.current = [];
    scheduleRecomputeFromCanvas();
  };

  // Render deleted-pixel diff overlay (initialMask - currentMask) so erased regions are visible on Original Image
  const refreshDeletedOverlay = () => {
    const c = canvasRef.current;
    const ov = deletedOverlayRef.current;
    if (!c || !ov) return;
    if (ov.width !== c.width || ov.height !== c.height) {
      ov.width = c.width;
      ov.height = c.height;
    }
    const octx = ov.getContext('2d');
    const cctx = c.getContext('2d');
    if (!octx || !cctx) return;
    octx.clearRect(0, 0, ov.width, ov.height);
    if (!showDeletedPixels || deleteDisplayMode === 'mask_only' || undoStackRef.current.length < 2) return;

    const initData = undoStackRef.current[0].data;
    const curData = cctx.getImageData(0, 0, c.width, c.height).data;
    const out = octx.createImageData(c.width, c.height);
    const od = out.data;
    const r = deleteDisplayMode === 'red_highlight' ? 244 : deleteDisplayMode === 'white' ? 255 : 0;
    const g = deleteDisplayMode === 'red_highlight' ? 63 : deleteDisplayMode === 'white' ? 255 : 0;
    const b = deleteDisplayMode === 'red_highlight' ? 94 : deleteDisplayMode === 'white' ? 255 : 0;
    const a = deleteDisplayMode === 'red_highlight' ? 150 : 220;

    for (let i = 0; i < curData.length; i += 4) {
      if (initData[i] > 127 && curData[i] <= 127) {
        od[i] = r;
        od[i + 1] = g;
        od[i + 2] = b;
        od[i + 3] = a;
      }
    }
    octx.putImageData(out, 0, 0);
  };

  useEffect(() => {
    refreshDeletedOverlay();
  }, [showDeletedPixels, deleteDisplayMode, seg?.previews.mask_b64, editMode, fullScreen]);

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
    // Instant 0ms visual feedback on deletedOverlayRef while dragging (no waiting for backend!)
    const ov = deletedOverlayRef.current;
    const octx = ov?.getContext('2d');
    if (ov && octx && showDeletedPixels && deleteDisplayMode !== 'mask_only') {
      if (ov.width !== canvas.width || ov.height !== canvas.height) {
        ov.width = canvas.width;
        ov.height = canvas.height;
      }
      octx.save();
      if (tool === 'eraser') {
        octx.globalCompositeOperation = 'source-over';
        const col =
          deleteDisplayMode === 'red_highlight'
            ? 'rgba(244, 63, 94, 0.55)'
            : deleteDisplayMode === 'white'
              ? 'rgba(255, 255, 255, 0.85)'
              : 'rgba(0, 0, 0, 0.85)';
        octx.strokeStyle = col;
        octx.fillStyle = col;
      } else {
        octx.globalCompositeOperation = 'destination-out';
        octx.strokeStyle = '#000000';
        octx.fillStyle = '#000000';
      }
      octx.lineWidth = brushRadius * 2;
      octx.lineCap = 'round';
      octx.lineJoin = 'round';
      if (lastPtRef.current) {
        octx.beginPath();
        octx.moveTo(lastPtRef.current.x, lastPtRef.current.y);
        octx.lineTo(pt.x, pt.y);
        octx.stroke();
      } else {
        octx.beginPath();
        octx.arc(pt.x, pt.y, brushRadius, 0, Math.PI * 2);
        octx.fill();
      }
      octx.restore();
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
    refreshDeletedOverlay();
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
      refreshDeletedOverlay();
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
                <button
                  type="button"
                  onClick={() => setTool('rect_eraser')}
                  title="Drag a rectangle over printed text to erase it completely (X)"
                  className={`rounded px-2 py-0.5 text-[11px] ${tool === 'rect_eraser' ? 'bg-amber-600 text-white' : 'bg-slate-800'}`}
                >
                  Select Eraser (X)
                </button>
                <button
                  type="button"
                  onClick={() => setTool('click_erase')}
                  title="Click any dot, speck, or letter to auto-remove its entire connected component (W)"
                  className={`rounded px-2 py-0.5 text-[11px] ${tool === 'click_erase' ? 'bg-fuchsia-600 text-white' : 'bg-slate-800'}`}
                >
                  Click Erase (W)
                </button>
                <span className="text-[10px] text-slate-400">R:{brushRadius}px</span>
                <input
                  type="range"
                  min={1}
                  max={200}
                  value={brushRadius}
                  onChange={(e) => setBrushRadius(Number(e.target.value))}
                  className="w-16 accent-sky-500"
                />
                <input
                  type="range"
                  min={0}
                  max={1}
                  step={0.05}
                  value={maskOpacity}
                  onChange={(e) => setMaskOpacity(Number(e.target.value))}
                  className="w-14 accent-sky-500"
                  title={`Overlay Opacity: ${Math.round(maskOpacity * 100)}%`}
                />
                <button
                  type="button"
                  onClick={() => setShowMaskOverlay((v) => !v)}
                  title="Show or hide the mask overlay (editing tools remain active even when hidden)"
                  className={`rounded px-1.5 py-0.5 text-[10px] ${showMaskOverlay ? 'bg-emerald-700 text-white' : 'bg-slate-800 text-slate-300'}`}
                >
                  {showMaskOverlay ? 'Hide Mask' : 'Show Mask'}
                </button>
                <select
                  value={viewMode}
                  onChange={(e) => {
                    const next = e.target.value as typeof viewMode;
                    setViewMode(next);
                    if (next === 'original') {
                      setShowMaskOverlay(false);
                    } else {
                      setShowMaskOverlay(true);
                    }
                  }}
                  title="Switch background view mode without losing mask edits"
                  className="rounded bg-slate-800 border border-slate-700 px-1.5 py-0.5 text-[10px] text-sky-200"
                >
                  <option value="colored_overlay">Colored Overlay</option>
                  <option value="bw_mask">B&amp;W Mask</option>
                  <option value="inverted_mask">Inverted Mask</option>
                  <option value="original">Original Image</option>
                  <option value="enhanced_gray">Enhanced Grayscale</option>
                  <option value="clahe">CLAHE Enhanced</option>
                  <option value="gradient">Gradient Magnitude</option>
                  <option value="edge_map">Edge Map</option>
                  <option value="isolated">Isolated Element</option>
                </select>
                <select
                  value={noiseLevel}
                  onChange={(e) => {
                    const lv = e.target.value as typeof noiseLevel;
                    setNoiseLevel(lv);
                    if (lv !== 'CUSTOM') applyNoiseClean(lv, noiseStrength);
                  }}
                  title="Auto Clean Noise level (connected-component area filter with Undo/Redo)"
                  className="rounded bg-slate-800 border border-slate-700 px-1.5 py-0.5 text-[10px] text-amber-200"
                >
                  <option value="OFF">Noise: OFF</option>
                  <option value="LOW">Noise: LOW</option>
                  <option value="MEDIUM">Noise: MED</option>
                  <option value="HIGH">Noise: HIGH</option>
                  <option value="CUSTOM">Noise: CUSTOM</option>
                </select>
                {noiseLevel === 'CUSTOM' && (
                  <span className="flex items-center gap-1 text-[10px] text-amber-200">
                    <input
                      type="range"
                      min={0}
                      max={100}
                      value={noiseStrength}
                      onChange={(e) => setNoiseStrength(Number(e.target.value))}
                      className="w-14 accent-amber-400"
                    />
                    <button
                      type="button"
                      onClick={() => applyNoiseClean('CUSTOM', noiseStrength)}
                      className="rounded bg-amber-700 hover:bg-amber-600 px-1.5 py-0.5 text-white"
                    >
                      Apply ({noiseStrength})
                    </button>
                  </span>
                )}
                <button
                  type="button"
                  onClick={() => setShowDeletedPixels((v) => !v)}
                  title="Highlight pixels erased from the initial mask"
                  className={`rounded px-1.5 py-0.5 text-[10px] ${showDeletedPixels ? 'bg-rose-700 text-white' : 'bg-slate-800 text-slate-300'}`}
                >
                  {showDeletedPixels ? 'Deleted: ON' : 'Deleted: OFF'}
                </button>
                <select
                  value={deleteDisplayMode}
                  onChange={(e) => setDeleteDisplayMode(e.target.value as typeof deleteDisplayMode)}
                  title="Delete Display Mode (visualization only; original image is never modified)"
                  className="rounded bg-slate-800 border border-slate-700 px-1.5 py-0.5 text-[10px] text-slate-200"
                >
                  <option value="red_highlight">Del: Red Highlight</option>
                  <option value="transparent">Del: Transparent</option>
                  <option value="black">Del: Black</option>
                  <option value="white">Del: White</option>
                  <option value="mask_only">Del: Hidden</option>
                </select>
                <button
                  type="button"
                  onClick={() => setShowEnhance((v) => !v)}
                  className={`rounded px-1.5 py-0.5 text-[10px] ${showEnhance ? 'bg-indigo-600 text-white' : 'bg-slate-800 text-slate-200'}`}
                >
                  Enhance
                </button>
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
              {showEnhance && (
                <div className="flex flex-wrap items-center gap-2 rounded bg-slate-900/90 border border-slate-800 px-2 py-1 text-[10px] text-slate-300">
                  <label className="flex items-center gap-1">
                    Bright:{enhBrightness}%
                    <input type="range" min={50} max={200} value={enhBrightness} onChange={(e) => setEnhBrightness(Number(e.target.value))} className="w-16 accent-indigo-400" />
                  </label>
                  <label className="flex items-center gap-1">
                    Contrast:{enhContrast}%
                    <input type="range" min={50} max={300} value={enhContrast} onChange={(e) => setEnhContrast(Number(e.target.value))} className="w-16 accent-indigo-400" />
                  </label>
                  <label className="flex items-center gap-1 cursor-pointer">
                    <input type="checkbox" checked={enhInvert} onChange={(e) => setEnhInvert(e.target.checked)} className="accent-indigo-400" />
                    Invert
                  </label>
                  <button
                    type="button"
                    onClick={() => {
                      setEnhBrightness(105);
                      setEnhContrast(195);
                      setEnhInvert(false);
                      setViewMode('clahe');
                    }}
                    className="rounded bg-indigo-700 hover:bg-indigo-600 px-1.5 py-0.5 text-white"
                  >
                    Auto Enhance
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setEnhBrightness(100);
                      setEnhContrast(100);
                      setEnhInvert(false);
                    }}
                    className="rounded bg-slate-800 hover:bg-slate-700 px-1.5 py-0.5"
                  >
                    Reset
                  </button>
                </div>
              )}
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
                    <div
                      className="relative inline-block leading-none"
                      style={
                        deleteDisplayMode === 'transparent'
                          ? {
                              backgroundImage:
                                'linear-gradient(45deg, #334155 25%, transparent 25%), linear-gradient(-45deg, #334155 25%, transparent 25%), linear-gradient(45deg, transparent 75%, #334155 75%), linear-gradient(-45deg, transparent 75%, #334155 75%)',
                              backgroundSize: '12px 12px',
                              backgroundPosition: '0 0, 0 6px, 6px -6px, -6px 0px',
                              backgroundColor: '#1e293b',
                            }
                          : deleteDisplayMode === 'white'
                            ? { backgroundColor: '#ffffff' }
                            : deleteDisplayMode === 'black'
                              ? { backgroundColor: '#000000' }
                              : undefined
                      }
                    >
                    {viewMode !== 'bw_mask' && viewMode !== 'inverted_mask' && (() => {
                      const bgSrc =
                        viewMode === 'clahe'
                          ? seg.previews.contrast_enhanced_b64 || seg.previews.original_crop_b64
                          : viewMode === 'gradient'
                            ? seg.previews.gradient_magnitude_b64 || seg.previews.original_crop_b64
                            : viewMode === 'edge_map'
                              ? seg.previews.edge_map_b64 || seg.previews.skeleton_b64 || seg.previews.original_crop_b64
                              : viewMode === 'isolated'
                                ? seg.previews.isolated_signature_b64 || seg.previews.original_crop_b64
                                : seg.previews.original_crop_b64;
                      const cssFilter =
                        viewMode === 'original'
                          ? undefined
                          : [
                              `brightness(${enhBrightness}%)`,
                              `contrast(${enhContrast}%)`,
                              viewMode === 'enhanced_gray' ? 'grayscale(100%)' : '',
                              enhInvert ? 'invert(100%)' : '',
                            ]
                              .filter(Boolean)
                              .join(' ');
                      return (
                        <img
                          src={bgSrc}
                          alt="Background reference"
                          style={cssFilter ? { filter: cssFilter } : undefined}
                          className="absolute inset-0 w-full h-full object-fill pointer-events-none select-none"
                        />
                      );
                    })()}
                    <canvas
                      ref={canvasRef}
                      style={{
                        opacity:
                          viewMode === 'bw_mask' || viewMode === 'inverted_mask'
                            ? 1
                            : showMaskOverlay
                              ? maskOpacity
                              : 0,
                        mixBlendMode: viewMode === 'bw_mask' || viewMode === 'inverted_mask' ? 'normal' : 'screen',
                        filter:
                          viewMode === 'inverted_mask'
                            ? 'invert(100%)'
                            : viewMode === 'colored_overlay'
                              ? 'sepia(100%) saturate(400%) hue-rotate(80deg)'
                              : undefined,
                        cursor: spaceDown
                          ? isPanning
                            ? 'grabbing'
                            : 'grab'
                          : tool === 'rect_eraser' || tool === 'click_erase'
                            ? 'crosshair'
                            : 'none',
                      }}
                      onMouseLeave={() => {
                        if (drawingRef.current) {
                          drawingRef.current = false;
                          lastPtRef.current = null;
                          scheduleRecomputeFromCanvas();
                        }
                      }}
                      onMouseDown={(e) => {
                        if (spaceDown || e.button !== 0) return;
                        const pt = toCanvasCoords(e);
                        if (tool === 'click_erase') {
                          eraseConnectedComponentAt(pt);
                          return;
                        }
                        if (tool === 'rect_eraser') {
                          setRectEraseStart(pt);
                          setRectEraseCur(pt);
                          return;
                        }
                        drawingRef.current = true;
                        lastPtRef.current = null;
                        paintInterpolated(pt);
                      }}
                      onMouseMove={(e) => {
                        if (spaceDown || panStartRef.current) return;
                        if (tool === 'rect_eraser' && rectEraseStart) {
                          setRectEraseCur(toCanvasCoords(e));
                          return;
                        }
                        if (drawingRef.current) paintInterpolated(toCanvasCoords(e));
                      }}
                      onMouseUp={() => {
                        if (tool === 'rect_eraser' && rectEraseStart && rectEraseCur) {
                          const c = canvasRef.current;
                          const ctx = c?.getContext('2d');
                          if (c && ctx) {
                            const rx = Math.min(rectEraseStart.x, rectEraseCur.x);
                            const ry = Math.min(rectEraseStart.y, rectEraseCur.y);
                            const rw = Math.abs(rectEraseCur.x - rectEraseStart.x);
                            const rh = Math.abs(rectEraseCur.y - rectEraseStart.y);
                            if (rw >= 2 && rh >= 2) {
                              ctx.fillStyle = '#000000';
                              ctx.fillRect(rx, ry, rw, rh);
                              undoStackRef.current.push(ctx.getImageData(0, 0, c.width, c.height));
                              redoStackRef.current = [];
                              scheduleRecomputeFromCanvas();
                            }
                          }
                          setRectEraseStart(null);
                          setRectEraseCur(null);
                          return;
                        }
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
                      className={`${fullScreen ? 'max-h-[66vh]' : 'max-h-48'} max-w-full w-auto h-auto block`}
                    />
                    <canvas
                      ref={deletedOverlayRef}
                      className="absolute inset-0 w-full h-full pointer-events-none select-none"
                    />
                    {tool === 'rect_eraser' && rectEraseStart && rectEraseCur && canvasRef.current && (() => {
                      const c = canvasRef.current!;
                      const leftPct = (Math.min(rectEraseStart.x, rectEraseCur.x) / Math.max(1, c.width)) * 100;
                      const topPct = (Math.min(rectEraseStart.y, rectEraseCur.y) / Math.max(1, c.height)) * 100;
                      const wPct = (Math.abs(rectEraseCur.x - rectEraseStart.x) / Math.max(1, c.width)) * 100;
                      const hPct = (Math.abs(rectEraseCur.y - rectEraseStart.y) / Math.max(1, c.height)) * 100;
                      return (
                        <div
                          style={{
                            position: 'absolute',
                            left: `${leftPct}%`,
                            top: `${topPct}%`,
                            width: `${wPct}%`,
                            height: `${hPct}%`,
                            border: '2px dashed #f43f5e',
                            backgroundColor: 'rgba(244, 63, 94, 0.25)',
                            pointerEvents: 'none',
                          }}
                        />
                      );
                    })()}
                    </div>
                  )}
                </div>
                {cursorPos.visible && !beforeAfter && !spaceDown && tool !== 'rect_eraser' && (() => {
                  const c = canvasRef.current;
                  const rect = c?.getBoundingClientRect();
                  const scale = c && rect && c.width > 0 ? rect.width / c.width : 1;
                  const visualR = tool === 'click_erase' ? 10 : Math.max(3, brushRadius * scale);
                  const innerColor =
                    tool === 'brush' ? '#38bdf8' : tool === 'click_erase' ? '#e879f9' : '#fb7185';
                  return (
                    <div
                      style={{
                        position: 'absolute',
                        left: cursorPos.x - visualR,
                        top: cursorPos.y - visualR,
                        width: visualR * 2,
                        height: visualR * 2,
                        borderRadius: '9999px',
                        border: `2px solid ${innerColor}`,
                        boxShadow: '0 0 0 1.5px rgba(255,255,255,0.9), inset 0 0 0 1px rgba(0,0,0,0.8)',
                        pointerEvents: 'none',
                        zIndex: 30,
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
                <div onClick={() => { setViewMode('original'); setShowMaskOverlay(false); setEditMode(true); }} className="rounded bg-black/40 p-1 cursor-pointer hover:ring-1 hover:ring-sky-500" title="Click to edit over Original Seal Crop">
                  <div className="text-[10px] text-slate-400 mb-0.5">1. Original Seal Crop</div>
                  <img src={seg.previews.original_crop_b64} alt="Original seal" className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-white rounded`} />
                </div>
                <div onClick={() => { setViewMode('clahe'); setShowMaskOverlay(false); setEditMode(true); }} className="rounded bg-black/40 p-1 cursor-pointer hover:ring-1 hover:ring-sky-500" title="Click to edit over CLAHE Enhanced">
                  <div className="text-[10px] text-slate-400 mb-0.5">2. Contrast-Enhanced (CLAHE)</div>
                  <img src={seg.previews.contrast_enhanced_b64 || seg.previews.original_crop_b64} alt="CLAHE" className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-black rounded`} />
                </div>
                <div onClick={() => { setViewMode('gradient'); setShowMaskOverlay(false); setEditMode(true); }} className="rounded bg-black/40 p-1 cursor-pointer hover:ring-1 hover:ring-sky-500" title="Click to edit over Gradient Magnitude">
                  <div className="text-[10px] text-slate-400 mb-0.5">3. Gradient Magnitude</div>
                  <img src={seg.previews.gradient_magnitude_b64 || seg.previews.skeleton_b64} alt="Gradient" className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-black rounded`} />
                </div>
                <div onClick={() => { setViewMode('edge_map'); setShowMaskOverlay(false); setEditMode(true); }} className="rounded bg-black/40 p-1 cursor-pointer hover:ring-1 hover:ring-sky-500" title="Click to edit over Edge Map">
                  <div className="text-[10px] text-slate-400 mb-0.5">4. Edge Map (Canny)</div>
                  <img src={seg.previews.edge_map_b64 || seg.previews.skeleton_b64} alt="Edge map" className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-black rounded`} />
                </div>
                <div onClick={() => { setViewMode('bw_mask'); setShowMaskOverlay(true); setEditMode(true); }} className="rounded bg-black/40 p-1 cursor-pointer hover:ring-1 hover:ring-sky-500" title="Click to edit B&W Segmentation Mask">
                  <div className="text-[10px] text-slate-400 mb-0.5">5. Segmentation Mask</div>
                  <img src={seg.previews.mask_b64} alt="Mask" className={`${fullScreen ? 'max-h-44' : 'max-h-20'} w-full object-contain bg-black rounded`} />
                </div>
                <div onClick={() => { setViewMode('isolated'); setShowMaskOverlay(false); setEditMode(true); }} className="rounded bg-black/40 p-1 cursor-pointer hover:ring-1 hover:ring-sky-500" title="Click to edit over Isolated Seal">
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
