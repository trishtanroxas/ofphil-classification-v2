'use client';

import React, { useEffect, useMemo, useRef, useState } from 'react';

export interface ReviewBoxItem {
  x: number;
  y: number;
  w: number;
  h: number;
  label: string;
  box_type: string;
  text: string;
  notes?: string;
  annotation_id?: string;
  box_id?: number | string;
  geometry_type?: string;
  rotation_angle?: number;
  polygon_points?: [number, number][];
  overlap_flagged?: boolean;
  verified?: boolean;
}

interface CropPreviewEntry {
  index: number;
  annotation_id: string;
  crop_base64: string;
  crop_width: number;
  crop_height: number;
  geometry_type: string;
}

interface ValidationIssue {
  annotation_id: string;
  box_index: number;
  issue_type: string;
  short_label: string;
  severity: 'error' | 'warning';
  current_value: string;
  suggested_correction: string;
  evidence: string;
  requires_verification: boolean;
  auto_fixable: boolean;
}

interface ValidationSummary {
  total: number;
  passed: number;
  review: number;
  errors: number;
  auto_fixable: number;
}

type FilterKey =
  | 'all'
  | 'printed'
  | 'handwritten'
  | 'signature'
  | 'stamp'
  | 'seal'
  | 'logo'
  | 'missing_gt'
  | 'multiline';

interface Props {
  apiBase: string;
  fileName: string;
  relativePath: string;
  category: string;
  boxes: ReviewBoxItem[];
  labels: string[];
  boxTypes: { id: string; label: string }[];
  selectedIndex: number | null;
  saveState: 'saved' | 'saving' | 'unsaved' | 'conflict' | 'failed';
  maskRefreshKey?: number;
  onSelectIndex: (idx: number) => void;
  onUpdateBoxAt: (idx: number, patch: Partial<ReviewBoxItem>) => void;
  onDeleteBoxAt: (idx: number) => void;
  onBulkUpdateBoxes: (indices: number[], updater: (b: ReviewBoxItem) => ReviewBoxItem) => void;
  onAutoSplitAt: (idx: number) => void;
  onSaveAll: () => Promise<boolean>;
  onPrevDoc: () => void;
  onNextDoc: () => void;
  onReloadDoc: () => void;
  onClose: () => void;
}

const VISUAL_TYPES = new Set(['SIGNATURE', 'SEAL', 'STAMP', 'STAMP_OR_SEAL', 'LOGO', 'THUMBMARK', 'CHECKMARK_OR_CHECKBOX']);

const UNICODE_NORM_MAP: Record<string, string> = {
  'ᵗ': 't', 'ʰ': 'h', 'ˢ': 's', 'ⁿ': 'n', 'ᵈ': 'd', 'ʳ': 'r',
  'ᵀ': 'T', 'ᴴ': 'H', '‘': "'", '’': "'", '“': '"', '”': '"',
  '\u00A0': ' ', '–': '-', '—': '-',
};

function normalizeUnicode(txt: string): string {
  return txt
    .replace(/[\u200B-\u200F\uFEFF]/g, '')
    .replace(/[ᵗʰˢⁿᵈʳᵀᴴ‘’“”\u00A0–—]/g, (ch) => UNICODE_NORM_MAP[ch] ?? ch)
    .replace(/[ \t]{2,}/g, ' ')
    .trim();
}

function isMultilineText(txt: string, bt: string): boolean {
  if (!txt || VISUAL_TYPES.has((bt || '').toUpperCase())) return false;
  return /(\\r\\n|\\n|\\r|\r\n|\n|\r)/.test(txt);
}

