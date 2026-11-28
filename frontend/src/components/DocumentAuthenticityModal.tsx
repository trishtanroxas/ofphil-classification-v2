'use client';

import React, { useEffect, useState } from 'react';
import { API_BASE_URL, fetchApi } from '@/lib/api';
import { resolveEssentialOcrFields } from '@/lib/ocrFields';

export interface DocumentAuthenticityModalProps {
  doc: any;
  details: {
    meta?: any;
    ocr?: any;
    auth?: any;
    sig?: any;
    stamp?: any;
  } | null;
  isRetrying: boolean;
  onRetry: (doc: any) => void;
  onDelete: (doc: any) => void;
  onClose: () => void;
  onRefreshDetails?: (doc: any) => void;
}

type ModalTab =
  | 'overview'
  | 'progress'
  | 'forensics'
  | 'sig_stamp'
  | 'edgedoc'
  | 'aggregation';

const STAGE_BADGE_MAP: Record<string, string> = {
  AUTHENTIC: 'bg-emerald-50 text-emerald-800 border-emerald-300',
  COUNTERFEIT: 'bg-rose-50 text-rose-800 border-rose-300',
  INCONCLUSIVE: 'bg-amber-50 text-amber-800 border-amber-300',
  NEEDS_VERIFICATION: 'bg-blue-50 text-blue-800 border-blue-300',
  SIGNATURE_DETECTED: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  SIGNATURE_NOT_DETECTED: 'bg-slate-100 text-slate-600 border-slate-200',
  STAMP_DETECTED: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  STAMP_NOT_DETECTED: 'bg-slate-100 text-slate-600 border-slate-200',
  REFERENCE_MATCHED: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  REFERENCE_MISMATCH: 'bg-rose-50 text-rose-800 border-rose-200',
  COMPLETED: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  PASSED: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  PROCESSING: 'bg-blue-50 text-blue-800 border-blue-200',
  PENDING: 'bg-slate-100 text-slate-600 border-slate-200',
  QUEUED: 'bg-slate-100 text-slate-600 border-slate-200',
  SKIPPED: 'bg-slate-100 text-slate-600 border-slate-200',
  NOT_EVALUATED: 'bg-slate-100 text-slate-600 border-slate-200',
  NOT_CONFIGURED: 'bg-amber-50 text-amber-800 border-amber-200',
  MODEL_NOT_CONFIGURED: 'bg-amber-50 text-amber-800 border-amber-200',
  MODEL_NOT_AVAILABLE: 'bg-amber-50 text-amber-800 border-amber-200',
  INSUFFICIENT_EVIDENCE: 'bg-amber-50 text-amber-800 border-amber-200',
  SUSPICIOUS: 'bg-rose-50 text-rose-800 border-rose-200',
  FAILED: 'bg-rose-50 text-rose-800 border-rose-200',
};

function statusBadgeCls(status?: string): string {
  const key = String(status || 'NOT_EVALUATED').toUpperCase();
  return STAGE_BADGE_MAP[key] || 'bg-slate-100 text-slate-600 border-slate-200';
}

