'use client';

import { API_BASE_URL } from '@/lib/api';
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { toast } from 'sonner';
import { PolygonCropPreviewPanel, SplitLinePreview } from '@/components/annotator/PolygonCropPreviewPanel';
import { AnnotatorV3SignaturePanel } from '@/components/annotator/AnnotatorV3SignaturePanel';
import { FullDocumentReviewWorkspace } from '@/components/annotator/FullDocumentReviewWorkspace';
import { CorrectionQueuePanel, QueueItem } from '@/components/annotator/CorrectionQueuePanel';
import { AutoFitPanel, AutoFitPreviewItem } from '@/components/annotator/AutoFitPanel';

interface BoxItem {
  x: number;
  y: number;
  w: number;
  h: number;
  label: string;
  box_type: string;
  text: string;
  notes?: string;
  image_width?: number;
  image_height?: number;
  polygon_points?: [number, number][];
  rotation_angle?: number;
  overlap_flagged?: boolean;
}

interface ImageItem {
  file_name: string;
  relative_path: string;
  category: string;
  mode: string;
  is_annotated: boolean;
  box_count: number;
  image_quality_label?: string;
  authenticity_label?: string;
  verification_status?: string;
}

type ImageQualityLabel = '' | 'CLEAR' | 'BLURRED' | 'LOW_RESOLUTION';
type AuthenticityLabel =
  | ''
  | 'AUTHENTIC'
  | 'COUNTERFEIT'
  | 'SYNTHETIC_AUTHENTIC'
  | 'SYNTHETIC_MANIPULATED'
  | 'UNVERIFIED'
  | 'NEEDS_VERIFICATION';
type VerificationStatus = 'UNVERIFIED' | 'NEEDS_VERIFICATION' | 'VERIFIED' | 'PENDING';

const IMAGE_QUALITY_OPTIONS: { value: Exclude<ImageQualityLabel, ''>; label: string }[] = [
  { value: 'CLEAR', label: 'CLEAR' },
  { value: 'BLURRED', label: 'BLURRED' },
  { value: 'LOW_RESOLUTION', label: 'LOW_RES' },
];

const AUTHENTICITY_OPTIONS: Exclude<AuthenticityLabel, ''>[] = [
  'AUTHENTIC',
  'COUNTERFEIT',
  'SYNTHETIC_AUTHENTIC',
  'SYNTHETIC_MANIPULATED',
  'UNVERIFIED',
  'NEEDS_VERIFICATION',
];

const VERIFICATION_STATUS_OPTIONS: VerificationStatus[] = [
  'UNVERIFIED',
  'NEEDS_VERIFICATION',
  'VERIFIED',
  'PENDING',
];

interface CounterpartInfo {
  has_counterpart: boolean;
  direction?: 'scan' | 'physical';
  counterpart_name?: string;
  counterpart_rel_path?: string;
  source_dimensions?: { width: number; height: number };
  target_dimensions?: { width: number; height: number };
}

