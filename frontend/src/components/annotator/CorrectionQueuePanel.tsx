'use client';

import React, { useCallback, useEffect, useState } from 'react';

export interface QueueItem {
  queue_index: number;
  priority: string;
  element_type: string;
  seal_type: string;
  source_document: string;
  relative_path: string;
  box_index: number;
  label: string;
  quality_status: string;
  segmentation_quality?: 'CLEAN' | 'NEEDS_REVIEW' | 'INCONCLUSIVE';
  mask_verification_status?: 'VERIFIED' | 'UNVERIFIED';
  authenticity_label?: 'AUTHENTIC' | 'MANIPULATED' | 'UNVERIFIED';
  verified_manipulation_label: 'AUTHENTIC' | 'MANIPULATED' | 'UNVERIFIED';
  is_completed: boolean;
  reason: string;
}

interface Props {
  apiBase: string;
  refreshToken: number;
  activeFileName: string;
  activeBoxIndex: number | null;
  autoAdvance: boolean;
  onToggleAutoAdvance: (v: boolean) => void;
  onSelectQueueItem: (item: QueueItem) => void;
  onQueueLoaded?: (items: QueueItem[]) => void;
}

const FILTERS = [
  { id: 'all', label: 'All' },
  { id: 'signature', label: 'Signature' },
  { id: 'stamp', label: 'Stamp' },
  { id: 'seal', label: 'Seal' },
  { id: 'dry_seal', label: 'Dry Seal' },
  { id: 'logo', label: 'Logo' },
  { id: 'printed_text', label: 'Printed' },
  { id: 'handwritten_text', label: 'Handwritten' },
];