export function DocumentAuthenticityModal({
  doc,
  details,
  isRetrying,
  onRetry,
  onDelete,
  onClose,
  onRefreshDetails,
}: DocumentAuthenticityModalProps) {
  const [activeTab, setActiveTab] = useState<ModalTab>('overview');
  const [progressData, setProgressData] = useState<any>(null);
  const [expandedStages, setExpandedStages] = useState<Record<string, boolean>>({});
  const [lightboxImage, setLightboxImage] = useState<{ title: string; url: string; caption?: string } | null>(null);
  const [heatmapMode, setHeatmapMode] = useState<'overlay' | 'heatmap' | 'original'>('overlay');

  const mergedDoc = details?.meta || doc;
  const docId = mergedDoc?.id || doc?.id;
  const procStatus = String(
    progressData?.processing_state?.processing_status ||
      mergedDoc?.processing_state?.processing_status ||
      details?.auth?.processing_status ||
      mergedDoc?.processing_status ||
      'UPLOADED'
  ).toUpperCase();

  const isRunning = procStatus === 'QUEUED' || procStatus === 'PROCESSING';

  // Controlled polling against persistent /documents/{id}/progress endpoint
  useEffect(() => {
    if (!docId) return;
    let cancelled = false;
    let timer: ReturnType<typeof setInterval> | null = null;

    const loadProgress = async () => {
      try {
        const res = await fetchApi(`/documents/${docId}/progress`, {
          headers: { 'x-user-role': 'msw' },
        });
        if (cancelled) return;
        setProgressData(res);
        const st = String(res?.processing_state?.processing_status || '').toUpperCase();
        if (st === 'COMPLETED' || st === 'FAILED') {
          if (timer) {
            clearInterval(timer);
            timer = null;
          }
          if (onRefreshDetails && isRunning) {
            onRefreshDetails(doc);
          }
        }
      } catch {
        // Ignore transient polling errors
      }
    };

    loadProgress();
    if (isRunning) {
      timer = setInterval(loadProgress, 1500);
    }

    return () => {
      cancelled = true;
      if (timer) clearInterval(timer);
    };
  }, [docId, isRunning]);

  const pipelineProgress = progressData?.pipeline_progress || mergedDoc?.pipeline_progress || null;
  const edgedoc = progressData?.edgedoc_result || mergedDoc?.edgedoc_result || null;
  const forensicArtifacts = progressData?.forensic_artifacts || mergedDoc?.forensic_artifacts || null;
  const artifactKeys: string[] = forensicArtifacts?.artifact_keys || [];
  const classification = mergedDoc?.classification_result || null;
  const forensics = mergedDoc?.forensics_result || details?.auth?.checks || {};
  const stampData = details?.stamp || mergedDoc?.stamp_result || {};
  const sigData = details?.sig || mergedDoc?.signature_result || {};
  const extracted = resolveEssentialOcrFields(details?.ocr);
  const hasAnyText = Boolean(details?.ocr?.extracted_text?.trim());
  const evidenceList: string[] = details?.auth?.supporting_evidence || [];
  const unavailableChecks: string[] = details?.auth?.unavailable_checks || [];

  const rawScore =
    details?.auth?.document_integrity_screening_score ??
    mergedDoc?.document_integrity_screening_score ??
    null;
  const isComplete = procStatus === 'COMPLETED';
  const assessmentResult = isComplete
    ? String(
        details?.auth?.assessment_result ||
          mergedDoc?.assessment_result ||
          'INCONCLUSIVE'
      ).toUpperCase()
    : procStatus;
  const assessmentExplanation: string =
    details?.auth?.assessment_explanation ||
    mergedDoc?.assessment_explanation ||
    details?.auth?.authenticity_summary ||
    mergedDoc?.authenticity_summary ||
    'Assessment summary ready for inspection.';
  const evidenceTable: Array<{ check: string; result: string; finding: string; artifact?: string | null }> =
    details?.auth?.evidence_table || mergedDoc?.evidence_table || [];
  const passedChecks: string[] = details?.auth?.passed_checks || [];
  const suspiciousFindings: string[] = details?.auth?.suspicious_findings || [];
  const unevaluatedChecks: string[] = details?.auth?.unevaluated_checks || [];
  const verdict = assessmentResult;

  const originalUrl = `${API_BASE_URL}/documents/${docId}/download?inline=true`;
  const artifactUrl = (name: string) => `${API_BASE_URL}/documents/${docId}/artifacts/${name}`;

  const toggleStage = (key: string) => {
    setExpandedStages((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const forensicChecks = [
    { key: 'ela_analysis', label: '5.1 Error Level Analysis (ELA)', artifact: 'ela' },
    { key: 'noise_analysis', label: '5.2 Laplacian Noise Analysis', artifact: 'laplacian' },
    { key: 'copy_move_analysis', label: '5.3 ORB Copy-Move Detection', artifact: 'orb_copy_move' },
    { key: 'edge_analysis', label: '5.4 Edge Gradient Analysis', artifact: 'edge_gradient' },
    { key: 'metadata_analysis', label: '5.5 Metadata Analysis', artifact: null },
  ];

  return (
    <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl border border-[#CBD5E1] max-w-4xl w-full max-h-[90vh] overflow-y-auto p-6 space-y-4 shadow-xl text-xs">
        {/* MODAL HEADER */}
        <div className="flex flex-wrap items-center justify-between border-b border-[#EEF2EF] pb-3 gap-3">
          <div>
            <h4 className="font-bold text-sm text-[#10241A] m-0">Document Authenticity &amp; Verification</h4>
            <div className="text-[11px] text-[#64748B]">
              {doc.filename} &bull; {doc.document_type} &bull; SHA-256:{' '}
              <span className="font-mono">{doc.sha256_hash?.slice(0, 16) || 'N/A'}...</span>
            </div>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={() => setActiveTab('progress')}
              className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border text-xs font-semibold cursor-pointer transition ${
                activeTab === 'progress'
                  ? 'bg-[#0B6B3A] text-white border-[#0B6B3A]'
                  : 'bg-[#E8F5EC] text-[#0B6B3A] border-[#BBF7D0] hover:bg-[#D1FAE5]'
              }`}
            >
              <i className={`fa-solid ${isRunning ? 'fa-spinner fa-spin' : 'fa-list-check'}`} />
              <span>Pipeline Progress</span>
            </button>
            {['FAILED', 'UPLOADED'].includes(procStatus) && (
              <button
                type="button"
                disabled={isRetrying}
                onClick={() => onRetry(doc)}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border border-amber-300 bg-amber-50 hover:bg-amber-100 text-amber-800 text-xs font-semibold cursor-pointer transition disabled:opacity-50"
              >
                <i className={`fa-solid ${isRetrying ? 'fa-spinner fa-spin' : 'fa-rotate-right'}`} />
                <span>{isRetrying ? 'Retrying...' : 'Retry'}</span>
              </button>
            )}
            <button
              type="button"
              onClick={() => onDelete(doc)}
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border border-rose-200 bg-rose-50 hover:bg-rose-100 text-rose-600 hover:text-rose-700 text-xs font-semibold cursor-pointer transition"
              title={`Delete ${doc.filename}`}
              aria-label={`Delete ${doc.filename}`}
            >
              <i className="fa-solid fa-trash-can" />
              <span>Delete</span>
            </button>
            <button
              type="button"
              onClick={onClose}
              className="px-3 py-1 rounded-lg border border-[#CBD5E1] hover:bg-slate-50 text-xs font-semibold cursor-pointer"
              aria-label="Close modal"
            >
              &times; Close
            </button>
          </div>
        </div>

        {/* DOCUMENT ASSESSMENT PANEL */}
        <div className="p-4 rounded-xl border border-[#D5E2D9] bg-[#F8FAF8] flex flex-wrap items-center justify-between gap-3">
          <div className="space-y-1.5 flex-1 min-w-[260px]">
            <div className="text-[10px] font-bold uppercase text-[#5A7466] tracking-wider">
              Document Assessment Result (Evidence-Based Screening)
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-extrabold border ${statusBadgeCls(assessmentResult)}`}>
                <i className={`fa-solid ${isRunning ? 'fa-spinner fa-spin' : 'fa-shield-halved'}`} />
                <span>{assessmentResult}</span>
              </span>
              {isComplete && (
                <span className="text-[10.5px] text-[#475569]">
                  Passed: <strong>{passedChecks.length}</strong> &bull; Suspicious: <strong>{suspiciousFindings.length}</strong> &bull; Unevaluated: <strong>{unevaluatedChecks.length}</strong>
                </span>
              )}
              {pipelineProgress?.current_stage && isRunning && (
                <span className="text-[11px] text-blue-700 font-semibold">
                  &bull; Current Stage: <span className="font-mono">{pipelineProgress.current_stage}</span>
                </span>
              )}
            </div>
            <div className="text-xs text-[#334155] leading-relaxed">
              {isRunning
                ? 'Pipeline 1 stages are executing. Closing this modal will not cancel processing.'
                : assessmentExplanation}
            </div>
          </div>

          {/* Experimental Screening Concern Index (Not Authenticity Probability) */}
          <div className="bg-white border border-[#D5E2D9] rounded-xl px-3.5 py-2 text-right min-w-[190px]">
            <div className="text-[9.5px] font-bold uppercase text-[#5A7466] tracking-wider">
              Screening Concern Index (Experimental)
            </div>
            <div className="text-xl font-extrabold text-[#0B6B3A] font-mono">
              {isComplete && rawScore !== null && rawScore !== undefined
                ? `${Number(rawScore).toFixed(1)}`
                : isRunning
                ? 'PROCESSING'
                : 'NOT_CONFIGURED'}
            </div>
            <div className="text-[9.5px] text-[#64748B]">
              Higher = fewer anomalies; NOT an authenticity probability
            </div>
          </div>
        </div>

        {/* 6-TAB MODAL NAVIGATION (MSW Review Removed) */}
        <div className="flex items-center gap-1.5 border-b border-[#EEF2EF] pb-2 overflow-x-auto">
          {[
            { id: 'overview' as const, label: 'Overview & OCR', icon: 'fa-file-lines' },
            { id: 'progress' as const, label: 'Pipeline Progress', icon: 'fa-list-check' },
            { id: 'forensics' as const, label: 'Digital Forensics', icon: 'fa-microscope' },
            { id: 'sig_stamp' as const, label: 'Signature & Stamp', icon: 'fa-signature' },
            { id: 'edgedoc' as const, label: 'ID Forgery Detection', icon: 'fa-id-card' },
            { id: 'aggregation' as const, label: 'Evidence Aggregation', icon: 'fa-scale-balanced' },
          ].map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setActiveTab(t.id)}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-[11px] font-bold transition cursor-pointer whitespace-nowrap ${
                activeTab === t.id
                  ? 'bg-[#0B6B3A] text-white shadow-xs'
                  : 'bg-[#F8FAFC] text-[#475569] border border-[#E2E8F0] hover:bg-[#E8F5EC] hover:text-[#0B6B3A]'
              }`}
            >
              <i className={`fa-solid ${t.icon} text-[10px]`} />
              <span>{t.label}</span>
            </button>
          ))}
        </div>

        {!details ? (
          <div className="py-8 text-center text-[#64748B]">
            <i className="fa-solid fa-circle-notch fa-spin text-[#0B6B3A] mr-2" />
            Loading document screening results...
          </div>
        ) : (
          <>
            {/* TAB 1: OVERVIEW & OCR */}
            {activeTab === 'overview' && (
              <div className="space-y-3">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div className="p-3.5 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] space-y-1">
                    <div className="font-bold text-[#10241A]">Document Information</div>
                    <div className="text-[11px] text-[#334155]"><strong>Filename:</strong> {mergedDoc?.filename}</div>
                    <div className="text-[11px] text-[#334155]"><strong>Claimed Category:</strong> {mergedDoc?.document_type}</div>
                    <div className="text-[11px] text-[#334155]">
                      <strong>Detected Category:</strong> {classification?.category_name || (isRunning ? 'Processing...' : 'Not evaluated')}
                    </div>
                    <div className="text-[11px] text-[#334155]">
                      <strong>Uploaded:</strong> {mergedDoc?.uploaded_at ? String(mergedDoc.uploaded_at).slice(0, 19).replace('T', ' ') : 'N/A'}
                    </div>
                    <div className="text-[11px] text-[#334155]">
                      <strong>Processing Status:</strong> <span className="font-mono font-bold">{procStatus}</span>
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <div className="font-bold text-[#10241A]">Stage 1 — ResNet-50 Classification (CNN)</div>
                      <span className={`px-2 py-0.5 rounded-full text-[9.5px] font-bold border ${statusBadgeCls(classification?.model_loading_status || classification?.classification_status || 'MODEL_NOT_CONFIGURED')}`}>
                        {classification?.model_loading_status || classification?.classification_status || 'MODEL_NOT_CONFIGURED'}
                      </span>
                    </div>
                    <div className="text-[11px] text-[#334155]">
                      <strong>Predicted Type:</strong>{' '}
                      <span className="font-semibold text-[#0B6B3A]">
                        {classification?.category_name || (isRunning ? 'Classifying...' : 'N/A')}
                      </span>
                    </div>
                    <div className="text-[11px] text-[#334155]">
                      <strong>Classification Confidence:</strong>{' '}
                      <span className="font-mono font-bold text-[#10241A]">
                        {classification?.confidence !== undefined && classification?.confidence !== null
                          ? `${(Number(classification.confidence) * 100).toFixed(1)}%`
                          : 'N/A'}
                      </span>
                    </div>
                    <div className="text-[11px] text-[#334155]">
                      <strong>Inference Duration:</strong>{' '}
                      <span className="font-mono text-[#10241A]">
                        {classification?.inference_time_ms !== undefined ? `${classification.inference_time_ms} ms` : 'N/A'}
                      </span>
                    </div>
                    {classification?.reason && (
                      <div className="text-[10.5px] text-amber-800">{classification.reason}</div>
                    )}
                    <div className="text-[10px] text-[#64748B]">
                      ResNet-50 classifies document type only; ID forgery detection is handled separately by EdgeDoc.
                    </div>
                  </div>
                </div>

                <div className="p-3.5 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] space-y-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <div className="font-bold text-[#10241A]">
                      Stage 2 — OCR Extraction ({details.ocr?.engine_used || 'PaddleOCR PP-OCRv6'})
                      {details.ocr?.confidence_score !== null && details.ocr?.confidence_score !== undefined && (
                        <span className="ml-2 font-mono text-[11px] font-bold text-[#0B6B3A]">
                          OCR Confidence: {(Number(details.ocr.confidence_score) * 100).toFixed(1)}%
                        </span>
                      )}
                    </div>
                    <span className="text-[10px] font-semibold text-[#0B6B3A] bg-[#E8F5EC] border border-[#BBF7D0] px-2 py-0.5 rounded-full">
                      Essential Fields
                    </span>
                  </div>
                  {isRunning ? (
                    <div className="text-[11px] text-blue-700 flex items-center gap-1.5">
                      <i className="fa-solid fa-circle-notch fa-spin" />
                      <span>Extracting text and essential fields...</span>
                    </div>
                  ) : !hasAnyText && !extracted.name && !extracted.address && !extracted.purpose ? (
                    <div className="text-[11px] text-[#64748B]">
                      {details.ocr?.unavailable_reason || 'No readable text extracted. Missing fields do not automatically indicate forgery.'}
                    </div>
                  ) : (
                    <div className="grid grid-cols-1 gap-2">
                      {[
                        { label: 'Name', val: extracted.name },
                        { label: 'Address', val: extracted.address },
                        { label: 'Purpose', val: extracted.purpose },
                      ].map((f) => (
                        <div key={f.label} className="flex flex-col sm:flex-row sm:items-baseline gap-0.5 sm:gap-3 px-3 py-2 rounded-lg bg-white border border-[#E2E8F0]">
                          <span className="text-[10.5px] font-bold uppercase tracking-wide text-[#64748B] sm:w-20 shrink-0">
                            {f.label}
                          </span>
                          <span className={`text-xs font-medium ${f.val ? 'text-[#10241A]' : 'text-[#94A3B8] italic'}`}>
                            {f.val || 'Missing / unreadable'}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}

                  {hasAnyText && (
                    <div className="pt-2 border-t border-[#E2E8F0] space-y-1">
                      <div className="text-[10.5px] font-bold uppercase tracking-wide text-[#5A7466]">Raw OCR Text Preview</div>
                      <pre className="p-2.5 rounded-lg bg-slate-900 text-slate-100 font-mono text-[10.5px] leading-relaxed max-h-36 overflow-y-auto whitespace-pre-wrap select-all">
                        {details.ocr?.extracted_text}
                      </pre>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* TAB 2: PIPELINE PROGRESS */}
            {activeTab === 'progress' && (
              <div className="space-y-3">
                <div className="p-3.5 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="font-bold text-[#10241A]">
                      Pipeline 1 Execution Progress ({pipelineProgress?.completed_stages ?? 0}/{pipelineProgress?.total_stages ?? 7} stages)
                    </div>
                    <div className="text-[10.5px] font-mono text-[#64748B]">
                      Last updated: {pipelineProgress?.last_updated ? String(pipelineProgress.last_updated).slice(0, 19).replace('T', ' ') : 'N/A'}
                    </div>
                  </div>
                  <div className="w-full h-2.5 bg-slate-200 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-[#0B6B3A] transition-all duration-300"
                      style={{ width: `${pipelineProgress?.overall_progress_pct ?? (isComplete ? 100 : 0)}%` }}
                    />
                  </div>
                  <div className="text-[11px] text-[#475569]">
                    Overall progress is computed strictly from completed/resolved Pipeline 1 stages (Job ID:{' '}
                    <span className="font-mono">{pipelineProgress?.job_id || mergedDoc?.processing_state?.job_id || 'N/A'}</span>).
                  </div>
                </div>

                <div className="space-y-2">
                  {(pipelineProgress?.stages || []).map((st: any) => {
                    const expanded = !!expandedStages[st.key];
                    return (
                      <div key={st.key} className="rounded-xl border border-[#E2E8F0] bg-white overflow-hidden">
                        <button
                          type="button"
                          onClick={() => toggleStage(st.key)}
                          className="w-full px-3.5 py-2.5 flex items-center justify-between gap-2 hover:bg-[#F8FAFC] cursor-pointer text-left"
                        >
                          <div className="flex items-center gap-2">
                            <i className={`fa-solid ${expanded ? 'fa-chevron-down' : 'fa-chevron-right'} text-[10px] text-[#64748B]`} />
                            <span className="font-bold text-[#10241A]">{st.label}</span>
                          </div>
                          <div className="flex items-center gap-2">
                            {st.duration_ms !== null && st.duration_ms !== undefined && (
                              <span className="text-[10px] font-mono text-[#64748B]">{Number(st.duration_ms).toFixed(0)} ms</span>
                            )}
                            <span className={`px-2 py-0.5 rounded-full text-[9.5px] font-bold border ${statusBadgeCls(st.status)}`}>
                              {st.status}
                            </span>
                          </div>
                        </button>
                        {expanded && (
                          <div className="px-4 py-2.5 bg-[#F8FAFC] border-t border-[#EEF2EF] space-y-1 text-[11px] text-[#334155]">
                            <div><strong>Details:</strong> {st.details || 'No details recorded.'}</div>
                            <div className="flex flex-wrap gap-x-4 gap-y-1 text-[10px] font-mono text-[#64748B]">
                              <span>Started: {st.started_at ? String(st.started_at).slice(0, 19).replace('T', ' ') : '—'}</span>
                              <span>Completed: {st.completed_at ? String(st.completed_at).slice(0, 19).replace('T', ' ') : '—'}</span>
                            </div>
                            {st.error && (
                              <div className="p-2 rounded-lg bg-rose-50 border border-rose-200 text-rose-800 text-[10.5px]">
                                <strong>Error / Warning:</strong> {st.error}
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    );
                  })}
                  {(!pipelineProgress?.stages || pipelineProgress.stages.length === 0) && (
                    <div className="p-4 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] text-[#64748B]">
                      Detailed stage progress is recorded for newly processed documents. Click Retry or re-process to capture full stage-by-stage telemetry.
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* TAB 3: DIGITAL FORENSICS + ANOMALY HEATMAP */}
            {activeTab === 'forensics' && (
              <div className="space-y-4">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {forensicChecks.map((mod) => {
                    const data = forensics?.[mod.key] || { status: 'NOT_EVALUATED', details: 'Not evaluated yet.' };
                    const st = String(data.status || 'NOT_EVALUATED').toUpperCase();
                    const metrics = data.metrics && typeof data.metrics === 'object' ? Object.entries(data.metrics) : [];
                    const hasArtifact = mod.artifact && artifactKeys.includes(mod.artifact);
                    return (
                      <div key={mod.key} className="p-3.5 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] space-y-2">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-bold text-[#10241A]">{mod.label}</span>
                          <span className={`px-2 py-0.5 rounded-full text-[9.5px] font-bold border ${statusBadgeCls(st)}`}>
                            {st}
                          </span>
                        </div>
                        <div className="text-[11px] text-[#475569]">{data.details || 'No findings recorded.'}</div>
                        {metrics.length > 0 && (
                          <div className="text-[10px] font-mono text-[#64748B] flex flex-wrap gap-x-3 gap-y-0.5">
                            {metrics.slice(0, 6).map(([mk, mv]) => (
                              <span key={mk}>{mk}: {String(mv)}</span>
                            ))}
                          </div>
                        )}
                        {hasArtifact && mod.artifact && (
                          <div className="pt-1">
                            <button
                              type="button"
                              onClick={() =>
                                setLightboxImage({
                                  title: mod.label,
                                  url: artifactUrl(mod.artifact!),
                                  caption: data.details,
                                })
                              }
                              className="group relative block w-full overflow-hidden rounded-lg border border-[#CBD5E1] bg-white cursor-pointer"
                            >
                              <img
                                src={artifactUrl(mod.artifact)}
                                alt={mod.label}
                                className="w-full h-32 object-contain bg-slate-950"
                              />
                              <span className="absolute bottom-1.5 right-1.5 px-2 py-0.5 rounded bg-black/70 text-white text-[10px] font-semibold">
                                <i className="fa-solid fa-expand mr-1" />Enlarge
                              </span>
                            </button>
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>

                {/* 5.6 FORENSIC ANOMALY HEATMAP */}
                <div className="p-4 rounded-xl bg-[#F8FAFC] border border-[#D5E2D9] space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <div className="font-bold text-[#10241A]">5.6 Forensic Anomaly Heatmap</div>
                      <div className="text-[10.5px] text-[#64748B]">
                        Combined spatial visualization derived from compatible outputs: {(forensicArtifacts?.spatial_sources || ['ELA', 'Laplacian Noise', 'Edge Gradient']).join(', ')}.
                      </div>
                    </div>
                    <div className="flex items-center gap-1">
                      {(['original', 'heatmap', 'overlay'] as const).map((m) => (
                        <button
                          key={m}
                          type="button"
                          onClick={() => setHeatmapMode(m)}
                          className={`px-2.5 py-1 rounded-lg text-[10.5px] font-bold capitalize cursor-pointer ${
                            heatmapMode === m
                              ? 'bg-[#0B6B3A] text-white'
                              : 'bg-white text-[#475569] border border-[#CBD5E1]'
                          }`}
                        >
                          {m}
                        </button>
                      ))}
                    </div>
                  </div>

                  {artifactKeys.includes('anomaly_heatmap') ? (
                    <div className="space-y-2">
                      <div className="relative rounded-xl overflow-hidden border border-[#CBD5E1] bg-slate-950">
                        <img
                          src={
                            heatmapMode === 'original'
                              ? originalUrl
                              : heatmapMode === 'heatmap'
                              ? artifactUrl('anomaly_heatmap')
                              : artifactUrl('anomaly_overlay')
                          }
                          alt="Forensic Anomaly Heatmap"
                          className="w-full max-h-72 object-contain mx-auto"
                        />
                        <button
                          type="button"
                          onClick={() =>
                            setLightboxImage({
                              title: `Forensic Anomaly Heatmap (${heatmapMode})`,
                              url:
                                heatmapMode === 'original'
                                  ? originalUrl
                                  : heatmapMode === 'heatmap'
                                  ? artifactUrl('anomaly_heatmap')
                                  : artifactUrl('anomaly_overlay'),
                              caption: 'Advisory spatial visualization derived from ELA, Laplacian Noise, and Edge Gradient outputs. Not an independent forgery detector.',
                            })
                          }
                          className="absolute bottom-2 right-2 px-2.5 py-1 rounded-lg bg-black/75 text-white text-[10.5px] font-semibold cursor-pointer"
                        >
                          <i className="fa-solid fa-expand mr-1" />Full Size
                        </button>
                      </div>
                      <div className="flex flex-wrap items-center justify-between gap-2 text-[10.5px]">
                        <div className="flex items-center gap-3">
                          <span className="inline-flex items-center gap-1"><span className="w-3 h-3 rounded bg-blue-600 inline-block" /> Low anomaly</span>
                          <span className="inline-flex items-center gap-1"><span className="w-3 h-3 rounded bg-amber-400 inline-block" /> Moderate anomaly</span>
                          <span className="inline-flex items-center gap-1"><span className="w-3 h-3 rounded bg-rose-600 inline-block" /> High anomaly</span>
                        </div>
                        <span className="text-[#64748B]">Advisory visualization only — photocopies &amp; compression can elevate intensity.</span>
                      </div>
                    </div>
                  ) : (
                    <div className="text-[11px] text-[#64748B]">
                      {forensicArtifacts?.note || 'Forensic heatmap visualization is unavailable for this document format.'}
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* TAB 4: SIGNATURE & STAMP SCREENING (WITH REAL CROPS & ANNOTATED VISUALS) */}
            {activeTab === 'sig_stamp' && (
              <div className="space-y-4">
                {/* Signature Screening Section */}
                <div className="p-4 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="font-bold text-[#10241A]">Signature Screening</div>
                    <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${statusBadgeCls(sigData.signature_status || 'NOT_EVALUATED')}`}>
                      {sigData.signature_status || 'NOT_EVALUATED'}
                    </span>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-[11px] text-[#334155]">
                    <div><strong>Detected Regions:</strong> {sigData.signatures_detected_count ?? 0}</div>
                    <div><strong>ORB Reference Matching:</strong> <span className="font-mono text-amber-700 font-semibold">{sigData.reference_matching?.status || 'NOT_EVALUATED'}</span></div>
                    <div><strong>Stroke Width:</strong> <span className="font-mono">{sigData.stroke_analysis?.mean_stroke_width_px !== undefined ? `${sigData.stroke_analysis.mean_stroke_width_px} px` : 'N/A'}</span></div>
                  </div>
                  {sigData.details && <div className="text-[11px] text-[#475569]">{sigData.details}</div>}

                  {sigData.presence && (sigData.crop_artifacts?.length > 0 || sigData.annotated_artifact) ? (
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
                      {sigData.annotated_artifact && (
                        <button
                          type="button"
                          onClick={() => setLightboxImage({ title: 'Annotated Signature Regions', url: artifactUrl(sigData.annotated_artifact), caption: sigData.details })}
                          className="rounded-lg border border-[#CBD5E1] bg-white overflow-hidden text-left cursor-pointer"
                        >
                          <div className="px-2.5 py-1 bg-slate-50 border-b border-[#EEF2EF] text-[10px] font-bold text-[#334155]">Annotated Document</div>
                          <img src={artifactUrl(sigData.annotated_artifact)} alt="Annotated signature" className="w-full h-36 object-contain bg-slate-950" />
                        </button>
                      )}
                      {sigData.crop_artifacts?.length > 0 && (
                        <div className="space-y-1.5">
                          <div className="text-[10px] font-bold text-[#334155]">Detected Signature Crops ({sigData.crop_artifacts.length})</div>
                          <div className="grid grid-cols-2 gap-2">
                            {sigData.crop_artifacts.map((artKey: string, idx: number) => (
                              <button
                                key={artKey}
                                type="button"
                                onClick={() => setLightboxImage({ title: `Detected Signature #${idx + 1}`, url: artifactUrl(artKey), caption: `Bounding box: ${JSON.stringify(sigData.regions?.[idx]?.bounding_box || [])}` })}
                                className="rounded-lg border border-[#CBD5E1] bg-white p-1.5 cursor-pointer hover:border-[#0B6B3A]"
                              >
                                <img src={artifactUrl(artKey)} alt={`Signature #${idx + 1}`} className="w-full h-16 object-contain bg-white" />
                                <div className="text-[9.5px] font-mono text-[#64748B] mt-1">Region #{idx + 1}</div>
                              </button>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  ) : (
                    <div className="p-2.5 rounded-lg bg-white border border-[#E2E8F0] text-[11px] text-[#64748B]">
                      No signature crops available ({sigData.signature_status || 'SIGNATURE_NOT_DETECTED'}).
                    </div>
                  )}
                  <div className="text-[10px] text-[#64748B]">
                    When no reference specimen is supplied, ORB reference matching reports NOT_EVALUATED rather than PASS.
                  </div>
                </div>

                {/* Stamp & Seal Screening Section */}
                <div className="p-4 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="font-bold text-[#10241A]">Stamp &amp; Seal Screening</div>
                    <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${statusBadgeCls(stampData.stamp_status || 'NOT_EVALUATED')}`}>
                      {stampData.stamp_status || 'NOT_EVALUATED'}
                    </span>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-[11px] text-[#334155]">
                    <div><strong>Detected Stamps/Seals:</strong> {stampData.stamps_detected_count ?? 0}</div>
                    <div><strong>Circularity:</strong> <span className="font-mono">{stampData.circularity !== undefined && stampData.circularity !== null ? stampData.circularity : 'N/A'}</span></div>
                    <div><strong>Reference Matching:</strong> <span className="font-mono text-amber-700 font-semibold">{stampData.reference_matching?.status || 'NOT_EVALUATED'}</span></div>
                  </div>
                  {stampData.details && <div className="text-[11px] text-[#475569]">{stampData.details}</div>}

                  {stampData.presence && (stampData.crop_artifacts?.length > 0 || stampData.annotated_artifact) ? (
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
                      {stampData.annotated_artifact && (
                        <button
                          type="button"
                          onClick={() => setLightboxImage({ title: 'Annotated Stamp / Seal Regions', url: artifactUrl(stampData.annotated_artifact), caption: stampData.details })}
                          className="rounded-lg border border-[#CBD5E1] bg-white overflow-hidden text-left cursor-pointer"
                        >
                          <div className="px-2.5 py-1 bg-slate-50 border-b border-[#EEF2EF] text-[10px] font-bold text-[#334155]">Annotated Document</div>
                          <img src={artifactUrl(stampData.annotated_artifact)} alt="Annotated stamp" className="w-full h-36 object-contain bg-slate-950" />
                        </button>
                      )}
                      {stampData.crop_artifacts?.length > 0 && (
                        <div className="space-y-1.5">
                          <div className="text-[10px] font-bold text-[#334155]">Detected Stamp Crops ({stampData.crop_artifacts.length})</div>
                          <div className="grid grid-cols-2 gap-2">
                            {stampData.crop_artifacts.map((artKey: string, idx: number) => (
                              <button
                                key={artKey}
                                type="button"
                                onClick={() => setLightboxImage({ title: `Detected Stamp #${idx + 1}`, url: artifactUrl(artKey), caption: `Geometry: ${stampData.regions?.[idx]?.geometry_type || 'N/A'}, Circularity: ${stampData.regions?.[idx]?.circularity ?? 'N/A'}` })}
                                className="rounded-lg border border-[#CBD5E1] bg-white p-1.5 cursor-pointer hover:border-[#0B6B3A]"
                              >
                                <img src={artifactUrl(artKey)} alt={`Stamp #${idx + 1}`} className="w-full h-16 object-contain bg-white" />
                                <div className="text-[9.5px] font-mono text-[#64748B] mt-1">Stamp #{idx + 1}</div>
                              </button>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  ) : (
                    <div className="p-2.5 rounded-lg bg-white border border-[#E2E8F0] text-[11px] text-[#64748B]">
                      No stamp/seal crops available ({stampData.stamp_status || 'STAMP_NOT_DETECTED'}).
                    </div>
                  )}
                  <div className="text-[10px] text-[#64748B]">
                    Detecting a stamp does not establish that it was issued by an authorized government office.
                  </div>
                </div>
              </div>
            )}

            {/* TAB 5: ID FORGERY DETECTION (EDGEDOC) */}
            {activeTab === 'edgedoc' && (
              <div className="space-y-3">
                <div className="p-4 rounded-xl bg-[#F8FAFC] border border-[#E2E8F0] space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="font-bold text-[#10241A]">Stage 3 — EdgeDoc ID Forgery Detection &amp; Localization</div>
                    <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${statusBadgeCls(edgedoc?.status || 'MODEL_NOT_CONFIGURED')}`}>
                      {edgedoc?.status || 'MODEL_NOT_CONFIGURED'}
                    </span>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-[11px] text-[#334155]">
                    <div><strong>Model:</strong> EdgeDoc (Dedicated ID Forgery Model — Separate from ResNet-50)</div>
                    <div><strong>Model Loading Status:</strong> <span className="font-mono">{edgedoc?.model_loading_status || 'MODEL_NOT_CONFIGURED'}</span></div>
                    <div><strong>Predicted Classification:</strong> <span className="font-mono">{edgedoc?.predicted_classification ?? 'N/A'}</span></div>
                    <div><strong>Detection Confidence:</strong> <span className="font-mono">{edgedoc?.confidence !== null && edgedoc?.confidence !== undefined ? `${(Number(edgedoc.confidence) * 100).toFixed(1)}%` : 'N/A'}</span></div>
                    <div><strong>Localization Mask:</strong> {edgedoc?.localization_available ? 'Available' : 'Not available'}</div>
                    <div><strong>Execution Time:</strong> <span className="font-mono">{edgedoc?.execution_time_ms !== undefined ? `${edgedoc.execution_time_ms} ms` : 'N/A'}</span></div>
                  </div>

                  <div className="p-3 rounded-lg bg-white border border-[#E2E8F0] text-[11px] text-[#475569]">
                    {edgedoc?.details ||
                      'EdgeDoc checkpoint is not configured in the active environment. No fabricated prediction or localization overlay is displayed.'}
                  </div>

                  <div className="text-[10.5px] text-[#64748B]">
                    <strong>Supported ID Categories:</strong> PhilID / ePhilID, Philippine Driver&apos;s License, Philippine Passport, UMID.{' '}
                    <strong>Excluded:</strong> PhilHealth ID.
                  </div>
                </div>
              </div>
            )}

            {/* TAB 6: STAGE 6 EVIDENCE AGGREGATION */}
            {activeTab === 'aggregation' && (
              <div className="space-y-4">
                <div className="p-4 rounded-xl bg-[#F8FAFC] border border-[#D5E2D9] space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="font-bold text-[#10241A]">Final Document Assessment (Deterministic Rule-Based)</div>
                    <span className={`px-3 py-0.5 rounded-full text-xs font-extrabold border ${statusBadgeCls(assessmentResult)}`}>
                      {assessmentResult}
                    </span>
                  </div>
                  <div className="text-xs text-[#334155] leading-relaxed">{assessmentExplanation}</div>
                  {unavailableChecks.length > 0 && (
                    <div className="p-2.5 rounded-lg bg-amber-50 border border-amber-200 text-amber-800 text-[11px]">
                      <strong>Unavailable Checks:</strong> {unavailableChecks.join(', ')}
                    </div>
                  )}
                </div>

                {/* Consolidated 10-Row Evidence Table */}
                {evidenceTable.length > 0 && (
                  <div className="rounded-xl border border-[#E2E8F0] overflow-x-auto">
                    <table className="w-full text-left border-collapse text-[11px]">
                      <thead className="bg-[#F8FAFC] border-b border-[#E2E8F0] text-[#475569]">
                        <tr>
                          <th className="py-2 px-3 font-bold">Evidence Check</th>
                          <th className="py-2 px-3 font-bold">Result</th>
                          <th className="py-2 px-3 font-bold">Finding</th>
                          <th className="py-2 px-3 font-bold">Visual</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#EEF2EF]">
                        {evidenceTable.map((row, idx) => (
                          <tr key={idx} className="bg-white">
                            <td className="py-2 px-3 font-semibold text-[#10241A]">{row.check}</td>
                            <td className="py-2 px-3">
                              <span className={`px-2 py-0.5 rounded-full text-[9.5px] font-bold border ${statusBadgeCls(row.result)}`}>
                                {row.result}
                              </span>
                            </td>
                            <td className="py-2 px-3 text-[#475569]">{row.finding}</td>
                            <td className="py-2 px-3">
                              {row.artifact ? (
                                <button
                                  type="button"
                                  onClick={() => setLightboxImage({ title: row.check, url: artifactUrl(row.artifact!), caption: row.finding })}
                                  className="text-[#0B6B3A] hover:underline font-semibold cursor-pointer"
                                >
                                  View
                                </button>
                              ) : (
                                <span className="text-[#94A3B8]">—</span>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                {/* Supporting Evidence Gallery */}
                <div className="space-y-2">
                  <div className="font-bold text-[#10241A]">Supporting Evidence Gallery</div>
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={() => setLightboxImage({ title: 'Original Uploaded Document', url: originalUrl })}
                      className="px-3 py-1.5 rounded-lg border border-[#CBD5E1] bg-white hover:bg-[#E8F5EC] text-[11px] font-semibold text-[#10241A] cursor-pointer"
                    >
                      Original Document
                    </button>
                    {[
                      sigData.annotated_artifact && { key: sigData.annotated_artifact, label: 'Annotated Signature' },
                      ...(sigData.crop_artifacts || []).map((k: string, i: number) => ({ key: k, label: `Signature Crop #${i + 1}` })),
                      stampData.annotated_artifact && { key: stampData.annotated_artifact, label: 'Annotated Stamp' },
                      ...(stampData.crop_artifacts || []).map((k: string, i: number) => ({ key: k, label: `Stamp Crop #${i + 1}` })),
                      ...artifactKeys.map((k: string) => ({ key: k, label: k.replace(/_/g, ' ').toUpperCase() })),
                    ]
                      .filter(Boolean)
                      .map((item: any) => (
                        <button
                          key={item.key}
                          type="button"
                          onClick={() => setLightboxImage({ title: item.label, url: artifactUrl(item.key) })}
                          className="px-3 py-1.5 rounded-lg border border-[#CBD5E1] bg-white hover:bg-[#E8F5EC] text-[11px] font-semibold text-[#0B6B3A] cursor-pointer"
                        >
                          {item.label}
                        </button>
                      ))}
                  </div>
                </div>
              </div>
            )}
          </>
        )}
      </div>

      {/* FULL-SIZE IMAGE LIGHTBOX */}
      {lightboxImage && (
        <div
          className="fixed inset-0 z-[60] bg-black/80 flex items-center justify-center p-4"
          onClick={() => setLightboxImage(null)}
        >
          <div
            className="bg-white rounded-2xl max-w-4xl w-full p-4 space-y-3 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-[#EEF2EF] pb-2">
              <div className="font-bold text-sm text-[#10241A]">{lightboxImage.title}</div>
              <button
                type="button"
                onClick={() => setLightboxImage(null)}
                className="px-3 py-1 rounded-lg border border-[#CBD5E1] text-xs font-semibold cursor-pointer hover:bg-slate-50"
              >
                &times; Close
              </button>
            </div>
            <img src={lightboxImage.url} alt={lightboxImage.title} className="w-full max-h-[75vh] object-contain bg-slate-950 rounded-xl" />
            {lightboxImage.caption && <div className="text-xs text-[#475569]">{lightboxImage.caption}</div>}
          </div>
        </div>
      )}
    </div>
  );
}