interface BatchSummary {
  category: string;
  direction: string;
  total_source_files: number;
  annotated_source_files: number;
  total_source_boxes: number;
  matched_counterparts: number;
  transferable_files_count: number;
  already_annotated_targets: number;
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || API_BASE_URL;
const MAX_HISTORY = 50;

const NON_RECOGNITION_BOX_TYPES = new Set([
  'SIGNATURE',
  'SEAL',
  'STAMP',
  'STAMP_OR_SEAL',
  'LOGO',
  'THUMBMARK',
  'CHECKMARK_OR_CHECKBOX',
]);

function hasMultilineTranscription(text: string | undefined, boxType?: string): boolean {
  if (!text) return false;
  const bt = (boxType || 'FORM_SECTION').toUpperCase();
  if (NON_RECOGNITION_BOX_TYPES.has(bt)) return false;
  return /(\\r\\n|\\n|\\r|\r\n|\n|\r)/.test(text);
}

const CLASS_COLORS = [
  '#22c55e', '#3b82f6', '#f59e0b', '#ec4899', '#8b5cf6', '#06b6d4', '#ef4444', '#84cc16',
];

function getClassColor(label: string): string {
  let hash = 0;
  for (let i = 0; i < label.length; i++) {
    hash = label.charCodeAt(i) + ((hash << 5) - hash);
  }
  return CLASS_COLORS[Math.abs(hash) % CLASS_COLORS.length];
}

type HandleDir = 'nw' | 'n' | 'ne' | 'e' | 'se' | 's' | 'sw' | 'w';

export default function DocumentAnnotatorPage() {
  const [images, setImages] = useState<ImageItem[]>([]);
  const [serverCategories, setServerCategories] = useState<string[]>([]);
  const [labels, setLabels] = useState<string[]>([]);
  const [boxTypes, setBoxTypes] = useState<{ id: string; label: string }[]>([]);
  const [categoryFilter, setCategoryFilter] = useState('All');
  const [statusFilter, setStatusFilter] = useState<'all' | 'annotated' | 'unannotated'>('all');
  const [selectedImage, setSelectedImage] = useState<ImageItem | null>(null);
  const [imgDims, setImgDims] = useState<{ w: number; h: number }>({ w: 0, h: 0 });
  const [boxes, setBoxes] = useState<BoxItem[]>([]);
  const [selectedIndices, setSelectedIndices] = useState<number[]>([]);
  const [isDirty, setIsDirty] = useState(false);

  // Image-level Quality & Authenticity Ground-Truth state
  const [imageQualityLabel, setImageQualityLabel] = useState<ImageQualityLabel>('');
  const [authenticityLabel, setAuthenticityLabel] = useState<AuthenticityLabel>('');
  const [verificationStatus, setVerificationStatus] = useState<VerificationStatus>('UNVERIFIED');
  const [metaNotes, setMetaNotes] = useState<string>('');
  const [metaTimestamp, setMetaTimestamp] = useState<string>('');
  const [metaDirty, setMetaDirty] = useState<boolean>(false);
  const [isSavingMeta, setIsSavingMeta] = useState<boolean>(false);
  const [queueRefreshToken, setQueueRefreshToken] = useState<number>(0);
  const [autoAdvanceQueue, setAutoAdvanceQueue] = useState<boolean>(true);
  const queueItemsRef = useRef<QueueItem[]>([]);
  const pendingQueueBoxRef = useRef<number | null>(null);

  const handleSelectQueueItem = useCallback((item: QueueItem) => {
    const match = images.find(
      (im) =>
        im.relative_path.toLowerCase() === item.relative_path.toLowerCase() ||
        im.file_name.toLowerCase() === item.source_document.toLowerCase()
    );
    if (match) {
      if (selectedImage?.file_name.toLowerCase() === match.file_name.toLowerCase()) {
        setSelectedIndices([item.box_index]);
      } else {
        pendingQueueBoxRef.current = item.box_index;
        setSelectedImage(match);
      }
    } else {
      pendingQueueBoxRef.current = item.box_index;
      setSelectedImage({
        file_name: item.source_document,
        relative_path: item.relative_path,
        category: '',
        mode: '',
        is_annotated: true,
        box_count: 1,
      });
    }
  }, [images, selectedImage]);

  useEffect(() => {
    if (pendingQueueBoxRef.current !== null && boxes.length > pendingQueueBoxRef.current) {
      const targetIdx = pendingQueueBoxRef.current;
      pendingQueueBoxRef.current = null;
      setSelectedIndices([targetIdx]);
    }
  }, [boxes]);
  const importMetaInputRef = useRef<HTMLInputElement | null>(null);

  const [activeLabel, setActiveLabel] = useState('patient_name');
  const [activeBoxType, setActiveBoxType] = useState('FORM_SECTION');
  const [classSearch, setClassSearch] = useState('');
  const [newClassInput, setNewClassInput] = useState('');
  const [newBoxTypeInput, setNewBoxTypeInput] = useState('');

  const [mode, setMode] = useState<'draw' | 'drag'>('draw');
  const [showBoxes, setShowBoxes] = useState(true);
  const [showLabels, setShowLabels] = useState(true);
  const [toolbarCollapsed, setToolbarCollapsed] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [exportCsv, setExportCsv] = useState(true);
  const [exportOcr, setExportOcr] = useState(true);
  const [exportImg, setExportImg] = useState(true);
  const [autoOcr, setAutoOcr] = useState(true);
  const [isOcrLoading, setIsOcrLoading] = useState(false);
  const [isSplittingLines, setIsSplittingLines] = useState(false);
  const [splitLinePreviews, setSplitLinePreviews] = useState<SplitLinePreview[]>([]);
  const [reviewMode, setReviewMode] = useState(false);
  const [reviewPanelWidth, setReviewPanelWidth] = useState(520);
  const [docRevision, setDocRevision] = useState<string>('');
  const [saveState, setSaveState] = useState<'saved' | 'saving' | 'unsaved' | 'conflict' | 'failed'>('saved');
  const [maskRefreshKey, setMaskRefreshKey] = useState(0);
  const [pendingNavAction, setPendingNavAction] = useState<(() => void) | null>(null);

  const [zoom, setZoom] = useState(1);
  const [spaceHeld, setSpaceHeld] = useState(false);
  const [canvasCursor, setCanvasCursor] = useState('crosshair');
  const [statusMsg, setStatusMsg] = useState('Ready');
  const [history, setHistory] = useState<BoxItem[][]>([]);
  const [redoStack, setRedoStack] = useState<BoxItem[][]>([]);
  const [clipboard, setClipboard] = useState<{ boxes: BoxItem[]; srcW: number; srcH: number } | null>(null);

  // Counterpart sync state
  const [counterpart, setCounterpart] = useState<CounterpartInfo>({ has_counterpart: false });
  const [showBatchModal, setShowBatchModal] = useState(false);
  const [batchCategory, setBatchCategory] = useState('certificate_of_indigency');
  const [batchDirection, setBatchDirection] = useState<'physical_to_scan' | 'scan_to_physical'>('physical_to_scan');
  const [batchOverwrite, setBatchOverwrite] = useState(false);
  const [batchExportImg, setBatchExportImg] = useState(true);
  const [batchSummary, setBatchSummary] = useState<BatchSummary | null>(null);

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const imgRef = useRef<HTMLImageElement | null>(null);
  const mainRef = useRef<HTMLElement | null>(null);

  // Interaction refs
  const spaceHeldRef = useRef(false);
  const panStartRef = useRef<{ x: number; y: number; scrollLeft: number; scrollTop: number } | null>(null);
  const drawStartRef = useRef<{ x: number; y: number } | null>(null);
  const drawPreviewRef = useRef<{ startX: number; startY: number; curX: number; curY: number } | null>(null);
  const dragMoveRef = useRef<{ startX: number; startY: number; origBoxes: BoxItem[]; indices: number[] } | null>(null);
  const resizeRef = useRef<{ idx: number; dir: HandleDir; orig: BoxItem; startX: number; startY: number } | null>(null);
  const marqueeRef = useRef<{ startX: number; startY: number; curX: number; curY: number } | null>(null);

  const primaryIdx = selectedIndices.length > 0 ? selectedIndices[selectedIndices.length - 1] : null;
  const selectedBox = primaryIdx !== null ? boxes[primaryIdx] ?? null : null;

  // Auto-Fit YOLO Bounding Box (OpenCV) state
  const [autoFitPadding, setAutoFitPadding] = useState<number>(2);
  const [autoFitSnapEdges, setAutoFitSnapEdges] = useState<boolean>(true);
  const [isAutoFitting, setIsAutoFitting] = useState<boolean>(false);
  const [autoFitPreviews, setAutoFitPreviews] = useState<AutoFitPreviewItem[]>([]);
  const [preAutoFitSnapshot, setPreAutoFitSnapshot] = useState<BoxItem[] | null>(null);
  const [magnifierEnabled, setMagnifierEnabled] = useState<boolean>(false);
  const [magnifierZoom, setMagnifierZoom] = useState<number>(4);
  const [magnifierPos, setMagnifierPos] = useState<{ x: number; y: number } | null>(null);

  useEffect(() => {
    setAutoFitPreviews([]);
    setPreAutoFitSnapshot(null);
  }, [selectedImage?.relative_path]);

  useEffect(() => {
    if (magnifierEnabled && selectedBox) {
      setMagnifierPos({ x: selectedBox.x + selectedBox.w / 2, y: selectedBox.y + selectedBox.h / 2 });
    }
  }, [magnifierEnabled, primaryIdx]);

  const handleAutoFitSelected = useCallback(async () => {
    if (!selectedImage || primaryIdx === null || !boxes[primaryIdx]) {
      toast.info('Select a bounding box first (Alt+F).');
      return;
    }
    setIsAutoFitting(true);
    try {
      const res = await fetch(`${API_BASE}/annotator/autofit_box`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          relative_path: selectedImage.relative_path,
          box: boxes[primaryIdx],
          padding_px: autoFitPadding,
          snap_edges: autoFitSnapEdges,
        }),
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      const item: AutoFitPreviewItem = { ...data, index: primaryIdx };
      setAutoFitPreviews([item]);
      if (item.status === 'manual_review') {
        toast.warning(item.warning || 'Ambiguous boundaries — retained original box for manual review.');
      } else if (!item.retained_original) {
        if (!preAutoFitSnapshot) {
          setPreAutoFitSnapshot(boxes.map((b) => ({ ...b })));
        }
        const updated = boxes.map((b, i) =>
          i === primaryIdx
            ? {
                ...b,
                x: item.refined_box.x,
                y: item.refined_box.y,
                w: item.refined_box.w,
                h: item.refined_box.h,
              }
            : b
        );
        setHistory((h) => [...h.slice(-(MAX_HISTORY - 1)), boxes]);
        setRedoStack([]);
        setBoxes(updated);
        setIsDirty(true);
        setSaveState('unsaved');
        setStatusMsg(`Auto-Fit applied to #${primaryIdx + 1} (Ctrl+Z to undo, Save to persist).`);
        toast.success(`Auto-Fit applied to #${primaryIdx + 1}. Press Ctrl+Z to undo or Save to confirm.`);
      } else {
        toast.info(`Box #${primaryIdx + 1} is already tightly fitted.`);
      }
    } catch (err) {
      toast.error(`Auto-Fit failed: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setIsAutoFitting(false);
    }
  }, [selectedImage, primaryIdx, boxes, autoFitPadding, autoFitSnapEdges, preAutoFitSnapshot]);

  const handleAutoFitAll = useCallback(async () => {
    if (!selectedImage || boxes.length === 0) {
      toast.info('No bounding boxes to auto-fit.');
      return;
    }
    setIsAutoFitting(true);
    try {
      const res = await fetch(`${API_BASE}/annotator/autofit_all_boxes`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          relative_path: selectedImage.relative_path,
          boxes,
          padding_px: autoFitPadding,
          snap_edges: autoFitSnapEdges,
        }),
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      const results: AutoFitPreviewItem[] = data.results || [];
      setAutoFitPreviews(results);
      const refinedCount = data.refined_count ?? 0;
      if (refinedCount > 0) {
        if (!preAutoFitSnapshot) {
          setPreAutoFitSnapshot(boxes.map((b) => ({ ...b })));
        }
        const previewByIdx = new Map(results.map((p) => [p.index, p]));
        const updated = boxes.map((b, i) => {
          const p = previewByIdx.get(i);
          if (!p || p.retained_original) return b;
          return {
            ...b,
            x: p.refined_box.x,
            y: p.refined_box.y,
            w: p.refined_box.w,
            h: p.refined_box.h,
          };
        });
        setHistory((h) => [...h.slice(-(MAX_HISTORY - 1)), boxes]);
        setRedoStack([]);
        setBoxes(updated);
        setIsDirty(true);
        setSaveState('unsaved');
        setStatusMsg(`Fit All applied (${refinedCount} refined, ${data.manual_review_count ?? 0} manual review).`);
        toast.success(
          `Fit All applied: ${refinedCount} refined, ${data.manual_review_count ?? 0} manual review. Save to confirm.`
        );
      } else {
        toast.info(`No boxes changed (${data.manual_review_count ?? 0} manual review).`);
      }
    } catch (err) {
      toast.error(`Fit All failed: ${err instanceof Error ? err.message : String(err)}`);
    } finally {
      setIsAutoFitting(false);
    }
  }, [selectedImage, boxes, autoFitPadding, autoFitSnapEdges, preAutoFitSnapshot]);

  const handleApplyAutoFit = useCallback(() => {
    if (autoFitPreviews.length === 0) return;
    if (!preAutoFitSnapshot) {
      setPreAutoFitSnapshot(boxes.map((b) => ({ ...b })));
    }
    const previewByIdx = new Map(autoFitPreviews.map((p) => [p.index, p]));
    const updated = boxes.map((b, i) => {
      const p = previewByIdx.get(i);
      if (!p || p.retained_original) return b;
      return {
        ...b,
        x: p.refined_box.x,
        y: p.refined_box.y,
        w: p.refined_box.w,
        h: p.refined_box.h,
      };
    });
    setHistory((h) => [...h.slice(-(MAX_HISTORY - 1)), boxes]);
    setRedoStack([]);
    setBoxes(updated);
    setIsDirty(true);
    setSaveState('unsaved');
    setAutoFitPreviews([]);
    setStatusMsg('Applied Auto-Fit bounding box refinement (Ctrl+Z to undo, Save to persist).');
    toast.success('Refined bounding box(es) applied. Remember to Save when ready.');
  }, [autoFitPreviews, boxes, preAutoFitSnapshot]);

  const handleDiscardAutoFit = useCallback(() => {
    setAutoFitPreviews([]);
    setStatusMsg('Auto-Fit preview discarded.');
  }, []);

  const handleResetPreAutoFit = useCallback(() => {
    if (!preAutoFitSnapshot) return;
    setHistory((h) => [...h.slice(-(MAX_HISTORY - 1)), boxes]);
    setRedoStack([]);
    setBoxes(preAutoFitSnapshot.map((b) => ({ ...b })));
    setIsDirty(true);
    setSaveState('unsaved');
    setAutoFitPreviews([]);
    setPreAutoFitSnapshot(null);
    setStatusMsg('Reset bounding boxes to pre-Auto-Fit coordinates.');
    toast.info('Bounding boxes reset to pre-Auto-Fit state.');
  }, [preAutoFitSnapshot, boxes]);

  const uploadInputRef = useRef<HTMLInputElement | null>(null);
  const [isUploadingImage, setIsUploadingImage] = useState(false);

  const handleUploadImage = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const targetCategory = categoryFilter !== 'All' ? categoryFilter : 'authentic/certificate_of_indigency';
    const formData = new FormData();
    formData.append('file', file);
    formData.append('category', targetCategory);

    setIsUploadingImage(true);
    setStatusMsg(`Uploading ${file.name} to ${targetCategory}...`);
    const toastId = toast.loading(`Uploading ${file.name}...`);

    try {
      const res = await fetch(`${API_BASE}/annotator/upload`, {
        method: 'POST',
        body: formData,
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || 'Upload failed');
      }
      toast.success(data.message || 'Image uploaded successfully!', { id: toastId });
      setStatusMsg(`Uploaded ${file.name}`);
      // Immediately refresh categories and images
      refreshImages();
      // Auto-select uploaded image
      if (data.file_name) {
        fetch(`${API_BASE}/annotator/images`)
          .then((r) => r.json())
          .then((imgData) => {
            const found = (imgData.images || []).find((im: ImageItem) => im.file_name === data.file_name);
            if (found) setSelectedImage(found);
          });
      }
    } catch (err: any) {
      toast.error(err.message || 'Failed to upload image.', { id: toastId });
      setStatusMsg('Upload failed');
    } finally {
      setIsUploadingImage(false);
      if (uploadInputRef.current) uploadInputRef.current.value = '';
    }
  };

  const refreshImages = useCallback(() => {
    fetch(`${API_BASE}/annotator/images`)
      .then((r) => r.json())
      .then((imgData) => {
        const imgs: ImageItem[] = imgData.images || [];
        setImages(imgs);
        if (Array.isArray(imgData.categories) && imgData.categories.length > 0) {
          setServerCategories(imgData.categories);
        }
      })
      .catch(() => { });
  }, []);

  useEffect(() => {
    Promise.all([
      fetch(`${API_BASE}/annotator/images`).then((r) => r.json()),
      fetch(`${API_BASE}/annotator/labels`).then((r) => r.json()),
      fetch(`${API_BASE}/annotator/box_types`).then((r) => r.json()),
      fetch(`${API_BASE}/annotator/categories`).then((r) => r.json()).catch(() => ({ categories: [] })),
    ])
      .then(([imgData, lblData, btData, catData]) => {
        const imgs: ImageItem[] = imgData.images || [];
        setImages(imgs);
        if (imgs.length > 0) setSelectedImage(imgs[0]);
        const cats = Array.from(
          new Set([
            ...(imgData.categories || []),
            ...(catData.categories || []),
            ...imgs.map((i: ImageItem) => i.category),
          ])
        ).sort();
        setServerCategories(cats);
        const lbls: string[] = lblData.labels || [];
        setLabels(lbls);
        if (lbls.length > 0) setActiveLabel(lbls[0]);
        setBoxTypes(btData.box_types || []);
      })
      .catch(() => setStatusMsg('Error: Failed to connect to FastAPI annotator backend.'));
  }, []);

    useEffect(() => {
      if (!selectedImage) return;
      setStatusMsg(`Loading ${selectedImage.file_name}...`);
      setIsDirty(false);
      setMetaDirty(false);
      // Immediately clear previous image's metadata to prevent leakage between records
      setImageQualityLabel('');
      setAuthenticityLabel('');
      setVerificationStatus('UNVERIFIED');
      setMetaNotes('');
      setMetaTimestamp('');

      fetch(`${API_BASE}/annotator/boxes?file_name=${encodeURIComponent(selectedImage.file_name)}`)
        .then((r) => r.json())
        .then((d) => {
          setBoxes(d.boxes || []);
          setDocRevision(d.revision || '');
          setSaveState('saved');
          setSelectedIndices([]);
          setHistory([]);
          setRedoStack([]);
          setStatusMsg(`Loaded ${selectedImage.file_name} (${(d.boxes || []).length} boxes)`);
        })
        .catch(() => {
          setBoxes([]);
          setStatusMsg(`Error loading boxes for ${selectedImage.file_name}`);
        });

      fetch(
        `${API_BASE}/annotator/image_metadata?file_name=${encodeURIComponent(selectedImage.file_name)}&path=${encodeURIComponent(selectedImage.relative_path)}`
      )
        .then((r) => r.json())
        .then((d) => {
          const m = d?.metadata;
          if (m) {
            setImageQualityLabel((m.image_quality_label || '') as ImageQualityLabel);
            setAuthenticityLabel((m.authenticity_label || '') as AuthenticityLabel);
            setVerificationStatus((m.verification_status || 'UNVERIFIED') as VerificationStatus);
            setMetaNotes(m.notes || '');
            setMetaTimestamp(m.annotation_timestamp || '');
          }
        })
        .catch(() => {
          // Keep cleared pending state on fetch error
        });

      fetch(`${API_BASE}/annotator/counterpart_info?path=${encodeURIComponent(selectedImage.relative_path)}`)
        .then((r) => r.json())
        .then((cp) => setCounterpart(cp))
        .catch(() => setCounterpart({ has_counterpart: false }));
    }, [selectedImage]);

    const pushHistory = useCallback((next: BoxItem[]) => {
      setHistory((h) => [...h.slice(-(MAX_HISTORY - 1)), boxes]);
      setRedoStack([]);
      setBoxes(next);
      setIsDirty(true);
    }, [boxes]);

    const handleUndo = useCallback(() => {
      if (!history.length) return;
      setRedoStack((r) => [boxes, ...r]);
      setBoxes(history[history.length - 1]);
      setHistory((h) => h.slice(0, -1));
      setIsDirty(true);
    }, [history, boxes]);

    const handleRedo = useCallback(() => {
      if (!redoStack.length) return;
      setHistory((h) => [...h.slice(-(MAX_HISTORY - 1)), boxes]);
      setBoxes(redoStack[0]);
      setRedoStack((r) => r.slice(1));
      setIsDirty(true);
    }, [redoStack, boxes]);

    const handleCopy = useCallback(() => {
      const toCopy = selectedIndices.length > 0 ? selectedIndices.map((i) => boxes[i]).filter(Boolean) : boxes;
      if (!toCopy.length) return;
      setClipboard({ boxes: toCopy.map((b) => ({ ...b })), srcW: imgDims.w || 1, srcH: imgDims.h || 1 });
      setStatusMsg(`Copied ${toCopy.length} box(es)`);
    }, [selectedIndices, boxes, imgDims]);

    const handlePaste = useCallback(() => {
      if (!clipboard || !clipboard.boxes.length) return;
      const tw = imgDims.w || clipboard.srcW || 1;
      const th = imgDims.h || clipboard.srcH || 1;
      const sx = tw / (clipboard.srcW || tw);
      const sy = th / (clipboard.srcH || th);
      const pasted = clipboard.boxes.map((b) => ({
        ...b,
        x: Math.round(b.x * sx),
        y: Math.round(b.y * sy),
        w: Math.max(5, Math.round(b.w * sx)),
        h: Math.max(5, Math.round(b.h * sy)),
        image_width: tw,
        image_height: th,
      }));
      const startIdx = boxes.length;
      pushHistory([...boxes, ...pasted]);
      setSelectedIndices(pasted.map((_, i) => startIdx + i));
      setStatusMsg(`Pasted ${pasted.length} box(es)`);
    }, [clipboard, imgDims, boxes, pushHistory]);

    const redraw = useCallback(() => {
      const canvas = canvasRef.current;
      const img = imgRef.current;
      if (!canvas || !img || !img.naturalWidth) return;
      const ctx = canvas.getContext('2d');
      if (!ctx) return;
      canvas.width = img.naturalWidth * zoom;
      canvas.height = img.naturalHeight * zoom;
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);

      if (showBoxes) {
        boxes.forEach((b, idx) => {
          const isSel = selectedIndices.includes(idx);
          const col = isSel ? '#ef4444' : getClassColor(b.label);
          const bx = b.x * zoom;
          const by = b.y * zoom;
          const bw = b.w * zoom;
          const bh = b.h * zoom;

          ctx.strokeStyle = col;
          ctx.lineWidth = isSel ? 3 : 2;
          const rotDeg = b.rotation_angle ?? 0;
          const hasPoly = Array.isArray(b.polygon_points) && b.polygon_points.length >= 4;

          if (hasPoly && b.polygon_points) {
            ctx.beginPath();
            b.polygon_points.forEach(([px, py], pi) => {
              if (pi === 0) ctx.moveTo(px * zoom, py * zoom);
              else ctx.lineTo(px * zoom, py * zoom);
            });
            ctx.closePath();
            ctx.stroke();
            if (isSel) {
              ctx.fillStyle = 'rgba(239,68,68,0.14)';
              ctx.fill();
              ctx.fillStyle = '#ffffff';
              ctx.strokeStyle = '#ef4444';
              ctx.lineWidth = 2;
              b.polygon_points.forEach(([px, py]) => {
                ctx.beginPath();
                ctx.arc(px * zoom, py * zoom, 4.5, 0, Math.PI * 2);
                ctx.fill();
                ctx.stroke();
              });
            }
          } else if (Math.abs(rotDeg) > 0.05) {
            ctx.save();
            ctx.translate(bx + bw / 2, by + bh / 2);
            ctx.rotate((rotDeg * Math.PI) / 180);
            ctx.strokeRect(-bw / 2, -bh / 2, bw, bh);
            if (isSel) {
              ctx.fillStyle = 'rgba(239,68,68,0.12)';
              ctx.fillRect(-bw / 2, -bh / 2, bw, bh);
              const hs = 6;
              ctx.fillStyle = '#ffffff';
              ctx.strokeStyle = '#ef4444';
              ctx.lineWidth = 1.5;
              const rPts = [
                [-bw / 2, -bh / 2], [0, -bh / 2], [bw / 2, -bh / 2],
                [bw / 2, 0], [bw / 2, bh / 2],
                [0, bh / 2], [-bw / 2, bh / 2], [-bw / 2, 0],
              ];
              rPts.forEach(([hx, hy]) => {
                ctx.fillRect(hx - hs / 2, hy - hs / 2, hs, hs);
                ctx.strokeRect(hx - hs / 2, hy - hs / 2, hs, hs);
              });
            }
            ctx.restore();
          } else {
            ctx.strokeRect(bx, by, bw, bh);
            if (isSel) {
              ctx.fillStyle = 'rgba(239,68,68,0.12)';
              ctx.fillRect(bx, by, bw, bh);
              const hs = 6;
              ctx.fillStyle = '#ffffff';
              ctx.strokeStyle = '#ef4444';
              ctx.lineWidth = 1.5;
              const pts = [
                [bx, by], [bx + bw / 2, by], [bx + bw, by],
                [bx + bw, by + bh / 2], [bx + bw, by + bh],
                [bx + bw / 2, by + bh], [bx, by + bh], [bx, by + bh / 2],
              ];
              pts.forEach(([hx, hy]) => {
                ctx.fillRect(hx - hs / 2, hy - hs / 2, hs, hs);
                ctx.strokeRect(hx - hs / 2, hy - hs / 2, hs, hs);
              });
            }
          }

          // Raised top-middle circular rotation handle for selected box
          if (isSel && !hasPoly) {
            const cx = bx + bw / 2;
            const cy = by + bh / 2;
            const rad = (rotDeg * Math.PI) / 180;
            const topMidX = cx + Math.sin(rad) * (bh / 2);
            const topMidY = cy - Math.cos(rad) * (bh / 2);
            const rotHx = cx + Math.sin(rad) * (bh / 2 + 22);
            const rotHy = cy - Math.cos(rad) * (bh / 2 + 22);
            ctx.beginPath();
            ctx.strokeStyle = '#38bdf8';
            ctx.lineWidth = 1.5;
            ctx.moveTo(topMidX, topMidY);
            ctx.lineTo(rotHx, rotHy);
            ctx.stroke();
            ctx.beginPath();
            ctx.fillStyle = '#0ea5e9';
            ctx.arc(rotHx, rotHy, 5.5, 0, Math.PI * 2);
            ctx.fill();
            ctx.strokeStyle = '#ffffff';
            ctx.stroke();
            if (Math.abs(rotDeg) > 0.05) {
              ctx.fillStyle = '#38bdf8';
              ctx.font = 'bold 10px monospace';
              ctx.fillText(`${rotDeg.toFixed(1)}°`, rotHx + 8, rotHy + 3);
            }
          }

          if (showLabels) {
            ctx.fillStyle = col;
            ctx.font = 'bold 11px monospace';
            ctx.fillText(b.label, bx, Math.max(12, by - 4));
          }
        });
      }

      // Auto-Fit Before (dashed amber) / After (solid emerald) preview overlay
      if (autoFitPreviews.length > 0) {
        autoFitPreviews.forEach((p) => {
          const ox = p.original_box.x * zoom;
          const oy = p.original_box.y * zoom;
          const ow = p.original_box.w * zoom;
          const oh = p.original_box.h * zoom;
          ctx.save();
          ctx.setLineDash([5, 4]);
          ctx.strokeStyle = '#f59e0b';
          ctx.lineWidth = 2;
          ctx.strokeRect(ox, oy, ow, oh);
          ctx.setLineDash([]);
          if (!p.retained_original) {
            const rx = p.refined_box.x * zoom;
            const ry = p.refined_box.y * zoom;
            const rw = p.refined_box.w * zoom;
            const rh = p.refined_box.h * zoom;
            ctx.strokeStyle = '#10b981';
            ctx.lineWidth = 2.5;
            ctx.strokeRect(rx, ry, rw, rh);
            ctx.fillStyle = 'rgba(16, 185, 129, 0.14)';
            ctx.fillRect(rx, ry, rw, rh);
          }
          ctx.restore();
        });
      }

      if (marqueeRef.current) {
        const m = marqueeRef.current;
        const mx = Math.min(m.startX, m.curX) * zoom;
        const my = Math.min(m.startY, m.curY) * zoom;
        const mw = Math.abs(m.curX - m.startX) * zoom;
        const mh = Math.abs(m.curY - m.startY) * zoom;
        ctx.strokeStyle = '#38bdf8';
        ctx.lineWidth = 1.5;
        ctx.setLineDash([4, 4]);
        ctx.strokeRect(mx, my, mw, mh);
        ctx.setLineDash([]);
      }

      if (drawPreviewRef.current) {
        const d = drawPreviewRef.current;
        const dx = Math.min(d.startX, d.curX) * zoom;
        const dy = Math.min(d.startY, d.curY) * zoom;
        const dw = Math.abs(d.curX - d.startX) * zoom;
        const dh = Math.abs(d.curY - d.startY) * zoom;
        const col = getClassColor(activeLabel);
        ctx.strokeStyle = col;
        ctx.lineWidth = 2;
        ctx.setLineDash([5, 3]);
        ctx.strokeRect(dx, dy, dw, dh);
        ctx.fillStyle = 'rgba(34, 197, 94, 0.12)';
        ctx.fillRect(dx, dy, dw, dh);
        ctx.setLineDash([]);
      }
    }, [boxes, selectedIndices, zoom, showBoxes, showLabels, activeLabel]);

    useEffect(() => {
      redraw();
    }, [redraw, selectedImage]);

    // Keyboard shortcuts
    const handleAutoSplitLines = useCallback(async () => {
      if (!selectedImage || primaryIdx === null || !boxes[primaryIdx]) {
        toast.info('Select a bounding box first to Auto Split Lines (Alt+S).');
        return;
      }
      const targetBox = boxes[primaryIdx];
      setIsSplittingLines(true);
      setStatusMsg('Detecting text lines & splitting annotation...');
      const toastId = toast.loading('Running PaddleOCR text-line detection...');
      try {
        const res = await fetch(`${API_BASE}/annotator/auto_split_lines`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            relative_path: selectedImage.relative_path,
            box: targetBox,
            use_paddle: true,
            include_previews: true,
          }),
        });
        const data = await res.json();
        if (!res.ok) {
          throw new Error(data.detail || 'Auto Split Lines failed.');
        }
        const detectedLines = Array.isArray(data.lines) ? data.lines : [];
        if (detectedLines.length <= 1) {
          setSplitLinePreviews([]);
          toast.info(
            `Detected ${detectedLines.length} text line (${data.detector_used || 'detector'}). No split needed.`,
            { id: toastId },
          );
          setStatusMsg('Single text line detected — no split required.');
          return;
        }

        const newLineBoxes: BoxItem[] = detectedLines.map((ln: any) => ({
          x: ln.x,
          y: ln.y,
          w: ln.w,
          h: ln.h,
          polygon_points: ln.polygon_points,
          rotation_angle: ln.rotation_angle ?? targetBox.rotation_angle ?? 0,
          label: ln.label || targetBox.label,
          box_type: ln.box_type || targetBox.box_type,
          text: ln.text ?? '',
          notes: ln.notes ?? targetBox.notes ?? '',
          image_width: ln.image_width ?? targetBox.image_width ?? imgDims.w,
          image_height: ln.image_height ?? targetBox.image_height ?? imgDims.h,
        }));

        // Atomic history update so Undo (Ctrl+Z) / Redo (Ctrl+Y) reverts/re-applies the entire split
        const nextBoxes = [
          ...boxes.slice(0, primaryIdx),
          ...newLineBoxes,
          ...boxes.slice(primaryIdx + 1),
        ];
        pushHistory(nextBoxes);
        const newIndices = newLineBoxes.map((_, offset) => primaryIdx + offset);
        setSelectedIndices(newIndices);
        setSplitLinePreviews(
          detectedLines.map((ln: any, i: number) => ({
            line_index: ln.line_index ?? i,
            text: ln.text ?? '',
            text_modality: ln.text_modality,
            box_type: ln.box_type,
            crop_base64: ln.crop_base64,
            crop_width: ln.crop_width,
            crop_height: ln.crop_height,
            transcription_aligned: ln.transcription_aligned,
          })),
        );
        const alignedNote = data.transcription_aligned
          ? 'Verified transcriptions aligned automatically.'
          : 'Please verify per-line transcriptions.';
        toast.success(`Split into ${newLineBoxes.length} single-line annotations!`, {
          id: toastId,
          description: `${alignedNote} Press Ctrl+Z to undo.`,
        });
        setStatusMsg(`Auto Split Lines: ${newLineBoxes.length} line(s) created (Ctrl+Z to undo).`);
      } catch (err: any) {
        toast.error(err?.message || 'Auto Split Lines failed.', { id: toastId });
        setStatusMsg('Auto Split Lines failed.');
      } finally {
        setIsSplittingLines(false);
      }
    }, [selectedImage, primaryIdx, boxes, imgDims.w, imgDims.h, pushHistory]);

    useEffect(() => {
      const onKeyDown = (e: KeyboardEvent) => {
        if (e.altKey && !e.ctrlKey && !e.metaKey && e.key.toLowerCase() === 's') {
          e.preventDefault();
          handleAutoSplitLines();
          return;
        }
        const tag = (e.target as HTMLElement)?.tagName;
        if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;

        if (e.code === 'Space') {
          e.preventDefault();
          spaceHeldRef.current = true;
          setSpaceHeld(true);
          return;
        }
        if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
          e.preventDefault();
          if (e.shiftKey) handleRedo();
          else handleUndo();
          return;
        }
        if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'y') {
          e.preventDefault();
          handleRedo();
          return;
        }
        if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'a') {
          e.preventDefault();
          if (boxes.length > 0) {
            setSelectedIndices(boxes.map((_, i) => i));
            setStatusMsg(`Selected all ${boxes.length} box(es) — press Ctrl+C to copy`);
          }
          return;
        }
        if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'c') {
          e.preventDefault();
          handleCopy();
          return;
        }
        if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'v') {
          e.preventDefault();
          handlePaste();
          return;
        }
        if ((e.ctrlKey || e.metaKey) && (e.key === '=' || e.key === '+')) {
          e.preventDefault();
          setZoom((z) => Math.min(3, +(z + 0.15).toFixed(2)));
          return;
        }
        if ((e.ctrlKey || e.metaKey) && e.key === '-') {
          e.preventDefault();
          setZoom((z) => Math.max(0.25, +(z - 0.15).toFixed(2)));
          return;
        }
        if ((e.ctrlKey || e.metaKey) && e.key === '0') {
          e.preventDefault();
          setZoom(1);
          return;
        }
        if ((e.key === 'Delete' || e.key === 'Backspace') && selectedIndices.length > 0) {
          e.preventDefault();
          pushHistory(boxes.filter((_, i) => !selectedIndices.includes(i)));
          setSelectedIndices([]);
          return;
        }
        if (e.altKey && e.key.toLowerCase() === 'f') {
          e.preventDefault();
          handleAutoFitSelected();
          return;
        }
        if (['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.key) && selectedIndices.length > 0) {
          e.preventDefault();
          const step = e.shiftKey ? 10 : 1;
          const dx = e.key === 'ArrowLeft' ? -step : e.key === 'ArrowRight' ? step : 0;
          const dy = e.key === 'ArrowUp' ? -step : e.key === 'ArrowDown' ? step : 0;
          if (e.altKey) {
            // Pixel-level width/height resize in original-resolution pixels
            pushHistory(
              boxes.map((b, i) =>
                selectedIndices.includes(i)
                  ? { ...b, w: Math.max(4, b.w + dx), h: Math.max(4, b.h + dy) }
                  : b
              )
            );
          } else {
            pushHistory(
              boxes.map((b, i) =>
                selectedIndices.includes(i) ? { ...b, x: Math.max(0, b.x + dx), y: Math.max(0, b.y + dy) } : b
              )
            );
          }
        }
      };
      const onKeyUp = (e: KeyboardEvent) => {
        if (e.code === 'Space') {
          spaceHeldRef.current = false;
          setSpaceHeld(false);
        }
      };
      window.addEventListener('keydown', onKeyDown);
      window.addEventListener('keyup', onKeyUp);

      const mainEl = mainRef.current;
      const onWheelNative = (e: WheelEvent) => {
        if (e.ctrlKey || e.metaKey) {
          e.preventDefault();
          setZoom((z) => Math.min(3, Math.max(0.25, +(z + (e.deltaY < 0 ? 0.1 : -0.1)).toFixed(2))));
        }
      };
      if (mainEl) {
        mainEl.addEventListener('wheel', onWheelNative, { passive: false });
      }

      return () => {
        window.removeEventListener('keydown', onKeyDown);
        window.removeEventListener('keyup', onKeyUp);
        if (mainEl) {
          mainEl.removeEventListener('wheel', onWheelNative);
        }
      };
    }, [boxes, selectedIndices, handleUndo, handleRedo, handleCopy, handlePaste, pushHistory, handleAutoSplitLines, handleAutoFitSelected]);

    const toLocalBoxCoords = (b: BoxItem, cx: number, cy: number): [number, number] => {
      const rotDeg = b.rotation_angle ?? 0;
      if (Math.abs(rotDeg) <= 0.05) return [cx, cy];
      const rad = (-rotDeg * Math.PI) / 180;
      const midX = b.x + b.w / 2;
      const midY = b.y + b.h / 2;
      const dx = cx - midX;
      const dy = cy - midY;
      return [
        midX + dx * Math.cos(rad) - dy * Math.sin(rad),
        midY + dx * Math.sin(rad) + dy * Math.cos(rad),
      ];
    };

    const hitTestHandle = (b: BoxItem, cx: number, cy: number): HandleDir | null => {
      if (Array.isArray(b.polygon_points) && b.polygon_points.length >= 4) return null;
      const [lx, ly] = toLocalBoxCoords(b, cx, cy);
      const tol = 12 / zoom;
      const pts: [HandleDir, number, number][] = [
        ['nw', b.x, b.y], ['n', b.x + b.w / 2, b.y], ['ne', b.x + b.w, b.y],
        ['e', b.x + b.w, b.y + b.h / 2], ['se', b.x + b.w, b.y + b.h],
        ['s', b.x + b.w / 2, b.y + b.h], ['sw', b.x, b.y + b.h], ['w', b.x, b.y + b.h / 2],
      ];
      for (const [dir, hx, hy] of pts) {
        if (Math.abs(lx - hx) <= tol && Math.abs(ly - hy) <= tol) return dir;
      }
      return null;
    };

    const rotDragRef = useRef<{ idx: number; centerX: number; centerY: number } | null>(null);
    const polyCornerDragRef = useRef<{ idx: number; cornerIdx: number } | null>(null);

    const hitTestRotateHandle = (b: BoxItem, cx: number, cy: number): boolean => {
      if (Array.isArray(b.polygon_points) && b.polygon_points.length >= 4) return false;
      const rad = ((b.rotation_angle ?? 0) * Math.PI) / 180;
      const centerX = b.x + b.w / 2;
      const centerY = b.y + b.h / 2;
      const rotHx = centerX + Math.sin(rad) * (b.h / 2 + 22 / zoom);
      const rotHy = centerY - Math.cos(rad) * (b.h / 2 + 22 / zoom);
      const tol = 12 / zoom;
      return Math.hypot(cx - rotHx, cy - rotHy) <= tol;
    };

    const hitTestPolyCorner = (b: BoxItem, cx: number, cy: number): number => {
      if (!Array.isArray(b.polygon_points) || b.polygon_points.length < 4) return -1;
      const tol = 12 / zoom;
      for (let i = 0; i < b.polygon_points.length; i++) {
        const [px, py] = b.polygon_points[i];
        if (Math.hypot(cx - px, cy - py) <= tol) return i;
      }
      return -1;
    };

    const getCanvasCoords = (e: React.MouseEvent<HTMLCanvasElement>) => {
      const rect = e.currentTarget.getBoundingClientRect();
      const scaleX = e.currentTarget.width / (rect.width || 1);
      const scaleY = e.currentTarget.height / (rect.height || 1);
      return {
        cx: ((e.clientX - rect.left) * scaleX) / zoom,
        cy: ((e.clientY - rect.top) * scaleY) / zoom,
      };
    };

    const handleMouseDown = (e: React.MouseEvent<HTMLCanvasElement>) => {
      // Ctrl + Right-click drag: marquee multi-select only the boxes inside the dragged region (works in any mode)
      if ((e.ctrlKey || e.metaKey) && e.button === 2) {
        e.preventDefault();
        const { cx, cy } = getCanvasCoords(e);
      if (magnifierEnabled) {
        setMagnifierPos({ x: cx, y: cy });
      }
        if (!e.shiftKey) setSelectedIndices([]);
        marqueeRef.current = { startX: cx, startY: cy, curX: cx, curY: cy };
        setCanvasCursor('crosshair');
        return;
      }
      // Allow hold-drag panning via Space+Left-click, Middle-click, or Right-click
      if ((spaceHeldRef.current || e.button === 1 || e.button === 2) && mainRef.current) {
        e.preventDefault();
        panStartRef.current = {
          x: e.clientX,
          y: e.clientY,
          scrollLeft: mainRef.current.scrollLeft,
          scrollTop: mainRef.current.scrollTop,
        };
        setCanvasCursor('grabbing');
        return;
      }
      const { cx, cy } = getCanvasCoords(e);
      if (magnifierEnabled) {
        setMagnifierPos({ x: cx, y: cy });
      }

      // 1. Direct rotation handle, 4-pt polygon corner drag (or Shift + corner drag), or 8-handle resize
      if (primaryIdx !== null && boxes[primaryIdx]) {
        const selB = boxes[primaryIdx];
        if (hitTestRotateHandle(selB, cx, cy)) {
          rotDragRef.current = { idx: primaryIdx, centerX: selB.x + selB.w / 2, centerY: selB.y + selB.h / 2 };
          setCanvasCursor('grabbing');
          return;
        }
        const polyIdx = hitTestPolyCorner(selB, cx, cy);
        if (polyIdx >= 0) {
          polyCornerDragRef.current = { idx: primaryIdx, cornerIdx: polyIdx };
          setCanvasCursor('crosshair');
          return;
        }
        const hDir = hitTestHandle(selB, cx, cy);
        if (hDir) {
          const cornerMap: Record<string, number> = { nw: 0, ne: 1, se: 2, sw: 3 };
          if (e.shiftKey && hDir in cornerMap) {
            const initPoly: [number, number][] = [
              [selB.x, selB.y],
              [selB.x + selB.w, selB.y],
              [selB.x + selB.w, selB.y + selB.h],
              [selB.x, selB.y + selB.h],
            ];
            setBoxes((prev) => prev.map((b, i) => (i === primaryIdx ? { ...b, polygon_points: initPoly, rotation_angle: 0 } : b)));
            polyCornerDragRef.current = { idx: primaryIdx, cornerIdx: cornerMap[hDir] };
            setCanvasCursor('crosshair');
            return;
          }
          resizeRef.current = { idx: primaryIdx, dir: hDir, orig: { ...selB }, startX: cx, startY: cy };
          return;
        }
      }

      // 2. Check if clicking inside any box (rotation-aware!)
      let hit = -1;
      let bestArea = Infinity;
      boxes.forEach((b, i) => {
        const [lx, ly] = toLocalBoxCoords(b, cx, cy);
        if (lx >= b.x && lx <= b.x + b.w && ly >= b.y && ly <= b.y + b.h) {
          const area = b.w * b.h;
          if (area < bestArea) {
            bestArea = area;
            hit = i;
          }
        }
      });

      // In Select/Move ('drag') mode: clicking a box immediately selects and drags it;
      // in Draw mode: if user clicks an already selected box or any existing box directly, drag it
      if (mode === 'drag' || hit >= 0) {
        if (hit >= 0) {
          let nextSel = selectedIndices;
          if (e.shiftKey) {
            nextSel = selectedIndices.includes(hit) ? selectedIndices.filter((i) => i !== hit) : [...selectedIndices, hit];
          } else if (!selectedIndices.includes(hit)) {
            nextSel = [hit];
          }
          setSelectedIndices(nextSel);
          const moveIndices = e.altKey ? boxes.map((_, i) => i) : nextSel;
          dragMoveRef.current = { startX: cx, startY: cy, origBoxes: boxes.map((b) => ({ ...b })), indices: moveIndices };
          return;
        }
        if (mode === 'drag') {
          if (!e.shiftKey) setSelectedIndices([]);
          marqueeRef.current = { startX: cx, startY: cy, curX: cx, curY: cy };
          return;
        }
      }

      drawStartRef.current = { x: cx, y: cy };
    };

    const handleMouseMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
      if (panStartRef.current && mainRef.current) {
        mainRef.current.scrollLeft = panStartRef.current.scrollLeft - (e.clientX - panStartRef.current.x);
        mainRef.current.scrollTop = panStartRef.current.scrollTop - (e.clientY - panStartRef.current.y);
        return;
      }
      const { cx, cy } = getCanvasCoords(e);
      if (magnifierEnabled) {
        setMagnifierPos({ x: cx, y: cy });
      }

      if (rotDragRef.current) {
        const { idx, centerX, centerY } = rotDragRef.current;
        let deg = (Math.atan2(cx - centerX, -(cy - centerY)) * 180) / Math.PI;
        if (e.shiftKey) deg = Math.round(deg / 5) * 5;
        deg = Math.max(-180, Math.min(180, Math.round(deg * 2) / 2));
        setIsDirty(true);
        setBoxes((prev) => prev.map((b, i) => (i === idx ? { ...b, rotation_angle: deg } : b)));
        return;
      }
      if (polyCornerDragRef.current) {
        const { idx, cornerIdx } = polyCornerDragRef.current;
        setIsDirty(true);
        setBoxes((prev) =>
          prev.map((b, i) => {
            if (i !== idx || !b.polygon_points || b.polygon_points.length < 4) return b;
            const nextPoly = b.polygon_points.map((p) => [...p] as [number, number]);
            nextPoly[cornerIdx] = [Math.round(cx), Math.round(cy)];
            const xs = nextPoly.map((p) => p[0]);
            const ys = nextPoly.map((p) => p[1]);
            const nx = Math.min(...xs);
            const ny = Math.min(...ys);
            return {
              ...b,
              polygon_points: nextPoly,
              x: nx,
              y: ny,
              w: Math.max(5, Math.max(...xs) - nx),
              h: Math.max(5, Math.max(...ys) - ny),
            };
          })
        );
        return;
      }
      if (resizeRef.current) {
        const { idx, dir, orig, startX, startY } = resizeRef.current;
        const rawDx = cx - startX;
        const rawDy = cy - startY;
        const rotRad = (-(orig.rotation_angle ?? 0) * Math.PI) / 180;
        const dx = Math.round(rawDx * Math.cos(rotRad) - rawDy * Math.sin(rotRad));
        const dy = Math.round(rawDx * Math.sin(rotRad) + rawDy * Math.cos(rotRad));
        let { x, y, w, h } = orig;
        if (dir.includes('w')) { x += dx; w -= dx; }
        if (dir.includes('e')) { w += dx; }
        if (dir.includes('n')) { y += dy; h -= dy; }
        if (dir.includes('s')) { h += dy; }
        if (w < 5) w = 5;
        if (h < 5) h = 5;
        setBoxes((prev) => prev.map((b, i) => (i === idx ? { ...b, x, y, w, h } : b)));
        return;
      }
      if (dragMoveRef.current) {
        const { startX, startY, origBoxes, indices } = dragMoveRef.current;
        const dx = Math.round(cx - startX);
        const dy = Math.round(cy - startY);
        setBoxes(
          origBoxes.map((b, i) =>
            indices.includes(i) ? { ...b, x: Math.max(0, b.x + dx), y: Math.max(0, b.y + dy) } : b
          )
        );
        return;
      }
      if (marqueeRef.current) {
        marqueeRef.current.curX = cx;
        marqueeRef.current.curY = cy;
        redraw();
        return;
      }
      if (mode === 'draw' && drawStartRef.current) {
        drawPreviewRef.current = {
          startX: drawStartRef.current.x,
          startY: drawStartRef.current.y,
          curX: cx,
          curY: cy,
        };
        redraw();
        return;
      }

      // Dynamic hover cursor
      if (spaceHeldRef.current) {
        setCanvasCursor(panStartRef.current ? 'grabbing' : 'grab');
        return;
      }
      if (primaryIdx !== null && boxes[primaryIdx]) {
        const hDir = hitTestHandle(boxes[primaryIdx], cx, cy);
        if (hDir) {
          const map: Record<HandleDir, string> = {
            nw: 'nwse-resize', se: 'nwse-resize',
            ne: 'nesw-resize', sw: 'nesw-resize',
            n: 'ns-resize', s: 'ns-resize',
            e: 'ew-resize', w: 'ew-resize',
          };
          setCanvasCursor(map[hDir]);
          return;
        }
      }
      const overBox = boxes.some((b) => cx >= b.x && cx <= b.x + b.w && cy >= b.y && cy <= b.y + b.h);
      if (overBox) {
        setCanvasCursor('move');
      } else if (mode === 'drag') {
        setCanvasCursor('default');
      } else {
        setCanvasCursor('crosshair');
      }
    };

    const handleMouseUp = (e: React.MouseEvent<HTMLCanvasElement>) => {
      if (panStartRef.current) {
        panStartRef.current = null;
        return;
      }
      if (rotDragRef.current) {
        rotDragRef.current = null;
        setCanvasCursor('default');
        setIsDirty(true);
        return;
      }
      if (polyCornerDragRef.current) {
        polyCornerDragRef.current = null;
        setCanvasCursor('default');
        setIsDirty(true);
        return;
      }
      if (resizeRef.current) {
        const { orig } = resizeRef.current;
        rotDragRef.current = null;
        polyCornerDragRef.current = null;
        resizeRef.current = null;
        setHistory((h) => [...h.slice(-(MAX_HISTORY - 1)), boxes.map((b, i) => (i === primaryIdx ? orig : b))]);
        setRedoStack([]);
        setIsDirty(true);
        return;
      }
      if (dragMoveRef.current) {
        const { origBoxes } = dragMoveRef.current;
        dragMoveRef.current = null;
        setHistory((h) => [...h.slice(-(MAX_HISTORY - 1)), origBoxes]);
        setRedoStack([]);
        setIsDirty(true);
        return;
      }
      if (marqueeRef.current) {
        const m = marqueeRef.current;
        marqueeRef.current = null;
        const x1 = Math.min(m.startX, m.curX);
        const y1 = Math.min(m.startY, m.curY);
        const x2 = Math.max(m.startX, m.curX);
        const y2 = Math.max(m.startY, m.curY);
        const hits = boxes
          .map((b, i) => (b.x < x2 && b.x + b.w > x1 && b.y < y2 && b.y + b.h > y1 ? i : -1))
          .filter((i) => i >= 0);
        setSelectedIndices(hits);
        redraw();
        return;
      }
      if (mode !== 'draw' || !drawStartRef.current) return;
      const { cx: x2, cy: y2 } = getCanvasCoords(e);
      const x = Math.round(Math.min(drawStartRef.current.x, x2));
      const y = Math.round(Math.min(drawStartRef.current.y, y2));
      const w = Math.round(Math.abs(x2 - drawStartRef.current.x));
      const h = Math.round(Math.abs(y2 - drawStartRef.current.y));
      drawStartRef.current = null;
      drawPreviewRef.current = null;
      if (w > 8 && h > 8) {
        const newBox: BoxItem = {
          x, y, w, h,
          label: activeLabel,
          box_type: activeBoxType,
          text: '',
          image_width: imgDims.w || undefined,
          image_height: imgDims.h || undefined,
        };
        const next = [...boxes, newBox];
        pushHistory(next);
        const newIdx = next.length - 1;
        setSelectedIndices([newIdx]);

        // If auto-OCR is enabled, immediately extract OCR text from this region
        if (autoOcr && selectedImage) {
          triggerOcrForBox(newBox, newIdx);
        }
      } else {
        // Single click in Draw mode selects the box under the cursor
        let hit = -1;
        let bestArea = Infinity;
        boxes.forEach((b, i) => {
          if (x2 >= b.x && x2 <= b.x + b.w && y2 >= b.y && y2 <= b.y + b.h) {
            const area = b.w * b.h;
            if (area < bestArea) {
              bestArea = area;
              hit = i;
            }
          }
        });
        setSelectedIndices(hit >= 0 ? [hit] : []);
      }
    };

    const triggerOcrForBox = async (targetBox: BoxItem, targetIdx: number) => {
      if (!selectedImage) return;
      setIsOcrLoading(true);
      setStatusMsg(`Running OCR on box #${targetIdx + 1}...`);
      try {
        const res = await fetch(`${API_BASE}/annotator/ocr_extract_box`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            relative_path: selectedImage.relative_path,
            x: targetBox.x,
            y: targetBox.y,
            w: targetBox.w,
            h: targetBox.h,
          }),
        });
        const data = await res.json();
        if (!res.ok) {
          const msg = typeof data?.detail === 'string' ? data.detail : 'OCR extraction failed.';
          setStatusMsg(msg);
          toast.error(msg);
          return;
        }
        if (data.status === 'error' || data.status === 'warning') {
          const msg = data.message || 'OCR extraction failed.';
          setStatusMsg(msg);
          toast.error(msg);
          return;
        }
        if (data.status === 'ok' && data.text) {
          setBoxes((prev) =>
            prev.map((b, i) => (i === targetIdx ? { ...b, text: data.text } : b))
          );
          setIsDirty(true);
          setStatusMsg(`OCR extracted: "${data.text}" (${Math.round((data.confidence || 0) * 100)}%)`);
          toast.success(`OCR Extracted: "${data.text}"`, { duration: 3000 });
        } else {
          setStatusMsg(`OCR finished: ${data.text ? data.text : '(No text found)'}`);
        }
      } catch (err: any) {
        setStatusMsg('OCR extraction failed.');
        toast.error('OCR extraction failed.');
      } finally {
        setIsOcrLoading(false);
      }
    };