export function FullDocumentReviewWorkspace({
  apiBase,
  fileName,
  relativePath,
  category,
  boxes,
  labels,
  boxTypes,
  selectedIndex,
  saveState,
  maskRefreshKey = 0,
  onSelectIndex,
  onUpdateBoxAt,
  onDeleteBoxAt,
  onBulkUpdateBoxes,
  onAutoSplitAt,
  onSaveAll,
  onPrevDoc,
  onNextDoc,
  onReloadDoc,
  onClose,
}: Props) {
  const [previews, setPreviews] = useState<Record<number, CropPreviewEntry>>({});
  const [loadingPreviews, setLoadingPreviews] = useState(false);
  const [filter, setFilter] = useState<FilterKey>('all');
  const [search, setSearch] = useState('');
  const [checked, setChecked] = useState<Set<number>>(new Set());
  const [bulkClass, setBulkClass] = useState('');
  const [bulkBoxType, setBulkBoxType] = useState('');
  const [enlargedSrc, setEnlargedSrc] = useState<{ src: string; title: string } | null>(null);
  const [ocrSuggestions, setOcrSuggestions] = useState<Record<number, string>>({});
  const [ocrBusyIdx, setOcrBusyIdx] = useState<number | null>(null);
  const [ocrAllBusy, setOcrAllBusy] = useState(false);
  const [openPaletteIdx, setOpenPaletteIdx] = useState<number | null>(null);
  const [paletteSearch, setPaletteSearch] = useState('');
  const [validating, setValidating] = useState(false);
  const [valSummary, setValSummary] = useState<ValidationSummary | null>(null);
  const [valIssues, setValIssues] = useState<ValidationIssue[]>([]);
  const [issuesOnly, setIssuesOnly] = useState(false);
  const [openDetailsIdx, setOpenDetailsIdx] = useState<number | null>(null);
  const [savedMasks, setSavedMasks] = useState<Record<number, boolean>>({});

  const cardRefs = useRef<Record<number, HTMLDivElement | null>>({});

  // Batched geometry-aware crop preview fetch (cancels stale requests on doc switch)
  useEffect(() => {
    if (!relativePath || boxes.length === 0) {
      setPreviews({});
      return;
    }
    const controller = new AbortController();
    setLoadingPreviews(true);
    fetch(`${apiBase}/annotator/batch_crop_previews`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      signal: controller.signal,
      body: JSON.stringify({ relative_path: relativePath, boxes }),
    })
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (!data || !Array.isArray(data.previews)) return;
        const map: Record<number, CropPreviewEntry> = {};
        for (const p of data.previews) map[p.index] = p;
        setPreviews(map);
      })
      .catch(() => {})
      .finally(() => setLoadingPreviews(false));

    return () => controller.abort();
  }, [apiBase, relativePath, boxes.length]);

  // Check saved segmentation mask status for all visual-element cards in parallel
  useEffect(() => {
    if (!fileName || boxes.length === 0) {
      setSavedMasks({});
      return;
    }
    let cancelled = false;
    const visualItems = boxes
      .map((b, idx) => {
        const combined = `${b.label || ''} ${b.box_type || ''}`.toLowerCase();
        const elemType = /signature|sign\b/.test(combined)
          ? 'signature'
          : /stamp/.test(combined)
            ? 'stamp'
            : /seal/.test(combined)
              ? 'seal'
              : /logo/.test(combined)
                ? 'logo'
                : null;
        return elemType ? { idx, elemType } : null;
      })
      .filter((x): x is { idx: number; elemType: string } => x !== null);

    if (visualItems.length === 0) {
      setSavedMasks({});
      return;
    }

    Promise.all(
      visualItems.map(async ({ idx, elemType }) => {
        try {
          const r = await fetch(
            `${apiBase}/annotations/element/saved-mask?element_type=${encodeURIComponent(elemType)}&file_name=${encodeURIComponent(fileName)}&box_index=${idx}`
          );
          if (!r.ok) return [idx, false] as const;
          const d = await r.json();
          return [idx, Boolean(d?.exists)] as const;
        } catch {
          return [idx, false] as const;
        }
      })
    ).then((pairs) => {
      if (cancelled) return;
      const map: Record<number, boolean> = {};
      for (const [idx, exists] of pairs) map[idx] = exists;
      setSavedMasks(map);
    });

    return () => {
      cancelled = true;
    };
  }, [apiBase, fileName, boxes.length, maskRefreshKey]);

  // Reset per-doc transient state on document switch
  useEffect(() => {
    setChecked(new Set());
    setOcrSuggestions({});
    setEnlargedSrc(null);
    setValSummary(null);
    setValIssues([]);
    setIssuesOnly(false);
    setOpenDetailsIdx(null);
  }, [fileName]);

  const handleCheckAll = async () => {
    if (!fileName || boxes.length === 0) return;
    setValidating(true);
    try {
      const res = await fetch(`${apiBase}/annotations/validate-document`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          file_name: fileName,
          relative_path: relativePath,
          boxes,
          run_ocr: true,
        }),
      });
      if (!res.ok) return;
      const data = await res.json();
      setValSummary(data.summary || null);
      setValIssues(Array.isArray(data.issues) ? data.issues : []);
    } finally {
      setValidating(false);
    }
  };

  const handleFixSafe = () => {
    const safeIssues = valIssues.filter((i) => i.auto_fixable && i.box_index >= 0 && i.suggested_correction);
    if (safeIssues.length === 0) return;
    const patchMap = new Map<number, string>();
    for (const iss of safeIssues) patchMap.set(iss.box_index, iss.suggested_correction);
    onBulkUpdateBoxes(Array.from(patchMap.keys()), (b) => b);
    for (const [idx, corr] of patchMap.entries()) {
      onUpdateBoxAt(idx, { text: corr });
    }
    setValIssues((prev) => prev.filter((i) => !i.auto_fixable));
  };

  const issuesByBox = useMemo(() => {
    const map: Record<number, ValidationIssue[]> = {};
    for (const iss of valIssues) {
      if (iss.box_index < 0) continue;
      if (!map[iss.box_index]) map[iss.box_index] = [];
      map[iss.box_index].push(iss);
    }
    return map;
  }, [valIssues]);

  // Scroll review panel to selected card when canvas box is clicked
  useEffect(() => {
    if (selectedIndex !== null && cardRefs.current[selectedIndex]) {
      cardRefs.current[selectedIndex]?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }, [selectedIndex]);

  const filteredIndices = useMemo(() => {
    const q = search.trim().toLowerCase();
    return boxes
      .map((b, i) => ({ b, i }))
      .filter(({ b, i }) => {
        if (issuesOnly && !(issuesByBox[i] && issuesByBox[i].length > 0)) return false;
        const bt = (b.box_type || 'FORM_SECTION').toUpperCase();
        if (filter === 'printed' && bt !== 'FORM_SECTION' && bt !== 'TABLE_CELL') return false;
        if (filter === 'handwritten' && bt !== 'HANDWRITTEN_ENTRY') return false;
        if (filter === 'signature' && bt !== 'SIGNATURE') return false;
        if (filter === 'stamp' && bt !== 'STAMP') return false;
        if (filter === 'seal' && bt !== 'SEAL' && bt !== 'STAMP_OR_SEAL') return false;
        if (filter === 'logo' && bt !== 'LOGO') return false;
        if (filter === 'missing_gt' && (VISUAL_TYPES.has(bt) || (b.text || '').trim() !== '')) return false;
        if (filter === 'multiline' && !isMultilineText(b.text, bt)) return false;
        if (q) {
          const hay = `${b.label} ${b.text} ${b.box_type} ${b.annotation_id || ''}`.toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      })
      .map(({ i }) => i);
  }, [boxes, filter, search, issuesOnly, issuesByBox]);

  // Review Mode keyboard shortcuts
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && enlargedSrc) {
        e.preventDefault();
        setEnlargedSrc(null);
        return;
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
        e.preventDefault();
        return; // Handled globally by page.tsx (Save & Next)
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'q') {
        e.preventDefault();
        return; // Handled globally by page.tsx (Save & Prev)
      }
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        e.preventDefault();
        onSaveAll().then((ok) => {
          if (ok && filteredIndices.length > 0) {
            const curPos = selectedIndex !== null ? filteredIndices.indexOf(selectedIndex) : -1;
            const nextIdx = filteredIndices[Math.min(filteredIndices.length - 1, curPos + 1)];
            if (nextIdx !== undefined) onSelectIndex(nextIdx);
          }
        });
        return;
      }
      if (e.altKey && e.key === 'ArrowDown') {
        e.preventDefault();
        if (filteredIndices.length === 0) return;
        const curPos = selectedIndex !== null ? filteredIndices.indexOf(selectedIndex) : -1;
        onSelectIndex(filteredIndices[Math.min(filteredIndices.length - 1, curPos + 1)]);
      } else if (e.altKey && e.key === 'ArrowUp') {
        e.preventDefault();
        if (filteredIndices.length === 0) return;
        const curPos = selectedIndex !== null ? filteredIndices.indexOf(selectedIndex) : 1;
        onSelectIndex(filteredIndices[Math.max(0, curPos - 1)]);
      } else if (e.altKey && e.key === 'ArrowLeft') {
        e.preventDefault();
        onPrevDoc();
      } else if (e.altKey && e.key === 'ArrowRight') {
        e.preventDefault();
        onNextDoc();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [enlargedSrc, filteredIndices, selectedIndex, onSaveAll, onSelectIndex, onPrevDoc, onNextDoc]);

  const requestOcrSuggestion = async (idx: number) => {
    const b = boxes[idx];
    if (!b || !relativePath) return;
    setOcrBusyIdx(idx);
    try {
      const res = await fetch(`${apiBase}/annotator/ocr_extract_box`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ relative_path: relativePath, x: b.x, y: b.y, w: b.w, h: b.h }),
      });
      if (!res.ok) return;
      const data = await res.json();
      if (data.text !== undefined) {
        setOcrSuggestions((prev) => ({ ...prev, [idx]: String(data.text || '') }));
      }
    } finally {
      setOcrBusyIdx(null);
    }
  };

  const requestOcrForAllVisible = async () => {
    setOcrAllBusy(true);
    try {
      for (const idx of filteredIndices) {
        const bt = (boxes[idx]?.box_type || 'FORM_SECTION').toUpperCase();
        if (VISUAL_TYPES.has(bt)) continue;
        await requestOcrSuggestion(idx);
      }
    } finally {
      setOcrAllBusy(false);
    }
  };

  const saveBadge = {
    saved: { text: 'Saved', cls: 'bg-emerald-900/70 text-emerald-200 border-emerald-600/50' },
    saving: { text: 'Saving…', cls: 'bg-sky-900/70 text-sky-200 border-sky-600/50' },
    unsaved: { text: 'Unsaved Changes', cls: 'bg-amber-900/70 text-amber-200 border-amber-600/50' },
    conflict: { text: 'Revision Conflict', cls: 'bg-rose-900/80 text-rose-200 border-rose-500' },
    failed: { text: 'Save Failed', cls: 'bg-rose-900/80 text-rose-200 border-rose-500' },
  }[saveState];

  return (
    <div className="flex flex-col h-full bg-slate-950 border-l border-slate-800 text-slate-100">
      <datalist id="review-class-list">
        {labels.map((l) => (
          <option key={l} value={l} />
        ))}
      </datalist>

      {/* Compact Top Header */}
      <div className="px-3 py-2 border-b border-slate-800 bg-slate-900/90 space-y-1.5">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-1.5 min-w-0">
            <span className="text-xs font-bold text-sky-300 truncate">{fileName}</span>
            <span className={`px-1.5 py-0.5 text-[10px] rounded border shrink-0 ${saveBadge.cls}`}>{saveBadge.text}</span>
            {valSummary && (
              <span className="text-[10px] text-slate-300 shrink-0">
                <span className="text-emerald-400">✓{valSummary.passed}</span>{' '}
                <span className="text-amber-300">⚠{valSummary.review}</span>{' '}
                <span className="text-rose-400">✕{valSummary.errors}</span>
              </span>
            )}
          </div>
          <div className="flex items-center gap-1 shrink-0">
            <button
              type="button"
              onClick={handleCheckAll}
              disabled={validating}
              className="px-2 py-1 text-[10px] rounded bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-semibold"
            >
              {validating ? 'Checking…' : 'Check All'}
            </button>
            <button
              type="button"
              onClick={handleFixSafe}
              disabled={!valIssues.some((i) => i.auto_fixable)}
              className="px-2 py-1 text-[10px] rounded bg-teal-700 hover:bg-teal-600 disabled:opacity-40 text-white font-semibold"
            >
              Fix Safe
            </button>
            <button
              type="button"
              onClick={() => setIssuesOnly((v) => !v)}
              className={`px-2 py-1 text-[10px] rounded font-semibold ${
                issuesOnly ? 'bg-amber-600 text-white' : 'bg-slate-800 hover:bg-slate-700 text-slate-200'
              }`}
            >
              Issues Only
            </button>
            {saveState === 'conflict' && (
              <button
                type="button"
                onClick={onReloadDoc}
                className="px-2 py-1 text-[10px] rounded bg-rose-600 hover:bg-rose-500 text-white font-semibold"
              >
                Reload
              </button>
            )}
            <button
              type="button"
              onClick={onClose}
              className="px-2 py-1 text-[10px] rounded bg-slate-800 hover:bg-slate-700 text-slate-200"
            >
              Exit
            </button>
          </div>
        </div>
      </div>

      {/* Filters & Search */}
      <div className="px-3 py-2 border-b border-slate-800 bg-slate-900/50 space-y-1.5">
        <div className="flex flex-wrap gap-1">
          {([
            ['all', 'All'],
            ['printed', 'Printed'],
            ['handwritten', 'Handwritten'],
            ['signature', 'Signature'],
            ['stamp', 'Stamp'],
            ['seal', 'Seal'],
            ['logo', 'Logo'],
            ['missing_gt', 'Missing GT'],
            ['multiline', 'Multiline'],
          ] as [FilterKey, string][]).map(([k, lbl]) => (
            <button
              key={k}
              type="button"
              onClick={() => setFilter(k)}
              className={`px-2 py-0.5 rounded text-[10px] font-medium ${
                filter === k ? 'bg-indigo-600 text-white' : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
              }`}
            >
              {lbl}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-1.5">
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search class, transcription, or annotation ID..."
            className="flex-1 bg-slate-950 border border-slate-700 rounded px-2 py-1 text-[11px]"
          />
          <span className="text-[10px] text-slate-400 shrink-0">{filteredIndices.length} shown</span>
        </div>

        {/* Bulk Actions Bar when items checked */}
        {checked.size > 0 && (
          <div className="flex flex-wrap items-center gap-1.5 pt-1 border-t border-slate-800 text-[10px]">
            <span className="font-semibold text-indigo-300">{checked.size} selected:</span>
            <input
              list="review-class-list"
              value={bulkClass}
              onChange={(e) => setBulkClass(e.target.value)}
              placeholder="Set class..."
              className="w-28 bg-slate-950 border border-slate-700 rounded px-1.5 py-0.5"
            />
            <button
              type="button"
              onClick={() => {
                if (!bulkClass.trim()) return;
                onBulkUpdateBoxes(Array.from(checked), (b) => ({ ...b, label: bulkClass.trim() }));
                setBulkClass('');
              }}
              className="px-1.5 py-0.5 rounded bg-indigo-600 text-white"
            >
              Apply Class
            </button>
            <select
              value={bulkBoxType}
              onChange={(e) => setBulkBoxType(e.target.value)}
              className="bg-slate-950 border border-slate-700 rounded px-1 py-0.5"
            >
              <option value="">Box type…</option>
              {boxTypes.map((bt) => (
                <option key={bt.id} value={bt.id}>{bt.id}</option>
              ))}
            </select>
            <button
              type="button"
              onClick={() => {
                if (!bulkBoxType) return;
                onBulkUpdateBoxes(Array.from(checked), (b) => ({ ...b, box_type: bulkBoxType }));
                setBulkBoxType('');
              }}
              className="px-1.5 py-0.5 rounded bg-indigo-600 text-white"
            >
              Apply Type
            </button>
            <button
              type="button"
              onClick={() =>
                onBulkUpdateBoxes(Array.from(checked), (b) => ({ ...b, text: normalizeUnicode(b.text || '') }))
              }
              className="px-1.5 py-0.5 rounded bg-teal-700 hover:bg-teal-600 text-white"
            >
              Normalize Unicode
            </button>
            <button
              type="button"
              onClick={() => setChecked(new Set())}
              className="px-1.5 py-0.5 rounded bg-slate-800 text-slate-300"
            >
              Clear
            </button>
          </div>
        )}
      </div>

      {/* Scrollable Annotation Cards */}
      <div className="flex-1 overflow-y-auto p-2.5 space-y-2">
        {filteredIndices.map((idx) => {
          const b = boxes[idx];
          const bt = (b.box_type || 'FORM_SECTION').toUpperCase();
          const isVisual = VISUAL_TYPES.has(bt);
          const isSelected = selectedIndex === idx;
          const prev = previews[idx];
          const mlWarn = isMultilineText(b.text, bt);
          const ocrProp = ocrSuggestions[idx];
          const ocrRoute = isVisual
            ? 'Visual Element'
            : bt === 'HANDWRITTEN_ENTRY'
              ? 'PaddleOCR Handwritten'
              : 'PaddleOCR Printed';

          return (
            <div
              key={b.annotation_id || idx}
              ref={(el) => {
                cardRefs.current[idx] = el;
              }}
              onClick={() => onSelectIndex(idx)}
              className={`rounded-lg border p-2.5 space-y-2 transition-colors cursor-pointer ${
                isSelected
                  ? 'border-sky-500 bg-slate-900/95 ring-1 ring-sky-500/40'
                  : 'border-slate-800 bg-slate-900/60 hover:border-slate-700'
              }`}
            >
              {/* Compact Card Header */}
              <div className="flex items-center justify-between gap-1.5 text-[10px]">
                <div className="flex items-center gap-1.5 min-w-0 flex-wrap">
                  <input
                    type="checkbox"
                    checked={checked.has(idx)}
                    onClick={(e) => e.stopPropagation()}
                    onChange={(e) => {
                      const next = new Set(checked);
                      if (e.target.checked) next.add(idx);
                      else next.delete(idx);
                      setChecked(next);
                    }}
                    className="accent-indigo-500"
                  />
                  <span className="font-bold text-slate-200">#{idx + 1}</span>
                  {(issuesByBox[idx] || []).map((iss, k) => (
                    <span
                      key={k}
                      title={iss.evidence}
                      className={`px-1.5 py-0.5 rounded font-semibold ${
                        iss.severity === 'error'
                          ? 'bg-rose-900/80 text-rose-200'
                          : 'bg-amber-900/80 text-amber-200'
                      }`}
                    >
                      {iss.short_label}
                    </span>
                  ))}
                  {valSummary && !(issuesByBox[idx]?.length) && (
                    <span className="text-emerald-400 font-semibold">✓</span>
                  )}
                </div>
                <div className="flex items-center gap-1 shrink-0">
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      setOpenDetailsIdx(openDetailsIdx === idx ? null : idx);
                    }}
                    className="px-1.5 py-0.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300"
                  >
                    {openDetailsIdx === idx ? 'Hide' : 'Details'}
                  </button>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      if (window.confirm(`Delete annotation #${idx + 1} (${b.label})?`)) {
                        onDeleteBoxAt(idx);
                      }
                    }}
                    className="px-1.5 py-0.5 rounded bg-rose-900/60 hover:bg-rose-700 text-rose-200"
                  >
                    Del
                  </button>
                </div>
              </div>

              {openDetailsIdx === idx && (
                <div className="rounded bg-slate-950/90 border border-slate-800 px-2 py-1 text-[10px] text-slate-400 space-y-0.5">
                  <div>ID: <span className="font-mono text-slate-200">{b.annotation_id || `box_${idx + 1}`}</span> · Engine: <span className="text-slate-200">{ocrRoute}</span></div>
                  <div>Geometry: <span className="text-sky-300">{b.geometry_type || prev?.geometry_type || 'rect'}{b.rotation_angle ? ` (${b.rotation_angle.toFixed(1)}°)` : ''}</span></div>
                  {(issuesByBox[idx] || []).map((iss, k) => (
                    <div key={k} className="text-amber-300">• {iss.issue_type}: {iss.evidence}</div>
                  ))}
                </div>
              )}

              {/* Inline Accept/Ignore for Suggested Corrections */}
              {(issuesByBox[idx] || []).filter((iss) => iss.suggested_correction).map((iss, k) => (
                <div
                  key={k}
                  onClick={(e) => e.stopPropagation()}
                  className="rounded border border-amber-600/50 bg-amber-950/40 px-2 py-1 text-[10px] flex items-center justify-between gap-2"
                >
                  <span className="truncate text-amber-200">
                    Suggested ({iss.short_label}): <span className="font-mono text-white">{iss.suggested_correction}</span>
                  </span>
                  <div className="flex gap-1 shrink-0">
                    <button
                      type="button"
                      onClick={() => {
                        if (iss.issue_type === 'CLASS_MISMATCH') {
                          onUpdateBoxAt(idx, { label: iss.suggested_correction });
                        } else {
                          onUpdateBoxAt(idx, { text: iss.suggested_correction });
                        }
                        setValIssues((prev) => prev.filter((x) => x !== iss));
                      }}
                      className="px-1.5 py-0.5 rounded bg-emerald-600 text-white"
                    >
                      Accept
                    </button>
                    <button
                      type="button"
                      onClick={() => setValIssues((prev) => prev.filter((x) => x !== iss))}
                      className="px-1.5 py-0.5 rounded bg-slate-700 text-slate-200"
                    >
                      Ignore
                    </button>
                  </div>
                </div>
              ))}

              {/* Rectified Crop Preview */}
              {prev?.crop_base64 && (
                <div
                  onClick={(e) => {
                    e.stopPropagation();
                    setEnlargedSrc({ src: prev.crop_base64, title: `#${idx + 1} ${b.label} (${b.annotation_id || ''})` });
                  }}
                  title="Click to enlarge crop (Esc to close)"
                  className="rounded border border-slate-700 bg-slate-950 p-1 flex items-center justify-center max-h-24 overflow-hidden hover:border-sky-500"
                >
                  <img
                    src={prev.crop_base64}
                    alt={`Crop #${idx + 1}`}
                    loading="lazy"
                    className="max-h-20 max-w-full object-contain"
                  />
                </div>
              )}

              {/* Inline Semantic Class Palette + Box Type */}
              <div className="space-y-1.5 text-[11px]" onClick={(e) => e.stopPropagation()}>
                <div className="grid grid-cols-2 gap-1.5">
                  <button
                    type="button"
                    onClick={() => {
                      if (openPaletteIdx === idx) {
                        setOpenPaletteIdx(null);
                      } else {
                        setOpenPaletteIdx(idx);
                        setPaletteSearch('');
                      }
                    }}
                    className="bg-slate-950 border border-slate-700 hover:border-emerald-500 rounded px-2 py-1 text-left text-slate-100 flex items-center justify-between gap-1 truncate"
                    title="Click to open Classes Palette"
                  >
                    <span className="truncate font-medium text-emerald-300">{b.label || 'Select class...'}</span>
                    <span className="text-[9px] text-slate-400 shrink-0">{openPaletteIdx === idx ? '▲' : '▼'}</span>
                  </button>
                  <select
                    value={b.box_type}
                    onChange={(e) => onUpdateBoxAt(idx, { box_type: e.target.value })}
                    className="bg-slate-950 border border-slate-700 rounded px-1.5 py-1 text-slate-100"
                  >
                    {boxTypes.map((opt) => (
                      <option key={opt.id} value={opt.id}>{opt.id}</option>
                    ))}
                  </select>
                </div>

                {openPaletteIdx === idx && (
                  <div className="rounded-lg border border-slate-700 bg-[#0b1120] p-2 space-y-1.5 shadow-xl">
                    <div className="flex items-center justify-between text-[10px]">
                      <span className="font-semibold text-slate-300 uppercase tracking-wider">Classes Palette</span>
                      <span className="font-mono text-emerald-400">{b.label}</span>
                    </div>
                    <input
                      type="text"
                      autoFocus
                      value={paletteSearch}
                      onChange={(e) => setPaletteSearch(e.target.value)}
                      placeholder="Search classes..."
                      className="w-full bg-slate-950 border border-slate-700 rounded px-2 py-1 text-[11px] text-slate-100"
                    />
                    <div className="flex flex-wrap gap-1 max-h-32 overflow-y-auto pr-1">
                      {labels
                        .filter((l) => l.toLowerCase().includes(paletteSearch.trim().toLowerCase()))
                        .map((lbl) => (
                          <button
                            key={lbl}
                            type="button"
                            onClick={() => {
                              onUpdateBoxAt(idx, { label: lbl });
                              setOpenPaletteIdx(null);
                              setPaletteSearch('');
                            }}
                            className={`px-2 py-0.5 rounded text-[10px] font-medium border transition-colors ${
                              b.label === lbl
                                ? 'bg-emerald-600 border-emerald-400 text-white'
                                : 'bg-slate-900 border-slate-700 text-slate-200 hover:bg-slate-800 hover:border-sky-500'
                            }`}
                          >
                            {lbl}
                          </button>
                        ))}
                    </div>
                  </div>
                )}
              </div>

              {/* Transcription Editor (Text boxes) OR Visual Element Info */}
              {isVisual ? (
                <div className="rounded bg-slate-950/70 border border-slate-800 px-2 py-1 text-[10px] flex items-center justify-between gap-2">
                  <span className="text-slate-400">Visual element ({bt})</span>
                  {savedMasks[idx] === true ? (
                    <span className="px-1.5 py-0.5 rounded bg-emerald-900/80 border border-emerald-600/60 text-emerald-200 font-semibold">
                      ✓ Mask Saved
                    </span>
                  ) : savedMasks[idx] === false ? (
                    <span className="px-1.5 py-0.5 rounded bg-amber-900/70 border border-amber-600/50 text-amber-200 font-semibold">
                      ○ No Mask Yet
                    </span>
                  ) : (
                    <span className="text-slate-500">Checking mask…</span>
                  )}
                </div>
              ) : (
                <div className="space-y-1.5" onClick={(e) => e.stopPropagation()}>
                  <div className="flex gap-1.5">
                    <textarea
                      rows={2}
                      value={b.text}
                      onChange={(e) => onUpdateBoxAt(idx, { text: e.target.value })}
                      placeholder="Ground-truth transcription..."
                      className="flex-1 bg-slate-950 border border-slate-700 rounded px-2 py-1 text-xs font-mono text-emerald-200"
                    />
                    <div className="flex flex-col gap-1 shrink-0">
                      <button
                        type="button"
                        disabled={ocrBusyIdx === idx}
                        onClick={() => requestOcrSuggestion(idx)}
                        className="px-2 py-1 rounded bg-sky-700 hover:bg-sky-600 disabled:opacity-50 text-[10px] text-white font-semibold"
                      >
                        {ocrBusyIdx === idx ? '…' : 'OCR'}
                      </button>
                      <button
                        type="button"
                        onClick={() => onAutoSplitAt(idx)}
                        className="px-2 py-1 rounded bg-indigo-700 hover:bg-indigo-600 text-[10px] text-white font-semibold"
                      >
                        Split
                      </button>
                    </div>
                  </div>

                  {mlWarn && (
                    <div className="rounded border border-rose-500/60 bg-rose-950/50 px-2 py-1 text-[10px] text-rose-200">
                      ⚠ Multiline transcription detected — split lines before CTC export.
                    </div>
                  )}

                  {ocrProp !== undefined && (
                    <div className="rounded border border-sky-600/50 bg-sky-950/40 px-2 py-1 text-[10px] flex items-center justify-between gap-2">
                      <span className="truncate font-mono text-sky-200">OCR: {ocrProp || '(empty)'}</span>
                      <div className="flex gap-1 shrink-0">
                        <button
                          type="button"
                          onClick={() => {
                            onUpdateBoxAt(idx, { text: ocrProp });
                            setOcrSuggestions((p) => {
                              const n = { ...p };
                              delete n[idx];
                              return n;
                            });
                          }}
                          className="px-1.5 py-0.5 rounded bg-emerald-600 text-white"
                        >
                          Accept
                        </button>
                        <button
                          type="button"
                          onClick={() =>
                            setOcrSuggestions((p) => {
                              const n = { ...p };
                              delete n[idx];
                              return n;
                            })
                          }
                          className="px-1.5 py-0.5 rounded bg-slate-700 text-slate-200"
                        >
                          Reject
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Bottom Action Bar */}
      <div className="px-3 py-2 border-t border-slate-800 bg-slate-900/90 flex items-center justify-between gap-2 text-xs">
        <div className="flex gap-1.5">
          <button type="button" onClick={onPrevDoc} className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700">
            ← Prev (Ctrl+Q)
          </button>
          <button type="button" onClick={onNextDoc} className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700">
            Next →
          </button>
        </div>
        <button
          type="button"
          onClick={() => onSaveAll()}
          disabled={saveState === 'saving'}
          className="px-3 py-1 rounded bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white font-semibold"
        >
          {saveState === 'saving' ? 'Saving…' : 'Save & Next (Ctrl+S)'}
        </button>
      </div>

      {/* Enlarged Crop Preview Modal */}
      {enlargedSrc && (
        <div
          onClick={() => setEnlargedSrc(null)}
          className="fixed inset-0 z-50 bg-black/80 flex items-center justify-center p-6"
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="bg-slate-900 border border-slate-700 rounded-xl p-4 max-w-4xl max-h-[85vh] flex flex-col gap-3"
          >
            <div className="flex items-center justify-between text-xs text-slate-200">
              <span className="font-semibold">{enlargedSrc.title}</span>
              <button
                type="button"
                onClick={() => setEnlargedSrc(null)}
                className="px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700"
              >
                Close (Esc)
              </button>
            </div>
            <img src={enlargedSrc.src} alt={enlargedSrc.title} className="max-h-[72vh] object-contain rounded bg-white" />
          </div>
        </div>
      )}
    </div>
  );
}