export function CorrectionQueuePanel({
  apiBase,
  refreshToken,
  activeFileName,
  activeBoxIndex,
  autoAdvance,
  onToggleAutoAdvance,
  onSelectQueueItem,
  onQueueLoaded,
}: Props) {
  const [filter, setFilter] = useState('all');
  const [items, setItems] = useState<QueueItem[]>([]);
  const [total, setTotal] = useState(0);
  const [completed, setCompleted] = useState(0);
  const [remaining, setRemaining] = useState(0);
  const [inconclusiveRem, setInconclusiveRem] = useState(0);
  const [collapsed, setCollapsed] = useState(false);

  const loadQueue = useCallback(async () => {
    try {
      const res = await fetch(
        `${apiBase}/annotations/correction-queue?element_type=${encodeURIComponent(filter)}`
      );
      if (!res.ok) return;
      const data = await res.json();
      const list: QueueItem[] = data.items || [];
      setItems(list);
      setTotal(data.total || 0);
      setCompleted(data.completed || 0);
      setRemaining(data.remaining || 0);
      setInconclusiveRem(data.inconclusive_remaining || 0);
      onQueueLoaded?.(list);
    } catch {
      // ignore transient network errors
    }
  }, [apiBase, filter, onQueueLoaded]);

  useEffect(() => {
    loadQueue();
  }, [loadQueue, refreshToken]);

  const currentIdx = items.findIndex(
    (it) =>
      it.source_document.toLowerCase() === activeFileName.toLowerCase() &&
      it.box_index === activeBoxIndex
  );

  const goPrevUnverified = () => {
    const start = currentIdx > 0 ? currentIdx - 1 : items.length - 1;
    for (let step = 0; step < items.length; step++) {
      const idx = (start - step + items.length) % items.length;
      if (!items[idx].is_completed) {
        onSelectQueueItem(items[idx]);
        return;
      }
    }
  };

  const goNextUnverified = () => {
    const start = currentIdx >= 0 ? (currentIdx + 1) % Math.max(1, items.length) : 0;
    for (let step = 0; step < items.length; step++) {
      const idx = (start + step) % items.length;
      if (!items[idx].is_completed) {
        onSelectQueueItem(items[idx]);
        return;
      }
    }
  };

  const pct = total > 0 ? Math.round((completed / total) * 100) : 0;

  return (
    <div className="rounded-lg border border-amber-500/40 bg-slate-900/90 p-2.5 text-xs space-y-2">
      <div className="flex items-center justify-between gap-2">
        <button
          type="button"
          onClick={() => setCollapsed((v) => !v)}
          className="font-semibold text-amber-300 hover:text-amber-200 text-left"
        >
          {collapsed ? '▸' : '▾'} Correction Queue ({completed}/{total} done · {remaining} left)
        </button>
        <span className="rounded bg-rose-900/70 px-1.5 py-0.5 text-[10px] font-semibold text-rose-200">
          P1 Inconclusive: {inconclusiveRem}
        </span>
      </div>

      <div className="h-1.5 w-full rounded bg-slate-800 overflow-hidden">
        <div className="h-full bg-emerald-500 transition-all" style={{ width: `${pct}%` }} />
      </div>

      {!collapsed && (
        <>
          <div className="flex flex-wrap gap-1">
            {FILTERS.map((f) => (
              <button
                key={f.id}
                type="button"
                onClick={() => setFilter(f.id)}
                className={`rounded px-1.5 py-0.5 text-[10px] ${
                  filter === f.id
                    ? 'bg-sky-600 text-white font-semibold'
                    : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
                }`}
              >
                {f.label}
              </button>
            ))}
          </div>

          <div className="flex items-center justify-between gap-1.5">
            <div className="flex items-center gap-1">
              <button
                type="button"
                onClick={goPrevUnverified}
                disabled={remaining === 0}
                className="rounded bg-slate-800 px-2 py-1 text-[10px] text-slate-200 hover:bg-slate-700 disabled:opacity-40"
              >
                ← Prev Unverified
              </button>
              <button
                type="button"
                onClick={goNextUnverified}
                disabled={remaining === 0}
                className="rounded bg-amber-600 px-2 py-1 text-[10px] font-semibold text-white hover:bg-amber-500 disabled:opacity-40"
              >
                Next Unverified →
              </button>
            </div>
            <label className="flex items-center gap-1 text-[10px] text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={autoAdvance}
                onChange={(e) => onToggleAutoAdvance(e.target.checked)}
              />
              Auto-advance
            </label>
          </div>

          <div className="max-h-40 overflow-y-auto space-y-1 pr-0.5">
            {items.map((it) => {
              const isActive =
                it.source_document.toLowerCase() === activeFileName.toLowerCase() &&
                it.box_index === activeBoxIndex;
              return (
                <button
                  key={`${it.queue_index}-${it.source_document}-${it.box_index}`}
                  type="button"
                  onClick={() => onSelectQueueItem(it)}
                  className={`w-full text-left rounded px-2 py-1 text-[10px] flex items-center justify-between gap-1.5 border ${
                    isActive
                      ? 'border-sky-400 bg-sky-950/60 text-white'
                      : it.is_completed
                      ? 'border-emerald-800/40 bg-emerald-950/20 text-emerald-300/80'
                      : 'border-slate-800 bg-slate-950/60 text-slate-200 hover:bg-slate-800'
                  }`}
                >
                  <span className="truncate">
                    {it.is_completed ? '✓ ' : it.priority === 'P1_INCONCLUSIVE' ? '● ' : '○ '}
                    <span className="uppercase font-semibold">{it.element_type}</span> · {it.source_document} #{it.box_index}
                  </span>
                  <span className="shrink-0 flex items-center gap-1 text-[9px]">
                    <span
                      className={`rounded px-1 py-0.2 ${
                        (it.segmentation_quality || it.quality_status) === 'CLEAN'
                          ? 'bg-emerald-900/70 text-emerald-200'
                          : (it.segmentation_quality || it.quality_status) === 'NEEDS_REVIEW'
                          ? 'bg-amber-900/80 text-amber-200'
                          : 'bg-rose-900/80 text-rose-200'
                      }`}
                    >
                      Q:{it.segmentation_quality || it.quality_status}
                    </span>
                    <span
                      className={`rounded px-1 py-0.2 ${
                        it.is_completed ? 'bg-emerald-800/80 text-emerald-100' : 'bg-slate-800 text-slate-300'
                      }`}
                    >
                      M:{it.mask_verification_status || (it.is_completed ? 'VERIFIED' : 'UNVERIFIED')}
                    </span>
                    <span className="rounded bg-sky-950/80 px-1 py-0.2 text-sky-200">
                      A:{it.authenticity_label || it.verified_manipulation_label}
                    </span>
                  </span>
                </button>
              );
            })}
            {items.length === 0 && (
              <div className="text-[10px] text-slate-400 py-2 text-center">No flagged items in this filter.</div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