    const getMetadataValidationError = (): string | null => {
      if (!selectedImage) return 'No image selected.';
      if (!selectedImage.relative_path) return 'Missing image path.';
      if (
        (authenticityLabel === 'AUTHENTIC' || authenticityLabel === 'COUNTERFEIT') &&
        verificationStatus !== 'VERIFIED'
      ) {
        return `Cannot mark '${authenticityLabel}' while status is '${verificationStatus}'. Set Verification Status to VERIFIED after human review.`;
      }
      return null;
    };

    const handleSaveMetadata = async (silent = false): Promise<boolean> => {
      if (!selectedImage) return false;
      const validationErr = getMetadataValidationError();
      if (validationErr) {
        toast.error(validationErr, { duration: 4500 });
        setStatusMsg(`Metadata validation error: ${validationErr}`);
        return false;
      }
      setIsSavingMeta(true);
      try {
        const res = await fetch(`${API_BASE}/annotator/image_metadata`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            image_filename: selectedImage.file_name,
            image_path: selectedImage.relative_path,
            document_type: selectedImage.category,
            image_quality_label: imageQualityLabel,
            authenticity_label: authenticityLabel,
            verification_status: verificationStatus,
            notes: metaNotes,
          }),
        });
        const data = await res.json();
        if (!res.ok) {
          const errMsg = data.detail || 'Failed to save image metadata.';
          toast.error(errMsg);
          setStatusMsg(`Metadata save failed: ${errMsg}`);
          return false;
        }
        if (data.status === 'warning') {
          toast.warning(data.message, { duration: 5000 });
          setStatusMsg(data.message);
          return false;
        }
        setMetaDirty(false);
        if (data.metadata?.annotation_timestamp) {
          setMetaTimestamp(data.metadata.annotation_timestamp);
        }
        if (!silent) {
          toast.success(`Saved image quality & authenticity labels for ${selectedImage.file_name}`);
          setStatusMsg(`Saved image metadata for ${selectedImage.file_name}`);
          refreshImages();
        }
        return true;
      } catch {
        toast.error('Network failure while saving image metadata.');
        return false;
      } finally {
        setIsSavingMeta(false);
      }
    };

    const handleImportMetadataCsv = async (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (!file) return;
      const formData = new FormData();
      formData.append('file', file);
      const toastId = toast.loading(`Importing ${file.name}...`);
      try {
        const res = await fetch(`${API_BASE}/annotator/image_metadata/import`, {
          method: 'POST',
          body: formData,
        });
        const data = await res.json();
        if (!res.ok) {
          throw new Error(data.detail || 'Import failed');
        }
        toast.success(
          `Imported ${data.imported_count} record(s)${data.rejected_count ? ` (${data.rejected_count} rejected)` : ''}.`,
          { id: toastId }
        );
        refreshImages();
        if (selectedImage) {
          fetch(
            `${API_BASE}/annotator/image_metadata?file_name=${encodeURIComponent(selectedImage.file_name)}&path=${encodeURIComponent(selectedImage.relative_path)}`
          )
            .then((r) => r.json())
            .then((d) => {
              const m = d?.metadata;
              if (m) {
                setImageQualityLabel((m.image_quality_label || '') as ImageQualityLabel);
                setAuthenticityLabel((m.authenticity_label || '') as AuthenticityLabel);
                setVerificationStatus((m.verification_status || 'UNVERIFIED') as VerificationStatus);
                setMetaNotes(m.notes || '');
                setMetaTimestamp(m.annotation_timestamp || '');
                setMetaDirty(false);
              }
            })
            .catch(() => {});
        }
      } catch (err: any) {
        toast.error(err.message || 'CSV import failed.', { id: toastId });
      } finally {
        if (importMetaInputRef.current) importMetaInputRef.current.value = '';
      }
    };

    const handleSave = async (): Promise<boolean> => {
      if (!selectedImage) return false;
      if (metaDirty || imageQualityLabel || authenticityLabel) {
        const metaErr = getMetadataValidationError();
        if (metaErr) {
          toast.error(metaErr, { duration: 4500 });
          setStatusMsg(`Validation blocked save: ${metaErr}`);
          return false;
        }
      }
      if (exportOcr) {
        const mlIndices = boxes
          .map((b, i) => (hasMultilineTranscription(b.text, b.box_type) ? `#${i + 1} (${b.label})` : null))
          .filter(Boolean);
        if (mlIndices.length > 0) {
          const msg = `Export blocked: multiline transcription in ${mlIndices.join(', ')}. Use Auto Split Lines (Alt+S) first.`;
          toast.error(msg, { duration: 5500 });
          setStatusMsg(msg);
          return false;
        }
      }
      setSaveState('saving');
      setStatusMsg('Saving annotations & exporting CSV...');
      const toastId = toast.loading(`Saving annotations for ${selectedImage.file_name}...`);
      try {
        const res = await fetch(`${API_BASE}/annotator/boxes`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            file_name: selectedImage.file_name,
            relative_path: selectedImage.relative_path,
            boxes,
            export_csv: exportCsv,
            export_ocr: exportOcr,
            export_img: exportImg,
            expected_revision: docRevision || undefined,
          }),
        });
        const data = await res.json();
        if (!res.ok) {
          const errMsg = data.detail || 'Unknown error occurred while saving.';
          setSaveState(res.status === 409 ? 'conflict' : 'failed');
          setStatusMsg(`Save failed: ${errMsg}`);
          toast.error(`Save failed: ${errMsg}`, { id: toastId });
          return false;
        }
        if (data.revision) setDocRevision(data.revision);
        setSaveState('saved');
        if (data.status === 'warning') {
          setStatusMsg(data.message);
          toast.warning(data.message, { id: toastId, duration: 5000 });
          return false;
        }
        if (metaDirty || imageQualityLabel || authenticityLabel) {
          const metaOk = await handleSaveMetadata(true);
          if (!metaOk) {
            toast.dismiss(toastId);
            return false;
          }
        }
        setIsDirty(false);
        const msg = `Saved ${data.saved_boxes} boxes successfully!`;
        setStatusMsg(`${msg}${data.visualization_saved ? ' (JPG generated)' : ''}`);
        toast.success(msg, {
          id: toastId,
          description: `${selectedImage.file_name} · ${data.saved_boxes} box(es) saved to CSV${data.visualization_saved ? ' & visual preview updated' : ''}.`,
          duration: 3500,
        });
        refreshImages();
        return true;
      } catch {
        setStatusMsg('Error: Network failure while saving.');
        toast.error('Network failure: Unable to reach FastAPI backend.', { id: toastId });
        return false;
      }
    };

    const handleAiDetect = async () => {
      if (!selectedImage) return;
      setStatusMsg('Running OpenCV AI Smart Detect...');
      try {
        const res = await fetch(`${API_BASE}/annotator/ai_detect_boxes`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ relative_path: selectedImage.relative_path, active_label: activeLabel }),
        });
        const data = await res.json();
        if (res.ok && Array.isArray(data.boxes)) {
          pushHistory([...boxes, ...data.boxes]);
          setStatusMsg(`AI Smart Detect added ${data.boxes.length} boxes`);
        } else {
          setStatusMsg(`AI Detect failed: ${data.detail || 'Error'}`);
        }
      } catch {
        setStatusMsg('AI Detect failed: Network error.');
      }
    };

    const handleSingleCounterpartSync = async () => {
      if (!selectedImage || !counterpart.has_counterpart || !counterpart.counterpart_name || !counterpart.counterpart_rel_path) return;
      if (!confirm(`Transfer ${boxes.length} boxes to ${counterpart.counterpart_name} (${counterpart.direction})?`)) return;
      try {
        const scaleRes = await fetch(`${API_BASE}/annotator/copy_counterpart_boxes`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            boxes,
            source_width: counterpart.source_dimensions?.width || imgDims.w || 1,
            source_height: counterpart.source_dimensions?.height || imgDims.h || 1,
            target_width: counterpart.target_dimensions?.width || imgDims.w || 1,
            target_height: counterpart.target_dimensions?.height || imgDims.h || 1,
          }),
        });
        const scaled = await scaleRes.json();
        if (!scaleRes.ok) {
          setStatusMsg('Counterpart scaling failed.');
          return;
        }
        const saveRes = await fetch(`${API_BASE}/annotator/boxes`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            file_name: counterpart.counterpart_name,
            relative_path: counterpart.counterpart_rel_path,
            boxes: scaled.boxes,
            export_csv: true,
            export_ocr: true,
            export_img: exportImg,
          }),
        });
        if (saveRes.ok) {
          setStatusMsg(`Synced ${scaled.boxes.length} boxes to ${counterpart.counterpart_name}`);
          refreshImages();
        } else {
          setStatusMsg('Failed to save counterpart boxes.');
        }
      } catch {
        setStatusMsg('Counterpart sync failed.');
      }
    };

    const loadBatchSummary = async (cat: string, dir: string) => {
      try {
        const res = await fetch(`${API_BASE}/annotator/batch_counterpart_summary?category=${encodeURIComponent(cat)}&direction=${encodeURIComponent(dir)}`);
        if (res.ok) setBatchSummary(await res.json());
      } catch {
        setBatchSummary(null);
      }
    };

    const handleBatchTransfer = async () => {
      if (!confirm(`Run batch ${batchDirection} for ${batchCategory}? Automatic backups will be created.`)) return;
      try {
        const res = await fetch(`${API_BASE}/annotator/batch_copy_counterparts`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            category: batchCategory,
            direction: batchDirection,
            overwrite: batchOverwrite,
            export_img: batchExportImg,
          }),
        });
        const data = await res.json();
        if (res.ok) {
          setStatusMsg(`Batch transfer: ${data.transferred_files} transferred, ${data.skipped_files} skipped`);
          setShowBatchModal(false);
          refreshImages();
        } else {
          setStatusMsg(`Batch transfer failed: ${data.detail || 'Error'}`);
        }
      } catch {
        setStatusMsg('Batch transfer failed.');
      }
    };

    const handleAddClass = async () => {
      const clean = newClassInput.trim();
      if (!clean || labels.includes(clean)) return;
      const next = [...labels, clean];
      setLabels(next);
      setActiveLabel(clean);
      setNewClassInput('');
      await fetch(`${API_BASE}/annotator/labels`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ labels: next }),
      });
    };

    const handleAddBoxType = async () => {
      const clean = newBoxTypeInput.trim();
      if (!clean) return;
      const id = clean.toUpperCase().replace(/\s+/g, '_');
      if (boxTypes.some((bt) => bt.id === id)) return;
      const next = [...boxTypes, { id, label: clean }];
      setBoxTypes(next);
      setActiveBoxType(id);
      setNewBoxTypeInput('');
      await fetch(`${API_BASE}/annotator/box_types`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ box_types: next }),
      });
    };

    const guardUnsavedChanges = (action: () => void) => {
      if (isDirty || metaDirty) {
        setPendingNavAction(() => action);
        return;
      }
      action();
    };

    const navigateToImage = (target: ImageItem) => {
      if (selectedImage && target.relative_path === selectedImage.relative_path) return;
      guardUnsavedChanges(() => setSelectedImage(target));
    };

    // Warn browser tab close/refresh when there are unsaved annotations
    useEffect(() => {
      const onBeforeUnload = (e: BeforeUnloadEvent) => {
        if (isDirty) {
          e.preventDefault();
          e.returnValue = '';
        }
      };
      window.addEventListener('beforeunload', onBeforeUnload);
      return () => window.removeEventListener('beforeunload', onBeforeUnload);
    }, [isDirty]);

    const categories = Array.from(new Set([...serverCategories, ...images.map((i) => i.category)])).filter(Boolean).sort();
    const categoryStats = images.reduce<Record<string, { saved: number; quality: number; auth: number; total: number }>>((acc, im) => {
      if (!acc[im.category]) acc[im.category] = { saved: 0, quality: 0, auth: 0, total: 0 };
      acc[im.category].total += 1;
      if (im.is_annotated) acc[im.category].saved += 1;
      if (im.image_quality_label) acc[im.category].quality += 1;
      if (im.authenticity_label) acc[im.category].auth += 1;
      return acc;
    }, {});
    const totalSavedCount = images.filter((im) => im.is_annotated).length;
    const totalQualityCount = images.filter((im) => Boolean(im.image_quality_label)).length;
    const totalAuthCount = images.filter((im) => Boolean(im.authenticity_label)).length;
    const catImages = images.filter((im) => categoryFilter === 'All' || im.category === categoryFilter);
    const savedCount = catImages.filter((im) => im.is_annotated).length;
    const catQualityCount = catImages.filter((im) => Boolean(im.image_quality_label)).length;
    const catAuthCount = catImages.filter((im) => Boolean(im.authenticity_label)).length;
    const pendingCount = catImages.length - savedCount;

    const filteredImages = catImages.filter((im) => {
      if (statusFilter === 'annotated' && !im.is_annotated) return false;
      if (statusFilter === 'unannotated' && im.is_annotated) return false;
      return true;
    });

    const currentImgIdx = selectedImage ? filteredImages.findIndex((i) => i.relative_path === selectedImage.relative_path) : -1;

    // Auto-switch selectedImage when category/status filter excludes the current image
    useEffect(() => {
      if (filteredImages.length > 0 && currentImgIdx === -1) {
        setSelectedImage(filteredImages[0]);
      } else if (filteredImages.length === 0 && selectedImage !== null) {
        setSelectedImage(null);
      }
    }, [categoryFilter, statusFilter, filteredImages, currentImgIdx, selectedImage]);

    const goPrev = () => currentImgIdx > 0 && navigateToImage(filteredImages[currentImgIdx - 1]);
    const goNext = () => currentImgIdx >= 0 && currentImgIdx < filteredImages.length - 1 && navigateToImage(filteredImages[currentImgIdx + 1]);

    // Ctrl+S: Auto-save and advance to Next image; Ctrl+Q: Auto-save and go to Previous image
    useEffect(() => {
      const onSaveShortcut = async (e: KeyboardEvent) => {
        if (!(e.ctrlKey || e.metaKey)) return;
        const k = e.key.toLowerCase();
        if (k === 's') {
          e.preventDefault();
          if (!selectedImage) return;
          const ok = isDirty ? await handleSave() : await handleSaveMetadata(false);
          if (ok && currentImgIdx >= 0 && currentImgIdx < filteredImages.length - 1) {
            setSelectedImage(filteredImages[currentImgIdx + 1]);
          }
        } else if (k === 'q') {
          e.preventDefault();
          if (!selectedImage) return;
          const ok = isDirty ? await handleSave() : true;
          if (ok && currentImgIdx > 0) {
            setSelectedImage(filteredImages[currentImgIdx - 1]);
          }
        }
      };
      window.addEventListener('keydown', onSaveShortcut);
      return () => window.removeEventListener('keydown', onSaveShortcut);
    }, [selectedImage, isDirty, currentImgIdx, filteredImages, handleSave, handleSaveMetadata]);

    const filteredLabels = labels.filter((l) => l.toLowerCase().includes(classSearch.toLowerCase()));

    return (
      <div className="h-screen w-screen bg-[#0b1120] text-slate-200 flex overflow-hidden select-none text-xs">
        {/* Left Sidebar */}
        {!sidebarCollapsed && (
        <aside className="w-[330px] bg-[#0f172a] border-r border-slate-800 flex flex-col h-full shrink-0">
          <div className="px-3 py-2.5 border-b border-slate-800 flex items-center justify-between bg-[#0b1120]">
            <div>
              <div className="font-bold text-sm text-emerald-400 tracking-tight">OFPHIL Annotator</div>
              <div className="text-[10px] text-slate-400">V2 FastAPI + Canvas Pro</div>
            </div>
            <button onClick={handleAiDetect} className="px-2 py-1 rounded bg-amber-600 hover:bg-amber-500 text-white font-semibold text-[11px]">
              Master AI
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-2.5 space-y-3">
            {/* Category & Status */}
            <div className="space-y-1.5 bg-slate-900/70 p-2 rounded border border-slate-800">
              <div className="text-[10px] uppercase font-bold text-slate-400">Dataset & Filters</div>
              <div className="flex items-center justify-between">
                <span className="text-[10px] uppercase font-bold text-slate-400">Dataset &amp; Filters</span>
                <div className="flex items-center gap-1.5">
                  <input
                    ref={uploadInputRef}
                    type="file"
                    accept="image/png,image/jpeg,image/jpg"
                    className="hidden"
                    onChange={handleUploadImage}
                  />
                  <button
                    type="button"
                    disabled={isUploadingImage}
                    onClick={() => uploadInputRef.current?.click()}
                    title={`Upload new image directly to ${categoryFilter !== 'All' ? categoryFilter : 'authentic/certificate_of_indigency'}`}
                    className="text-[10px] text-emerald-400 hover:text-emerald-300 font-semibold px-1.5 py-0.5 rounded bg-emerald-950/60 border border-emerald-800/80 hover:bg-emerald-900/60 transition flex items-center gap-1"
                  >
                    <i className={`fa-solid ${isUploadingImage ? 'fa-spinner fa-spin' : 'fa-cloud-arrow-up'} text-[10px]`} />
                    <span>Upload</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      refreshImages();
                      toast.info('Synced dataset folders & images from disk');
                    }}
                    title="Rescan and sync folders immediately"
                    className="text-[10px] text-slate-400 hover:text-white px-1.5 py-0.5 rounded bg-slate-800 hover:bg-slate-700 transition"
                  >
                    <i className="fa-solid fa-arrows-rotate text-[10px]" />
                  </button>
                </div>
              </div>
              <select value={categoryFilter} onChange={(e) => { const val = e.target.value; guardUnsavedChanges(() => setCategoryFilter(val)); }} className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-xs">
                <option value="All">
                  All Categories ({totalSavedCount}/{images.length} | Q:{totalQualityCount}/{images.length} | Auth:{totalAuthCount}/{images.length})
                </option>
                {categories.map((c) => {
                  const stat = categoryStats[c] || { saved: 0, quality: 0, auth: 0, total: 0 };
                  return (
                    <option key={c} value={c}>
                      {c} ({stat.saved}/{stat.total} | Q:{stat.quality}/{stat.total} | Auth:{stat.auth}/{stat.total})
                    </option>
                  );
                })}
              </select>
              <div className="flex items-center justify-between text-[10px] text-slate-400 px-0.5">
                <span>Quality: <strong className="text-sky-400">{catQualityCount}/{catImages.length}</strong></span>
                <span>Authenticity: <strong className="text-emerald-400">{catAuthCount}/{catImages.length}</strong></span>
              </div>
              <div className="grid grid-cols-3 gap-1">
                <button onClick={() => guardUnsavedChanges(() => setStatusFilter('all'))} className={`py-1 rounded text-[11px] border ${statusFilter === 'all' ? 'bg-emerald-700 border-emerald-500 text-white' : 'bg-slate-950 border-slate-800 text-slate-400'}`}>
                  All ({catImages.length})
                </button>
                <button onClick={() => guardUnsavedChanges(() => setStatusFilter('annotated'))} className={`py-1 rounded text-[11px] border ${statusFilter === 'annotated' ? 'bg-emerald-700 border-emerald-500 text-white' : 'bg-slate-950 border-slate-800 text-slate-400'}`}>
                  Saved ({savedCount})
                </button>
                <button onClick={() => guardUnsavedChanges(() => setStatusFilter('unannotated'))} className={`py-1 rounded text-[11px] border ${statusFilter === 'unannotated' ? 'bg-emerald-700 border-emerald-500 text-white' : 'bg-slate-950 border-slate-800 text-slate-400'}`}>
                  Pending ({pendingCount})
                </button>
              </div>
              <select
                value={selectedImage?.relative_path || ''}
                onChange={(e) => {
                  const found = filteredImages.find((im) => im.relative_path === e.target.value);
                  if (found) navigateToImage(found);
                }}
                className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-xs"
              >
                {filteredImages.map((im) => (
                  <option key={im.relative_path} value={im.relative_path}>
                    {im.file_name} ({im.box_count})
                  </option>
                ))}
              </select>
              <div className="grid grid-cols-2 gap-1">
                <button onClick={goPrev} className="py-1 bg-slate-800 hover:bg-slate-700 rounded">← Prev</button>
                <button onClick={goNext} className="py-1 bg-slate-800 hover:bg-slate-700 rounded">Next →</button>
              </div>
            </div>

            {/* IMAGE QUALITY */}
            <div className="space-y-1.5 bg-slate-900/70 p-2 rounded border border-slate-800">
              <div className="flex items-center justify-between">
                <span className="text-[10px] uppercase font-bold text-slate-400">IMAGE QUALITY</span>
                <span
                  className={`text-[10px] font-semibold px-1.5 py-0.5 rounded ${
                    imageQualityLabel
                      ? 'bg-emerald-950/70 text-emerald-400 border border-emerald-800/80'
                      : 'bg-amber-950/70 text-amber-400 border border-amber-800/80'
                  }`}
                >
                  {imageQualityLabel ? 'Complete' : 'Pending'}
                </span>
              </div>
              <div role="radiogroup" aria-label="Image Quality" className="grid grid-cols-3 gap-1">
                {IMAGE_QUALITY_OPTIONS.map((opt) => {
                  const active = imageQualityLabel === opt.value;
                  return (
                    <button
                      key={opt.value}
                      type="button"
                      role="radio"
                      aria-checked={active}
                      disabled={!selectedImage}
                      onClick={() => {
                        setImageQualityLabel(opt.value);
                        setMetaDirty(true);
                      }}
                      className={`py-1 px-1 rounded text-[10px] font-semibold border transition ${
                        active
                          ? 'bg-sky-600 border-sky-400 text-white'
                          : 'bg-slate-950 border-slate-800 text-slate-300 hover:bg-slate-800'
                      }`}
                    >
                      {opt.label}
                    </button>
                  );
                })}
              </div>
              {imageQualityLabel && (
                <div className="flex items-center justify-between text-[10px] text-slate-400">
                  <span>Selected: <strong className="text-sky-300">{imageQualityLabel}</strong></span>
                  <button
                    type="button"
                    onClick={() => {
                      setImageQualityLabel('');
                      setMetaDirty(true);
                    }}
                    className="text-slate-500 hover:text-slate-300 underline"
                  >
                    Clear
                  </button>
                </div>
              )}
            </div>

            {/* AUTHENTICITY GROUND TRUTH */}
            <div className="space-y-1.5 bg-slate-900/70 p-2 rounded border border-slate-800">
              <div className="flex items-center justify-between">
                <span className="text-[10px] uppercase font-bold text-slate-400">AUTHENTICITY GROUND TRUTH</span>
                <span
                  className={`text-[10px] font-semibold px-1.5 py-0.5 rounded ${
                    authenticityLabel
                      ? 'bg-emerald-950/70 text-emerald-400 border border-emerald-800/80'
                      : 'bg-amber-950/70 text-amber-400 border border-amber-800/80'
                  }`}
                >
                  {authenticityLabel ? 'Complete' : 'Pending'}
                </span>
              </div>
              {selectedImage && (
                <div className="text-[10px] text-slate-500 truncate" title={selectedImage.category}>
                  Folder: <span className="font-mono text-slate-400">{selectedImage.category}</span> (not auto-verified)
                </div>
              )}
              <select
                aria-label="Authenticity Ground Truth Label"
                disabled={!selectedImage}
                value={authenticityLabel}
                onChange={(e) => {
                  const val = e.target.value as AuthenticityLabel;
                  setAuthenticityLabel(val);
                  setMetaDirty(true);
                }}
                className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-xs"
              >
                <option value="">-- Select Authenticity Label --</option>
                {AUTHENTICITY_OPTIONS.map((lbl) => (
                  <option key={lbl} value={lbl}>
                    {lbl}
                  </option>
                ))}
              </select>
              <div>
                <label className="block text-[9px] uppercase text-slate-500 mb-0.5">Verification Status</label>
                <select
                  aria-label="Verification Status"
                  disabled={!selectedImage}
                  value={verificationStatus}
                  onChange={(e) => {
                    setVerificationStatus(e.target.value as VerificationStatus);
                    setMetaDirty(true);
                  }}
                  className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-xs"
                >
                  {VERIFICATION_STATUS_OPTIONS.map((st) => (
                    <option key={st} value={st}>
                      {st}
                    </option>
                  ))}
                </select>
              </div>
              <textarea
                disabled={!selectedImage}
                value={metaNotes}
                onChange={(e) => {
                  setMetaNotes(e.target.value);
                  setMetaDirty(true);
                }}
                placeholder="Verification / quality notes (optional)..."
                rows={2}
                className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-[11px]"
              />
              {(authenticityLabel === 'AUTHENTIC' || authenticityLabel === 'COUNTERFEIT') &&
                verificationStatus !== 'VERIFIED' && (
                  <div className="text-[10px] text-amber-300 bg-amber-950/60 border border-amber-700/70 rounded px-2 py-1">
                    Requires human confirmation: set Verification to <strong>VERIFIED</strong> to save {authenticityLabel}.
                  </div>
                )}
              <div className="flex items-center justify-between gap-1.5 pt-0.5">
                <span className="text-[9px] text-slate-500 font-mono truncate">
                  {metaTimestamp ? `Saved: ${metaTimestamp}` : 'Not saved yet'}
                </span>
                <button
                  type="button"
                  disabled={!selectedImage || isSavingMeta}
                  onClick={() => handleSaveMetadata(false)}
                  className="px-2 py-1 rounded bg-sky-700 hover:bg-sky-600 disabled:opacity-50 text-white text-[10px] font-semibold shrink-0"
                >
                  {isSavingMeta ? 'Saving...' : metaDirty ? 'Save Labels *' : 'Save Labels'}
                </button>
              </div>
            </div>

            {/* Counterpart Sync */}
            <div className="space-y-1.5 bg-slate-900/70 p-2 rounded border border-slate-800">
              <div className="flex justify-between items-center">
                <span className="text-[10px] uppercase font-bold text-slate-400">Counterpart Sync</span>
                <button
                  onClick={() => {
                    const cat = categoryFilter !== 'All' ? categoryFilter : (categories[0] || 'certificate_of_indigency');
                    setBatchCategory(cat);
                    setShowBatchModal(true);
                    loadBatchSummary(cat, batchDirection);
                  }}
                  className="text-[10px] text-sky-400 hover:underline"
                >
                  Batch Transfer
                </button>
              </div>
              {counterpart.has_counterpart ? (
                <button onClick={handleSingleCounterpartSync} className="w-full py-1 bg-sky-700 hover:bg-sky-600 text-white rounded text-[11px]">
                  Sync → {counterpart.counterpart_name}
                </button>
              ) : (
                <div className="text-[10px] text-slate-500">No physical/scan counterpart detected</div>
              )}
            </div>

            {/* Active Label & Classes Palette */}
            <div className="space-y-1.5 bg-slate-900/70 p-2 rounded border border-slate-800">
              <div className="flex justify-between items-center">
                <span className="text-[10px] uppercase font-bold text-slate-400">Classes Palette</span>
                <span className="text-[10px] text-emerald-400 font-mono truncate max-w-[160px]">{activeLabel}</span>
              </div>
              <input value={classSearch} onChange={(e) => setClassSearch(e.target.value)} placeholder="Search classes..." className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-xs" />
              <div className="flex flex-wrap gap-1 max-h-28 overflow-y-auto">
                {filteredLabels.map((lbl) => (
                  <button
                    key={lbl}
                    onClick={() => {
                      const low = lbl.toLowerCase();
                      const inferredBoxType =
                        low.includes('thumbmark') || low.includes('fingerprint')
                          ? 'THUMBMARK'
                          : low.includes('seal')
                            ? 'SEAL'
                            : low.includes('stamp')
                              ? 'STAMP'
                              : low.includes('logo')
                                ? 'LOGO'
                                : low.includes('signature') || low.endsWith('_sign') || low.startsWith('sign_') || low === 'sign'
                                  ? 'SIGNATURE'
                                  : 'FORM_SECTION';
                      setActiveLabel(lbl);
                      setActiveBoxType(inferredBoxType);
                      if (selectedIndices.length > 0) {
                        pushHistory(
                          boxes.map((b, i) =>
                            selectedIndices.includes(i)
                              ? { ...b, label: lbl, box_type: inferredBoxType }
                              : b
                          )
                        );
                      }
                    }}
                    className={`px-1.5 py-0.5 rounded text-[10px] border ${activeLabel === lbl ? 'bg-emerald-600 border-emerald-400 text-white font-semibold' : 'bg-slate-950 border-slate-800 text-slate-300'}`}
                  >
                    {lbl}
                  </button>
                ))}
              </div>
              <div className="flex gap-1">
                <input value={newClassInput} onChange={(e) => setNewClassInput(e.target.value)} placeholder="Add new class..." className="flex-1 bg-slate-950 border border-slate-700 rounded px-2 py-1 text-xs" />
                <button onClick={handleAddClass} className="px-2 py-1 bg-slate-800 hover:bg-slate-700 rounded">+</button>
              </div>
            </div>

            {/* Box Types */}
            <div className="space-y-1.5 bg-slate-900/70 p-2 rounded border border-slate-800">
              <div className="text-[10px] uppercase font-bold text-slate-400">Box Type</div>
              <select value={activeBoxType} onChange={(e) => setActiveBoxType(e.target.value)} className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-xs">
                {boxTypes.map((bt) => (
                  <option key={bt.id} value={bt.id}>{bt.label}</option>
                ))}
              </select>
              <div className="flex gap-1">
                <input value={newBoxTypeInput} onChange={(e) => setNewBoxTypeInput(e.target.value)} placeholder="Add box type..." className="flex-1 bg-slate-950 border border-slate-700 rounded px-2 py-1 text-xs" />
                <button onClick={handleAddBoxType} className="px-2 py-1 bg-slate-800 hover:bg-slate-700 rounded">+</button>
              </div>
            </div>

            {/* Selected Box Editor (Class, Box Type, OCR, Notes) */}
            {selectedBox && primaryIdx !== null && (
              <div className="space-y-1.5 bg-slate-900/70 p-2 rounded border border-red-900/60">
                <div className="flex justify-between items-center">
                  <span className="text-[10px] uppercase font-bold text-red-400">
                    Selected Box #{primaryIdx + 1} ({selectedBox.w}x{selectedBox.h})
                  </span>
                  <button
                    onClick={() => {
                      pushHistory(boxes.filter((_, i) => !selectedIndices.includes(i)));
                      setSelectedIndices([]);
                    }}
                    className="text-[10px] px-1.5 py-0.5 bg-red-700 hover:bg-red-600 text-white rounded"
                  >
                    Delete ({selectedIndices.length})
                  </button>
                </div>
                <div className="grid grid-cols-2 gap-1">
                  <select
                    value={selectedBox.label}
                    onChange={(e) => {
                      const val = e.target.value;
                      const low = val.toLowerCase();
                      const inferredBoxType =
                        low.includes('thumbmark') || low.includes('fingerprint')
                          ? 'THUMBMARK'
                          : low.includes('seal')
                            ? 'SEAL'
                            : low.includes('stamp')
                              ? 'STAMP'
                              : low.includes('logo')
                                ? 'LOGO'
                                : low.includes('signature') || low.endsWith('_sign') || low.startsWith('sign_') || low === 'sign'
                                  ? 'SIGNATURE'
                                  : 'FORM_SECTION';
                      setActiveBoxType(inferredBoxType);
                      pushHistory(
                        boxes.map((b, i) =>
                          i === primaryIdx
                            ? { ...b, label: val, box_type: inferredBoxType }
                            : b
                        )
                      );
                    }}
                    className="bg-slate-950 border border-slate-700 rounded px-1.5 py-1 text-[11px]"
                  >
                    {labels.map((lbl) => (
                      <option key={lbl} value={lbl}>{lbl}</option>
                    ))}
                  </select>
                  <select
                    value={selectedBox.box_type}
                    onChange={(e) => {
                      const val = e.target.value;
                      pushHistory(boxes.map((b, i) => (i === primaryIdx ? { ...b, box_type: val } : b)));
                    }}
                    className="bg-slate-950 border border-slate-700 rounded px-1.5 py-1 text-[11px]"
                  >
                    {boxTypes.map((bt) => (
                      <option key={bt.id} value={bt.id}>{bt.label}</option>
                    ))}
                  </select>
                </div>
                <div className="flex gap-1.5 items-center">
                  <textarea
                    value={selectedBox.text}
                    onChange={(e) => {
                      setIsDirty(true);
                      setBoxes(boxes.map((b, i) => (i === primaryIdx ? { ...b, text: e.target.value } : b)));
                    }}
                    placeholder="OCR transcription..."
                    className="flex-1 bg-slate-950 border border-slate-700 rounded px-2 py-1 text-xs"
                    rows={2}
                  />
                  <button
                    type="button"
                    disabled={isOcrLoading}
                    onClick={() => {
                      if (primaryIdx !== null && boxes[primaryIdx]) {
                        triggerOcrForBox(boxes[primaryIdx], primaryIdx);
                      }
                    }}
                    title="Extract text using OCR on this box"
                    className="px-2 py-2 bg-sky-600 hover:bg-sky-500 disabled:opacity-50 text-white rounded font-bold text-xs flex flex-col items-center justify-center shrink-0"
                  >
                    <i className={`fa-solid ${isOcrLoading ? 'fa-spinner fa-spin' : 'fa-wand-magic-sparkles'}`} />
                    <span className="text-[9px] mt-0.5">OCR</span>
                  </button>
                </div>
                {hasMultilineTranscription(selectedBox.text, selectedBox.box_type) && (
                  <div className="rounded border border-rose-500/60 bg-rose-950/50 px-2 py-1.5 text-[11px] text-rose-200 flex items-center justify-between gap-2">
                    <span>⚠ Multiline transcription (newline / \n) blocked from single-line OCR export.</span>
                    <button
                      type="button"
                      onClick={handleAutoSplitLines}
                      disabled={isSplittingLines}
                      className="shrink-0 rounded bg-rose-600 hover:bg-rose-500 px-2 py-0.5 text-[10px] font-semibold text-white"
                    >
                      Split (Alt+S)
                    </button>
                  </div>
                )}
                <PolygonCropPreviewPanel
                  apiBase={API_BASE}
                  relativePath={selectedImage?.relative_path || ''}
                  selectedBox={selectedBox}
                  allBoxes={boxes}
                  onUpdateBox={(patch) => {
                    if (primaryIdx === null) return;
                    setIsDirty(true);
                    setBoxes(boxes.map((b, i) => (i === primaryIdx ? { ...b, ...patch } : b)));
                  }}
                  onFlagOverlaps={(flaggedIdx) => {
                    const fset = new Set(flaggedIdx);
                    setBoxes(boxes.map((b, i) => ({ ...b, overlap_flagged: fset.has(i) })));
                  }}
                  onAutoSplitLines={handleAutoSplitLines}
                  isSplittingLines={isSplittingLines}
                  splitLinePreviews={splitLinePreviews}
                />
                <CorrectionQueuePanel
                  apiBase={API_BASE}
                  refreshToken={queueRefreshToken}
                  activeFileName={selectedImage?.file_name || ''}
                  activeBoxIndex={primaryIdx}
                  autoAdvance={autoAdvanceQueue}
                  onToggleAutoAdvance={setAutoAdvanceQueue}
                  onSelectQueueItem={handleSelectQueueItem}
                  onQueueLoaded={(items) => {
                    queueItemsRef.current = items;
                  }}
                />
                <AutoFitPanel
                  hasSelectedBox={primaryIdx !== null && Boolean(selectedBox)}
                  hasAnyBoxes={boxes.length > 0}
                  isFitting={isAutoFitting}
                  paddingPx={autoFitPadding}
                  onPaddingChange={setAutoFitPadding}
                  snapEdges={autoFitSnapEdges}
                  onSnapEdgesChange={setAutoFitSnapEdges}
                  magnifierEnabled={magnifierEnabled}
                  onMagnifierToggle={setMagnifierEnabled}
                  magnifierZoom={magnifierZoom}
                  onMagnifierZoomChange={setMagnifierZoom}
                  magnifierPos={magnifierPos}
                  imgRef={imgRef}
                  pendingPreviews={autoFitPreviews}
                  canReset={preAutoFitSnapshot !== null}
                  onAutoFitSelected={handleAutoFitSelected}
                  onAutoFitAll={handleAutoFitAll}
                  onApplyPreviews={handleApplyAutoFit}
                  onDiscardPreviews={handleDiscardAutoFit}
                  onResetOriginal={handleResetPreAutoFit}
                  onUndo={handleUndo}
                />
                {selectedBox && (() => {
                  const lbl = `${selectedBox.label} ${selectedBox.box_type}`.toLowerCase();
                  const elemType: 'signature' | 'stamp' | 'seal' | 'logo' | null =
                    /signature|sign\b/.test(lbl) ? 'signature'
                    : /stamp/.test(lbl) ? 'stamp'
                    : /seal/.test(lbl) ? 'seal'
                    : /logo|emblem|crest/.test(lbl) ? 'logo'
                    : null;
                  if (!elemType) return null;
                  return (
                    <AnnotatorV3SignaturePanel
                      apiBase={API_BASE}
                      elementType={elemType}
                      fileName={selectedImage?.file_name || ''}
                      relativePath={selectedImage?.relative_path || ''}
                      boxIndex={primaryIdx}
                      selectedBox={selectedBox}
                      printedBoxes={boxes
                        .filter((b, i) => i !== primaryIdx && !/signature|stamp|seal|logo/i.test(`${b.label} ${b.box_type}`))
                        .map((b) => ({ x: b.x, y: b.y, w: b.w, h: b.h }))}
                      onMaskSaved={() => {
                        setMaskRefreshKey((k) => k + 1);
                        setQueueRefreshToken((t) => t + 1);
                        if (autoAdvanceQueue && queueItemsRef.current.length > 0) {
                          const list = queueItemsRef.current;
                          const cur = list.findIndex(
                            (it) =>
                              it.source_document.toLowerCase() === (selectedImage?.file_name || '').toLowerCase() &&
                              it.box_index === primaryIdx
                          );
                          const start = cur >= 0 ? (cur + 1) % list.length : 0;
                          for (let s = 0; s < list.length; s++) {
                            const cand = list[(start + s) % list.length];
                            if (
                              !cand.is_completed &&
                              !(
                                cand.source_document.toLowerCase() === (selectedImage?.file_name || '').toLowerCase() &&
                                cand.box_index === primaryIdx
                              )
                            ) {
                              handleSelectQueueItem(cand);
                              break;
                            }
                          }
                        }
                      }}
                    />
                  );
                })()}
                <div className="flex flex-wrap gap-1">
                  {['[✓]', '[ ]', '[signature]', '[seal]', '[stamp]', '[thumbmark]', '[logo]'].map((tok) => (
                    <button
                      key={tok}
                      onClick={() => {
                        const tokenBoxTypeMap: Record<string, string> = {
                          '[signature]': 'SIGNATURE',
                          '[seal]': 'SEAL',
                          '[stamp]': 'STAMP',
                          '[thumbmark]': 'THUMBMARK',
                          '[logo]': 'LOGO',
                          '[✓]': 'CHECKMARK_OR_CHECKBOX',
                          '[ ]': 'CHECKMARK_OR_CHECKBOX',
                        };
                        const nextBoxType = tokenBoxTypeMap[tok];
                        pushHistory(
                          boxes.map((b, i) =>
                            i === primaryIdx
                              ? { ...b, text: tok, ...(nextBoxType ? { box_type: nextBoxType } : {}) }
                              : b
                          )
                        );
                      }}
                      className="px-1.5 py-0.5 bg-slate-800 hover:bg-slate-700 rounded text-[10px]"
                    >
                      {tok}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Boxes List */}
            <div className="space-y-1 bg-slate-900/70 p-2 rounded border border-slate-800">
              <div className="text-[10px] uppercase font-bold text-slate-400">Bounding Boxes ({boxes.length})</div>
              <div className="max-h-32 overflow-y-auto space-y-1">
                {boxes.map((b, i) => (
                  <button
                    key={i}
                    onClick={() => setSelectedIndices([i])}
                    className={`w-full text-left px-2 py-1 rounded text-[11px] truncate ${selectedIndices.includes(i) ? 'bg-red-900/50 text-red-200' : 'bg-slate-950 text-slate-300 hover:bg-slate-800'}`}
                  >
                    #{i + 1} {b.label} [{b.w}x{b.h}]
                  </button>
                ))}
              </div>
            </div>

            {/* Export Settings */}
            <div className="space-y-1.5 bg-slate-900/70 p-2 rounded border border-slate-800">
              <div className="text-[10px] uppercase font-bold text-slate-400">Export Settings</div>
              <label className="flex items-center gap-2 text-[11px]">
                <input type="checkbox" checked={exportCsv} onChange={(e) => setExportCsv(e.target.checked)} />
                Detection CSV
              </label>
              <label className="flex items-center gap-2 text-[11px]">
                <input type="checkbox" checked={exportOcr} onChange={(e) => setExportOcr(e.target.checked)} />
                OCR Transcription CSV
              </label>
              <label className="flex items-center gap-2 text-[11px]">
                <input type="checkbox" checked={exportImg} onChange={(e) => setExportImg(e.target.checked)} />
                Render Annotated Visualization JPG
              </label>
              <div className="space-y-1 text-[10px] text-slate-400 pt-1">
                <div>
                  <div className="text-slate-500">Detection CSV:</div>
                  <div className="bg-slate-950 border border-slate-800 rounded px-1.5 py-0.5 font-mono truncate" title="data/interim/document_processing/ground_truth_annotations/text_detection_annotations.csv">
                    data/interim/document_processing/ground_truth_annotations/text_detection_annotations.csv
                  </div>
                </div>
                <div>
                  <div className="text-slate-500">OCR CSV:</div>
                  <div className="bg-slate-950 border border-slate-800 rounded px-1.5 py-0.5 font-mono truncate" title="data/interim/document_processing/ground_truth_annotations/ocr_transcription_annotations.csv">
                    data/interim/document_processing/ground_truth_annotations/ocr_transcription_annotations.csv
                  </div>
                </div>
                <div>
                  <div className="text-slate-500">Visualization Folder:</div>
                  <div className="bg-slate-950 border border-slate-800 rounded px-1.5 py-0.5 font-mono truncate" title="data/interim/document_processing/bounding_box_visualizations">
                    data/interim/document_processing/bounding_box_visualizations
                  </div>
                </div>
                <div>
                  <div className="text-slate-500">Quality &amp; Authenticity CSV:</div>
                  <div className="bg-slate-950 border border-slate-800 rounded px-1.5 py-0.5 font-mono truncate" title="data/interim/document_processing/ground_truth_annotations/image_quality_authenticity_annotations.csv">
                    data/interim/document_processing/ground_truth_annotations/image_quality_authenticity_annotations.csv
                  </div>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-1 pt-1">
                <a
                  href={`${API_BASE}/annotator/image_metadata/export`}
                  download="image_quality_authenticity_annotations.csv"
                  className="py-1 text-center bg-slate-800 hover:bg-slate-700 text-slate-200 rounded text-[10px] font-semibold"
                >
                  Export Labels CSV
                </a>
                <button
                  type="button"
                  onClick={() => importMetaInputRef.current?.click()}
                  className="py-1 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded text-[10px] font-semibold"
                >
                  Import Labels CSV
                </button>
                <input
                  ref={importMetaInputRef}
                  type="file"
                  accept=".csv,text/csv"
                  className="hidden"
                  onChange={handleImportMetadataCsv}
                />
              </div>
              <button onClick={handleSave} className="w-full py-2 bg-emerald-600 hover:bg-emerald-500 text-white font-bold rounded">
                Save & Export [Ctrl+S]
              </button>
            </div>
          </div>
        </aside>
        )}

        {/* Main Workspace */}
        <div className="flex-1 flex flex-col h-full min-w-0">
          {/* Top Toolbar */}
          <header className="bg-[#0f172a] border-b border-slate-800 px-3 py-1.5 flex flex-wrap items-center gap-1.5 shrink-0">
            <button
              onClick={() => setSidebarCollapsed((v) => !v)}
              className="px-2 py-1 bg-slate-800 hover:bg-slate-700 text-slate-100 rounded font-bold text-sm leading-none"
              title={sidebarCollapsed ? 'Expand Left Sidebar' : 'Collapse Left Sidebar'}
              aria-label="Toggle Left Sidebar"
            >
              ☰
            </button>
            <button onClick={() => setToolbarCollapsed((v) => !v)} className="px-2 py-1 bg-slate-800 hover:bg-slate-700 rounded" title="Collapse/Expand Toolbar">
              {toolbarCollapsed ? '▼' : '▲'}
            </button>
            {!toolbarCollapsed && (
              <>
                <button onClick={goPrev} className="px-2 py-1 bg-slate-800 hover:bg-slate-700 rounded">Prev</button>
                <button onClick={goNext} className="px-2 py-1 bg-slate-800 hover:bg-slate-700 rounded">Next</button>
                <div className="h-4 w-px bg-slate-700 mx-1" />
                <button onClick={() => setMode('draw')} className={`px-2 py-1 rounded ${mode === 'draw' ? 'bg-emerald-600 text-white' : 'bg-slate-800'}`}>Draw</button>
                <button onClick={() => setMode('drag')} className={`px-2 py-1 rounded ${mode === 'drag' ? 'bg-emerald-600 text-white' : 'bg-slate-800'}`}>Select/Move</button>
                <div className="h-4 w-px bg-slate-700 mx-1" />
                <button onClick={() => setZoom((z) => Math.max(0.25, z - 0.15))} className="px-2 py-1 bg-slate-800 rounded">-</button>
                <span className="px-1.5 font-mono">{Math.round(zoom * 100)}%</span>
                <button onClick={() => setZoom((z) => Math.min(3, z + 0.15))} className="px-2 py-1 bg-slate-800 rounded">+</button>
                <button onClick={() => setZoom(1)} className="px-2 py-1 bg-slate-800 rounded">Reset</button>
                <div className="h-4 w-px bg-slate-700 mx-1" />
                <button onClick={() => setShowBoxes((v) => !v)} className="px-2 py-1 bg-slate-800 rounded">{showBoxes ? 'Hide Boxes' : 'Show Boxes'}</button>
                <button onClick={() => setShowLabels((v) => !v)} className="px-2 py-1 bg-slate-800 rounded">{showLabels ? 'Hide Labels' : 'Show Labels'}</button>
                <div className="h-4 w-px bg-slate-700 mx-1" />
                <button onClick={handleUndo} className="px-2 py-1 bg-slate-800 rounded">Undo</button>
                <button onClick={handleRedo} className="px-2 py-1 bg-slate-800 rounded">Redo</button>
                <button onClick={handleCopy} className="px-2 py-1 bg-slate-800 rounded">Copy</button>
                <button onClick={handlePaste} className="px-2 py-1 bg-slate-800 rounded">Paste</button>
                <div className="h-4 w-px bg-slate-700 mx-1" />
                <button
                  onClick={handleAutoSplitLines}
                  disabled={isSplittingLines || primaryIdx === null}
                  title="Auto Split Lines (Alt+S)"
                  className="px-2 py-1 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white rounded font-medium"
                >
                  {isSplittingLines ? 'Splitting...' : 'Auto Split Lines (Alt+S)'}
                </button>
                <button
                  onClick={() =>
                    setReviewMode((v) => {
                      const next = !v;
                      if (next) setSidebarCollapsed(true);
                      return next;
                    })
                  }
                  title="Open Full Document Annotation Review Workspace"
                  className={`px-2.5 py-1 rounded font-semibold ${
                    reviewMode ? 'bg-violet-600 text-white' : 'bg-violet-900/70 hover:bg-violet-700 text-violet-100'
                  }`}
                >
                  {reviewMode ? 'Exit Review Mode' : 'Review All Annotations'}
                </button>
              </>
            )}
            <div className="flex-1" />
            <button
              onClick={() => setAutoOcr((v) => !v)}
              className={`px-2 py-1 rounded font-medium flex items-center gap-1.5 transition-colors ${autoOcr ? 'bg-sky-600 text-white' : 'bg-slate-800 text-slate-400 hover:text-slate-200'
                }`}
              title="Auto-extract text via OCR immediately when a bounding box is drawn"
            >
              <i className="fa-solid fa-bolt text-xs" />
              <span>Auto OCR: {autoOcr ? 'ON' : 'OFF'}</span>
            </button>
            <button onClick={handleAiDetect} className="px-2.5 py-1 bg-amber-600 hover:bg-amber-500 text-white rounded font-semibold">AI Detect</button>
            <button onClick={handleSave} className="px-2.5 py-1 bg-emerald-600 hover:bg-emerald-500 text-white rounded font-semibold">
              {isDirty || metaDirty ? 'Save *' : 'Save'}
            </button>
          </header>

          {/* Central Canvas + Optional Full Document Review Split-View */}
          <div className="flex-1 flex min-h-0 overflow-hidden">
          <main
            ref={mainRef}
            onMouseDown={(e) => {
              if ((spaceHeldRef.current || e.button === 1 || e.button === 2) && mainRef.current && e.target === mainRef.current) {
                e.preventDefault();
                panStartRef.current = {
                  x: e.clientX,
                  y: e.clientY,
                  scrollLeft: mainRef.current.scrollLeft,
                  scrollTop: mainRef.current.scrollTop,
                };
                setCanvasCursor('grabbing');
              }
            }}
            onMouseMove={(e) => {
              if (panStartRef.current && mainRef.current) {
                mainRef.current.scrollLeft = panStartRef.current.scrollLeft - (e.clientX - panStartRef.current.x);
                mainRef.current.scrollTop = panStartRef.current.scrollTop - (e.clientY - panStartRef.current.y);
              }
            }}
            onMouseUp={() => {
              if (panStartRef.current) {
                panStartRef.current = null;
                setCanvasCursor(spaceHeldRef.current ? 'grab' : mode === 'draw' ? 'crosshair' : 'default');
              }
            }}
            onMouseLeave={() => {
              if (panStartRef.current) {
                panStartRef.current = null;
                setCanvasCursor(spaceHeldRef.current ? 'grab' : mode === 'draw' ? 'crosshair' : 'default');
              }
            }}
            onContextMenu={(e) => e.preventDefault()}
            className={`flex-1 bg-[#060913] overflow-auto flex p-4 ${spaceHeld ? 'cursor-grab' : ''}`}
          >
            {selectedImage ? (
              <>
                <img
                  key={selectedImage.relative_path}
                  ref={imgRef}
                  src={`${API_BASE}/annotator/image_file?path=${encodeURIComponent(selectedImage.relative_path)}`}
                  alt={selectedImage.file_name}
                  className="hidden"
                  onLoad={() => {
                    if (imgRef.current) {
                      setImgDims({ w: imgRef.current.naturalWidth, h: imgRef.current.naturalHeight });
                    }
                    redraw();
                  }}
                />
                <canvas
                  ref={canvasRef}
                  onMouseDown={handleMouseDown}
                  onMouseMove={handleMouseMove}
                  onMouseUp={handleMouseUp}
                  onContextMenu={(e) => e.preventDefault()}
                  style={{ cursor: spaceHeld ? 'grab' : canvasCursor }}
                  className="m-auto shrink-0 shadow-2xl border border-slate-800 bg-black"
                />
              </>
            ) : (
              <div className="m-auto text-slate-500">Select a document image from the left sidebar.</div>
            )}
          </main>
          {reviewMode && selectedImage && (
            <>
              <div
                onMouseDown={(e) => {
                  e.preventDefault();
                  const startX = e.clientX;
                  const startW = reviewPanelWidth;
                  const onMove = (ev: MouseEvent) => {
                    setReviewPanelWidth(Math.min(820, Math.max(360, startW - (ev.clientX - startX))));
                  };
                  const onUp = () => {
                    window.removeEventListener('mousemove', onMove);
                    window.removeEventListener('mouseup', onUp);
                  };
                  window.addEventListener('mousemove', onMove);
                  window.addEventListener('mouseup', onUp);
                }}
                title="Drag to resize Review Workspace"
                className="w-1.5 cursor-col-resize bg-slate-800 hover:bg-sky-500 shrink-0"
              />
              <div style={{ width: reviewPanelWidth }} className="shrink-0 h-full overflow-hidden">
                <FullDocumentReviewWorkspace
                  apiBase={API_BASE}
                  fileName={selectedImage.file_name}
                  relativePath={selectedImage.relative_path}
                  category={selectedImage.category}
                  boxes={boxes}
                  labels={labels}
                  boxTypes={boxTypes}
                  selectedIndex={primaryIdx}
                  saveState={isDirty && saveState === 'saved' ? 'unsaved' : saveState}
                  maskRefreshKey={maskRefreshKey}
                  onSelectIndex={(idx) => setSelectedIndices([idx])}
                  onUpdateBoxAt={(idx, patch) => {
                    setIsDirty(true);
                    setSaveState('unsaved');
                    setBoxes((prev) => prev.map((b, i) => (i === idx ? { ...b, ...patch } : b)));
                  }}
                  onDeleteBoxAt={(idx) => {
                    pushHistory(boxes.filter((_, i) => i !== idx));
                    setSelectedIndices([]);
                    setSaveState('unsaved');
                  }}
                  onBulkUpdateBoxes={(indices, updater) => {
                    const iset = new Set(indices);
                    pushHistory(boxes.map((b, i) => (iset.has(i) ? updater(b) : b)));
                    setSaveState('unsaved');
                  }}
                  onAutoSplitAt={(idx) => {
                    setSelectedIndices([idx]);
                    setTimeout(() => handleAutoSplitLines(), 30);
                  }}
                  onSaveAll={handleSave}
                  onPrevDoc={goPrev}
                  onNextDoc={goNext}
                  onReloadDoc={() => {
                    if (!selectedImage) return;
                    fetch(`${API_BASE}/annotator/boxes?file_name=${encodeURIComponent(selectedImage.file_name)}`)
                      .then((r) => r.json())
                      .then((d) => {
                        setBoxes(d.boxes || []);
                        setDocRevision(d.revision || '');
                        setIsDirty(false);
                        setSaveState('saved');
                      });
                  }}
                  onClose={() => setReviewMode(false)}
                />
              </div>
            </>
          )}
          </div>

          {/* Bottom Status Bar */}
          <footer className="bg-[#0f172a] border-t border-slate-800 px-3 py-1 flex items-center justify-between text-[11px] text-slate-400 shrink-0">
            <div>
              File: <span className="text-slate-200 font-mono">{selectedImage?.file_name || 'None'}</span> | Category:{' '}
              <span className="text-emerald-400">{selectedImage?.category || '-'}</span> | Dims:{' '}
              <span className="text-slate-300 font-mono">{imgDims.w}x{imgDims.h}</span>
            </div>
            <div className="text-slate-300">{statusMsg}</div>
          </footer>
        </div>

        {/* Batch Counterpart Transfer Modal */}
        {showBatchModal && (
          <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50">
            <div className="bg-[#0f172a] border border-slate-700 rounded-lg p-4 w-[420px] space-y-3">
              <div className="flex justify-between items-center">
                <h3 className="font-bold text-sm text-sky-400">Batch Counterpart Transfer</h3>
                <button onClick={() => setShowBatchModal(false)} className="text-slate-400 hover:text-white">✕</button>
              </div>
              <div className="space-y-2">
                <label className="block text-[11px] text-slate-400">Category</label>
                <select
                  value={batchCategory}
                  onChange={(e) => {
                    setBatchCategory(e.target.value);
                    loadBatchSummary(e.target.value, batchDirection);
                  }}
                  className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-xs"
                >
                  {categories.map((c) => <option key={c} value={c}>{c}</option>)}
                </select>
                <label className="block text-[11px] text-slate-400">Direction</label>
                <select
                  value={batchDirection}
                  onChange={(e) => {
                    const d = e.target.value as 'physical_to_scan' | 'scan_to_physical';
                    setBatchDirection(d);
                    loadBatchSummary(batchCategory, d);
                  }}
                  className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-xs"
                >
                  <option value="physical_to_scan">Physical → Scan</option>
                  <option value="scan_to_physical">Scan → Physical</option>
                </select>
              </div>
              {batchSummary && (
                <div className="bg-slate-950 border border-slate-800 rounded p-2 text-[11px] space-y-1">
                  <div>Source files: {batchSummary.total_source_files} ({batchSummary.annotated_source_files} annotated)</div>
                  <div>Matched counterparts: {batchSummary.matched_counterparts}</div>
                  <div>Transferable files: {batchSummary.transferable_files_count}</div>
                  <div>Already annotated targets: {batchSummary.already_annotated_targets}</div>
                </div>
              )}
              <label className="flex items-center gap-2 text-[11px]">
                <input type="checkbox" checked={batchOverwrite} onChange={(e) => setBatchOverwrite(e.target.checked)} />
                Overwrite existing target annotations
              </label>
              <label className="flex items-center gap-2 text-[11px]">
                <input type="checkbox" checked={batchExportImg} onChange={(e) => setBatchExportImg(e.target.checked)} />
                Render visualization JPGs
              </label>
              <div className="flex justify-end gap-2 pt-2">
                <button onClick={() => setShowBatchModal(false)} className="px-3 py-1 bg-slate-800 rounded">Cancel</button>
                <button onClick={handleBatchTransfer} className="px-3 py-1 bg-sky-600 hover:bg-sky-500 text-white rounded font-semibold">Run Batch Transfer</button>
              </div>
            </div>
          </div>
        )}

        {/* Unsaved Changes Caution Modal */}
        {pendingNavAction && (
          <div className="fixed inset-0 bg-black/75 flex items-center justify-center z-50">
            <div className="bg-[#0f172a] border border-amber-500/60 rounded-lg p-4 w-[400px] shadow-2xl space-y-3">
              <div className="flex items-center gap-2 text-amber-400">
                <i className="fa-solid fa-triangle-exclamation text-base" />
                <h3 className="font-bold text-sm">Unsaved Changes — Save First</h3>
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">
                May mga pagbabago ka pa sa <span className="font-mono text-amber-300">{selectedImage?.file_name}</span> na hindi pa nase-save. I-save muna bago lumipat para hindi mawala ang annotations mo.
              </p>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  onClick={() => setPendingNavAction(null)}
                  className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded text-xs"
                >
                  Cancel
                </button>
                <button
                  onClick={() => {
                    const act = pendingNavAction;
                    setPendingNavAction(null);
                    setIsDirty(false);
                    setMetaDirty(false);
                    act();
                  }}
                  className="px-3 py-1.5 bg-red-700 hover:bg-red-600 text-white rounded text-xs font-semibold"
                >
                  Discard &amp; Switch
                </button>
                <button
                  onClick={async () => {
                    const act = pendingNavAction;
                    const ok = await handleSave();
                    if (ok) {
                      setPendingNavAction(null);
                      act();
                    }
                  }}
                  className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded text-xs font-semibold"
                >
                  Save First &amp; Switch
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    );
  }
