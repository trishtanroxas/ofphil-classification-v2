'use client';

import React, { useEffect, useState } from 'react';
import {
  X,
  ZoomIn,
  ZoomOut,
  RotateCcw,
  FileText,
  Activity,
  ScanSearch,
  FileSignature,
  ShieldAlert,
  Scale,
  CheckCircle2,
  AlertTriangle,
  HelpCircle,
  Image as ImageIcon,
} from 'lucide-react';

export interface DocumentAuthenticityModalProps {
  doc: any;
  apiBase?: string;
  details?: { meta?: any; ocr?: any; sig?: any; stamp?: any; auth?: any } | null;
  isRetrying?: boolean;
  onRetry?: (doc: any) => Promise<void> | void;
  onDelete?: (d: any) => void;
  onRefreshDetails?: (doc: any) => Promise<any> | void;
  onClose: () => void;
}

type ModalTab =
  | 'overview'
  | 'progress'
  | 'forensics'
  | 'signature_stamp'
  | 'id_forgery'
  | 'evidence';

const FORENSIC_ARTIFACTS = [
  { key: 'ela', label: 'Error Level Analysis (ELA)', desc: 'JPEG recompression error residual map' },
  { key: 'laplacian', label: 'Laplacian Noise Analysis', desc: 'High-frequency noise residual variance map' },
  { key: 'orb_copy_move', label: 'ORB Copy-Move Detection', desc: 'Keypoint duplication & clone-region links' },
  { key: 'edge_gradient', label: 'Edge Gradient Analysis', desc: 'Sobel/Canny edge sharpness disparity map' },
  { key: 'anomaly_heatmap', label: 'Forensic Anomaly Heatmap', desc: 'Combined spatial map (ELA 50% + Laplacian 25% + Edge 25%)' },
  { key: 'anomaly_overlay', label: 'Anomaly Overlay', desc: 'Spatial anomaly heatmap overlaid on original document' },
];

export function DocumentAuthenticityModal({
  doc,
  apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000/api/v1',
  details,
  onClose,
}: DocumentAuthenticityModalProps) {
  const [activeTab, setActiveTab] = useState<ModalTab>('overview');
  const [progressData, setProgressData] = useState<any>(null);
  const [fullDoc, setFullDoc] = useState<any>(doc);
  const [lightbox, setLightbox] = useState<{ url: string; title: string } | null>(null);
  const [zoom, setZoom] = useState<number>(1);
  const [brokenImages, setBrokenImages] = useState<Record<string, boolean>>({});

  const docId = doc?.id || doc?.document_id;

  useEffect(() => {
    if (!docId) return;
    const token =
      typeof window !== 'undefined'
        ? localStorage.getItem('ofphil_token') || sessionStorage.getItem('ofphil_token')
        : null;
    const authHeaders: Record<string, string> = token
      ? { Authorization: `Bearer ${token}` }
      : {};
    // Fetch latest document state & pipeline progress so modal close/reopen always preserves live status
    fetch(`${apiBase}/documents/${encodeURIComponent(docId)}`, { headers: authHeaders })
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d) setFullDoc((prev: any) => ({ ...prev, ...d }));
      })
      .catch(() => {});

    fetch(`${apiBase}/documents/${encodeURIComponent(docId)}/progress`, { headers: authHeaders })
      .then((r) => (r.ok ? r.json() : null))
      .then((p) => {
        if (p) setProgressData(p);
      })
      .catch(() => {});
  }, [docId, apiBase]);

  const artifactUrl = (name: string) =>
    `${apiBase}/documents/${encodeURIComponent(docId)}/artifacts/${encodeURIComponent(name)}`;
  const originalUrl = `${apiBase}/documents/${encodeURIComponent(docId)}/download`;

  const openLightbox = (url: string, title: string) => {
    setZoom(1);
    setLightbox({ url, title });
  };

  const cls = fullDoc?.classification_result || {};
  const ocr = fullDoc?.ocr_result || {};
  const forensics = fullDoc?.forensics_result || {};
  const sig = fullDoc?.signature_result || {};
  const logo = fullDoc?.logo_result || {};
  const stamp = fullDoc?.stamp_result || {};
  const edgedoc = fullDoc?.edgedoc_result || {};
  const stage4c = fullDoc?.stage4c_result || {};
  const validation = fullDoc?.validation_result || {};
  const auth = fullDoc?.authenticity_result || {};

  const assessmentResult = auth?.assessment_result || 'INCONCLUSIVE';
  const badgeColor =
    assessmentResult === 'AUTHENTIC'
      ? 'bg-emerald-100 text-emerald-800 border-emerald-300'
      : assessmentResult === 'COUNTERFEIT'
        ? 'bg-red-100 text-red-800 border-red-300'
        : assessmentResult === 'NEEDS_VERIFICATION'
          ? 'bg-amber-100 text-amber-800 border-amber-300'
          : 'bg-slate-100 text-slate-800 border-slate-300';

  const tabs: { id: ModalTab; label: string; icon: React.ReactNode }[] = [
    { id: 'overview', label: '1. Overview & OCR', icon: <FileText className="w-3.5 h-3.5" /> },
    { id: 'progress', label: '2. Pipeline Progress', icon: <Activity className="w-3.5 h-3.5" /> },
    { id: 'forensics', label: '3. Digital Forensics', icon: <ScanSearch className="w-3.5 h-3.5" /> },
    { id: 'signature_stamp', label: '4. Elements & Strokes', icon: <FileSignature className="w-3.5 h-3.5" /> },
    { id: 'id_forgery', label: '5. Forgery Analysis', icon: <ShieldAlert className="w-3.5 h-3.5" /> },
    { id: 'evidence', label: '6. Validation & Evidence', icon: <Scale className="w-3.5 h-3.5" /> },
  ];

  const [blobUrls, setBlobUrls] = useState<Record<string, string>>({});

  const ensureAuthorizedImage = (url: string) => {
    if (!url || blobUrls[url] || brokenImages[url]) return;
    // Mark as loading via a ref-less check by fetching once
    const token =
      typeof window !== 'undefined'
        ? localStorage.getItem('ofphil_token') || sessionStorage.getItem('ofphil_token')
        : null;
    const headers: Record<string, string> = token ? { Authorization: `Bearer ${token}` } : {};
    fetch(url, { headers })
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.blob();
      })
      .then((blob) => {
        const objUrl = URL.createObjectURL(blob);
        setBlobUrls((prev) => {
          if (prev[url]) {
            URL.revokeObjectURL(objUrl);
            return prev;
          }
          return { ...prev, [url]: objUrl };
        });
      })
      .catch(() => {
        setBrokenImages((prev) => ({ ...prev, [url]: true }));
      });
  };

  useEffect(() => {
    return () => {
      Object.values(blobUrls).forEach((u) => {
        try {
          URL.revokeObjectURL(u);
        } catch {}
      });
    };
  }, []);

  const renderArtifactCard = (key: string, title: string, subtitle?: string, customUrl?: string) => {
    const url = customUrl || artifactUrl(key);
    const isBroken = brokenImages[url];
    const resolvedSrc = blobUrls[url];
    if (!resolvedSrc && !isBroken) {
      ensureAuthorizedImage(url);
    }
    return (
      <div key={key} className="border border-slate-200 rounded-xl bg-white overflow-hidden flex flex-col">
        <div className="px-3 py-2 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
          <div>
            <div className="text-xs font-bold text-slate-800">{title}</div>
            {subtitle && <div className="text-[10.5px] text-slate-500">{subtitle}</div>}
          </div>
          {!isBroken && resolvedSrc && (
            <button
              type="button"
              onClick={() => openLightbox(resolvedSrc, title)}
              className="text-[11px] font-semibold text-emerald-700 hover:underline flex items-center gap-1"
            >
              <ZoomIn className="w-3.5 h-3.5" /> Zoom
            </button>
          )}
        </div>
        <div className="p-2 flex-1 flex items-center justify-center bg-slate-950/5 min-h-[160px]">
          {isBroken ? (
            <div className="text-center text-slate-400 text-xs py-6 px-3 flex flex-col items-center gap-1.5">
              <ImageIcon className="w-6 h-6 opacity-50" />
              <span>Artifact not available for this document</span>
            </div>
          ) : !resolvedSrc ? (
            <div className="text-center text-slate-400 text-xs py-6 px-3">Loading preview...</div>
          ) : (
            <img
              src={resolvedSrc}
              alt={title}
              onClick={() => openLightbox(resolvedSrc, title)}
              onError={() => setBrokenImages((prev) => ({ ...prev, [url]: true }))}
              className="max-h-52 object-contain rounded cursor-zoom-in"
            />
          )}
        </div>
      </div>
    );
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-6xl max-h-[92vh] flex flex-col overflow-hidden">
        {/* Header */}
        <div className="px-5 py-3.5 bg-[#0B6B3A] text-white flex items-center justify-between shrink-0">
          <div>
            <h2 className="text-sm font-bold tracking-tight">
              Document Authenticity &amp; Forensic Verification — {fullDoc?.filename || docId}
            </h2>
            <p className="text-[11px] text-emerald-100">
              Patient: {fullDoc?.patient_id} · Type: {fullDoc?.doc_type || fullDoc?.document_type || 'N/A'} · SHA-256:{' '}
              <span className="font-mono">{(fullDoc?.sha256_hash || 'N/A').slice(0, 16)}…</span>
            </p>
          </div>
          <div className="flex items-center gap-2.5">
            <span className={`px-2.5 py-1 rounded-full text-[11px] font-bold border ${badgeColor}`}>
              {assessmentResult}
            </span>
            <button
              type="button"
              onClick={onClose}
              className="p-1.5 rounded-lg hover:bg-white/15 transition"
              aria-label="Close modal"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* 6-Tab Navigation */}
        <div className="px-4 py-2 bg-slate-50 border-b border-slate-200 flex flex-wrap gap-1.5 shrink-0">
          {tabs.map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setActiveTab(t.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition border ${
                activeTab === t.id
                  ? 'bg-[#E8F5EC] border-[#0B6B3A] text-[#0B6B3A]'
                  : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-100'
              }`}
            >
              {t.icon}
              <span>{t.label}</span>
            </button>
          ))}
        </div>

        {/* Tab Body */}
        <div className="flex-1 overflow-y-auto p-5 space-y-4 text-xs">
          {/* TAB 1: Overview & OCR */}
          {activeTab === 'overview' && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-3">
                <div className="p-3.5 rounded-xl border border-slate-200 bg-slate-50 space-y-1.5">
                  <div className="font-bold text-slate-800 uppercase text-[11px]">Document Classification (ResNet-50)</div>
                  <div>Predicted Category: <span className="font-semibold">{cls?.category_name || 'Not Evaluated'}</span></div>
                  <div>
                    Model Status:{' '}
                    <span className="font-mono font-semibold text-slate-700">
                      {cls?.model_loading_status || cls?.classification_status || 'NOT_EVALUATED'}
                    </span>
                  </div>
                  {typeof cls?.confidence === 'number' && (
                    <div>Classification Confidence: <span className="font-semibold">{(cls.confidence <= 1 ? cls.confidence * 100 : cls.confidence).toFixed(1)}%</span></div>
                  )}
                </div>

                <div className="p-3.5 rounded-xl border border-slate-200 bg-white space-y-2">
                  <div className="font-bold text-slate-800 uppercase text-[11px]">
                    Document Information Extraction
                  </div>
                  <div className="text-[11px] text-slate-600">
                    Status: <span className="font-semibold">{ocr?.status || 'NOT_EVALUATED'}</span>
                    {typeof ocr?.confidence_score === 'number' && (
                      <> · Extraction Confidence: <span className="font-semibold">{(ocr.confidence_score <= 1 ? ocr.confidence_score * 100 : ocr.confidence_score).toFixed(1)}%</span></>
                    )}
                  </div>
                  {ocr?.unavailable_reason && (
                    <div className="text-[11px] text-amber-700 bg-amber-50 border border-amber-200 rounded px-2.5 py-1.5">
                      {ocr.unavailable_reason}
                    </div>
                  )}
                  <pre className="p-3 rounded-lg bg-slate-950 text-slate-100 text-[11px] whitespace-pre-wrap max-h-60 overflow-y-auto font-mono">
                    {ocr?.extracted_text || fullDoc?.extracted_text || 'No text extracted.'}
                  </pre>
                </div>
              </div>
              <div>{renderArtifactCard('original', 'Original Uploaded Document', fullDoc?.filename, originalUrl)}</div>
            </div>
          )}

          {/* TAB 2: Pipeline Progress */}
          {activeTab === 'progress' && (
            <div className="space-y-3">
              <div className="p-3.5 rounded-xl border border-slate-200 bg-slate-50 flex items-center justify-between">
                <div>
                  <div className="font-bold text-slate-800">Overall Pipeline Status</div>
                  <div className="text-[11px] text-slate-500">
                    Persisted on backend — closing and reopening this modal preserves stage status.
                  </div>
                </div>
                <span className="px-3 py-1 rounded-full bg-emerald-100 text-emerald-800 font-bold text-xs">
                  {progressData?.processing_status || fullDoc?.processing_state?.processing_status || 'COMPLETED'}
                </span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {(progressData?.stages || [
                  { label: 'Preprocessing — Quality Assessment, Cleaning, Standardization & Security', status: 'COMPLETED' },
                  { label: 'Stage 1 — Document Classification (ResNet-50)', status: cls?.model_loading_status || 'NOT_EVALUATED' },
                  { label: 'Stage 2 — Document Information Extraction', status: ocr?.status || 'NOT_EVALUATED' },
                  { label: 'Stage 3 — Element Localization (YOLO11n: Signature, Logo, Seal/Stamp)', status: sig?.signature_status || 'NOT_EVALUATED' },
                  { label: 'Stage 4 — Authenticity & Manipulation Analysis (4A, 4B, 4C & Forensics)', status: edgedoc?.status || forensics?.ela_analysis?.status || 'NOT_EVALUATED' },
                  { label: 'Stage 5 — Information Validation & Consolidated Output', status: auth?.assessment_result || 'INCONCLUSIVE' },
                ]).map((st: any, idx: number) => (
                  <div key={idx} className="p-3 rounded-xl border border-slate-200 bg-white space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-slate-700">{st.label || st.stage || st.name}</span>
                      <span className="px-2 py-0.5 rounded bg-slate-100 border border-slate-200 font-mono text-[10.5px] shrink-0">
                        {st.status}
                      </span>
                    </div>
                    {st.details && <div className="text-[11px] text-slate-500">{st.details}</div>}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* TAB 3: Digital Forensics */}
          {activeTab === 'forensics' && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                {FORENSIC_ARTIFACTS.map((item) => renderArtifactCard(item.key, item.label, item.desc))}
              </div>
              <div className="p-3.5 rounded-xl border border-slate-200 bg-slate-50">
                <div className="font-bold text-slate-800 uppercase text-[11px] mb-1">
                  Metadata Analysis (Non-Spatial — Excluded from Anomaly Heatmap)
                </div>
                <div className="text-slate-700">
                  Status: <span className="font-mono font-semibold">{forensics?.metadata_analysis?.status || 'NOT_EVALUATED'}</span> —{' '}
                  {forensics?.metadata_analysis?.details || 'No EXIF metadata details available.'}
                </div>
              </div>
            </div>
          )}

          {/* TAB 4: Element Localization (Signature, Logo, Seal/Stamp & Stroke Segmentation) */}
          {activeTab === 'signature_stamp' && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="p-3.5 rounded-xl border border-slate-200 bg-slate-50 space-y-1.5">
                  <div className="font-bold text-slate-800 uppercase text-[11px]">Signature Localization &amp; Stroke</div>
                  <div>Status: <span className="font-mono font-semibold">{sig?.signature_status || 'NOT_EVALUATED'}</span></div>
                  <div>Detected Regions: <span className="font-semibold">{sig?.signatures_detected_count ?? 0}</span></div>
                  <div>Detector: <span className="font-mono text-[10.5px]">{sig?.localization_source || 'OpenCV Fallback'}</span></div>
                  <div className="text-[11px] text-slate-600">{sig?.details || 'Presence detection and stroke segmentation only.'}</div>
                </div>
                <div className="p-3.5 rounded-xl border border-slate-200 bg-slate-50 space-y-1.5">
                  <div className="font-bold text-slate-800 uppercase text-[11px]">Logo Localization</div>
                  <div>Status: <span className="font-mono font-semibold">{logo?.logo_status || 'NOT_EVALUATED'}</span></div>
                  <div>Detected Regions: <span className="font-semibold">{logo?.logos_detected_count ?? 0}</span></div>
                  <div>YOLO11n Status: <span className="font-mono text-[10.5px]">{logo?.yolo11n_status || 'MODEL_NOT_CONFIGURED'}</span></div>
                  <div className="text-[11px] text-slate-600">{logo?.details || 'Institutional emblem/logo localization.'}</div>
                </div>
                <div className="p-3.5 rounded-xl border border-slate-200 bg-slate-50 space-y-1.5">
                  <div className="font-bold text-slate-800 uppercase text-[11px]">Stamp &amp; Seal Localization</div>
                  <div>Status: <span className="font-mono font-semibold">{stamp?.stamp_status || 'NOT_EVALUATED'}</span></div>
                  <div>Detected Regions: <span className="font-semibold">{stamp?.stamps_detected_count ?? 0}</span></div>
                  <div>Reference Matching: <span className="font-mono font-semibold">{stamp?.reference_matching?.status || 'NOT_EVALUATED'}</span></div>
                  <div className="text-[11px] text-slate-600">{stamp?.details || 'Geometric detection does not verify issuing-authority legitimacy.'}</div>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
                {renderArtifactCard('original_sig_view', 'Original Document', fullDoc?.filename, originalUrl)}
                {renderArtifactCard('annotated_signatures', 'Annotated Signature Boxes', 'Localized signature bounding boxes')}
                {renderArtifactCard('annotated_logos', 'Annotated Logo Boxes', 'Localized institutional emblem/logo boxes')}
                {renderArtifactCard('annotated_stamps', 'Annotated Stamp Boxes', 'Localized stamp/seal bounding boxes')}
              </div>

              {Array.isArray(sig?.stroke_artifacts) && sig.stroke_artifacts.length > 0 && (
                <div>
                  <div className="font-bold text-slate-800 uppercase text-[11px] mb-2">Signature Ink Segmentation &amp; Thinned Stroke Overlay</div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {sig.stroke_artifacts.map((strokeName: string, i: number) =>
                      renderArtifactCard(strokeName, `Signature Stroke Segmentation #${i + 1}`, 'Original Crop | Segmented Ink Mask | Thinned Skeleton')
                    )}
                  </div>
                </div>
              )}

              {Array.isArray(sig?.crop_artifacts) && sig.crop_artifacts.length > 0 && (
                <div>
                  <div className="font-bold text-slate-800 uppercase text-[11px] mb-2">Detected Signature Crops</div>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    {sig.crop_artifacts.map((cropName: string, i: number) =>
                      renderArtifactCard(cropName, `Signature Crop #${i + 1}`)
                    )}
                  </div>
                </div>
              )}

              {Array.isArray(logo?.crop_artifacts) && logo.crop_artifacts.length > 0 && (
                <div>
                  <div className="font-bold text-slate-800 uppercase text-[11px] mb-2">Detected Logo Crops</div>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    {logo.crop_artifacts.map((cropName: string, i: number) =>
                      renderArtifactCard(cropName, `Logo Crop #${i + 1}`)
                    )}
                  </div>
                </div>
              )}

              {Array.isArray(stamp?.crop_artifacts) && stamp.crop_artifacts.length > 0 && (
                <div>
                  <div className="font-bold text-slate-800 uppercase text-[11px] mb-2">Detected Stamp Crops</div>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    {stamp.crop_artifacts.map((cropName: string, i: number) =>
                      renderArtifactCard(cropName, `Stamp Crop #${i + 1}`)
                    )}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* TAB 5: Stage 4A / 4B / 4C Authenticity & Manipulation Analysis */}
          {activeTab === 'id_forgery' && (
            <div className="space-y-4">
              <div className="p-4 rounded-xl border border-slate-200 bg-slate-50 space-y-2">
                <div className="font-bold text-slate-800 uppercase text-[11px]">
                  {edgedoc?.model_name || 'Stage 4A / 4B Forgery & Manipulation Detection (EfficientNetV2-S)'}
                </div>
                <div>Status: <span className="font-mono font-bold">{edgedoc?.status || 'MODEL_NOT_CONFIGURED'}</span></div>
                <div>Model Loading Status: <span className="font-mono">{edgedoc?.model_loading_status || 'NOT_LOADED'}</span></div>
                {edgedoc?.predicted_label && (
                  <div>Predicted Label: <span className="font-mono font-semibold">{edgedoc.predicted_label}</span></div>
                )}
                {typeof edgedoc?.manipulation_probability === 'number' && (
                  <div>
                    Manipulation Probability:{' '}
                    <span className="font-mono font-semibold">
                      {(edgedoc.manipulation_probability * 100).toFixed(2)}%
                    </span>
                    {typeof edgedoc?.threshold === 'number' && (
                      <span className="text-slate-500"> (threshold: {(edgedoc.threshold * 100).toFixed(0)}%)</span>
                    )}
                  </div>
                )}
                <div>Stage 4A Scope: Unified EfficientNetV2-S V6 (Government IDs &amp; Supporting Documents; T=1.35, thr=0.28)</div>
                <div className="text-slate-600">{edgedoc?.details || 'Trained Stage 4A checkpoint not configured. No predictions fabricated.'}</div>
                <div className="text-[11px] text-amber-700 bg-amber-50 border border-amber-200 rounded px-2 py-1">
                  Supplementary screening evidence only — never used for automatic patient disqualification.
                </div>
              </div>
              <div className="p-4 rounded-xl border border-slate-200 bg-slate-50 space-y-1.5">
                <div className="font-bold text-slate-800 uppercase text-[11px]">
                  Stage 4B — Element-Level Forensic Analysis (OpenCV + scikit-image)
                </div>
                <div>Analysis Status: <span className="font-mono font-semibold">{stage4c?.model_loading_status || 'STAGE4B_OPENCV_SKIMAGE_ACTIVE'}</span></div>
                <div>Localized Elements Analyzed: <span className="font-semibold">{fullDoc?.stage4b_element_forensics?.elements_analyzed ?? stage4c?.elements_inspected ?? 0}</span></div>
                <div className="text-slate-600">{fullDoc?.stage4b_element_forensics?.summary || stage4c?.details || 'No localized elements detected for forensic measurement.'}</div>
                {fullDoc?.stage4c_structural_forensics && (
                  <div className="pt-1 border-t border-slate-200 text-slate-700">
                    <span className="font-semibold">Stage 4C Structural Forensics:</span>{' '}
                    {fullDoc.stage4c_structural_forensics.summary || fullDoc.stage4c_structural_forensics.status || 'Completed'}
                  </div>
                )}
              </div>
              {edgedoc?.localization_artifact && (
                <div className="max-w-md">
                  {renderArtifactCard(edgedoc.localization_artifact, 'Forgery Localization Overlay')}
                </div>
              )}
            </div>
          )}

          {/* TAB 6: Stage 5 Information Validation & Evidence Output */}
          {activeTab === 'evidence' && (
            <div className="space-y-4">
              {validation?.status && (
                <div className="p-3.5 rounded-xl border border-slate-200 bg-slate-50 space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-slate-800 uppercase text-[11px]">Stage 5 — Information Validation Cross-Checks</span>
                    <span className="px-2.5 py-0.5 rounded-full bg-slate-200/70 text-slate-800 font-mono text-[10.5px] font-bold">
                      {validation.status}
                    </span>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-2 text-[11px] text-slate-700">
                    <div>Extract Text Check: <span className="font-mono font-semibold">{validation?.cross_checks?.extract_text_check || 'N/A'}</span></div>
                    <div>Document Type Check: <span className="font-mono font-semibold">{validation?.cross_checks?.document_type_check || 'N/A'}</span></div>
                    <div>Localized Elements: <span className="font-mono font-semibold">{validation?.cross_checks?.localized_elements_check || 'N/A'}</span></div>
                  </div>
                  <div className="text-[11px] text-slate-600">{validation?.details}</div>
                </div>
              )}
              <div className="p-4 rounded-xl border border-slate-200 bg-slate-50 space-y-2">
                <div className="flex items-center justify-between">
                  <div className="font-bold text-slate-800 uppercase text-[11px]">Consolidated Document Evidence Report</div>
                  <span className={`px-3 py-1 rounded-full text-xs font-bold border ${badgeColor}`}>
                    {assessmentResult}
                  </span>
                </div>
                <p className="text-slate-700 leading-relaxed">
                  {auth?.assessment_explanation || auth?.reason || 'No aggregation explanation available.'}
                </p>
                <p className="text-[11px] text-slate-500 italic">
                  {auth?.disclaimer || 'Automated forensic screening provides supporting evidence only and never automatically rejects a patient.'}
                </p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                <div className="p-3 rounded-xl border border-emerald-200 bg-emerald-50/50">
                  <div className="font-bold text-emerald-800 flex items-center gap-1.5 mb-1">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Passed Checks ({(auth?.passed_checks || []).length})
                  </div>
                  <ul className="list-disc pl-4 space-y-0.5 text-emerald-900">
                    {(auth?.passed_checks || []).length === 0 ? <li>None</li> : auth.passed_checks.map((c: string) => <li key={c}>{c}</li>)}
                  </ul>
                </div>
                <div className="p-3 rounded-xl border border-red-200 bg-red-50/50">
                  <div className="font-bold text-red-800 flex items-center gap-1.5 mb-1">
                    <AlertTriangle className="w-3.5 h-3.5" /> Suspicious Findings ({(auth?.suspicious_findings || []).length})
                  </div>
                  <ul className="list-disc pl-4 space-y-0.5 text-red-900">
                    {(auth?.suspicious_findings || []).length === 0 ? <li>None</li> : auth.suspicious_findings.map((c: string) => <li key={c}>{c}</li>)}
                  </ul>
                </div>
                <div className="p-3 rounded-xl border border-amber-200 bg-amber-50/50">
                  <div className="font-bold text-amber-800 flex items-center gap-1.5 mb-1">
                    <HelpCircle className="w-3.5 h-3.5" /> Unevaluated Checks ({(auth?.unevaluated_checks || []).length})
                  </div>
                  <ul className="list-disc pl-4 space-y-0.5 text-amber-900">
                    {(auth?.unevaluated_checks || []).length === 0 ? <li>None</li> : auth.unevaluated_checks.map((c: string) => <li key={c}>{c}</li>)}
                  </ul>
                </div>
              </div>

              {/* 10-Row Evidence Table */}
              <div className="border border-slate-200 rounded-xl overflow-hidden">
                <table className="w-full text-left border-collapse text-xs">
                  <thead className="bg-slate-100 text-slate-600 text-[10.5px] uppercase">
                    <tr>
                      <th className="py-2 px-3">Check / Module</th>
                      <th className="py-2 px-3">Result</th>
                      <th className="py-2 px-3">Finding</th>
                      <th className="py-2 px-3">Artifact</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    {(auth?.evidence_table || []).length === 0 ? (
                      <tr>
                        <td colSpan={4} className="py-4 text-center text-slate-400">
                          Run document processing to populate the 10-row evidence table.
                        </td>
                      </tr>
                    ) : (
                      auth.evidence_table.map((row: any, i: number) => (
                        <tr key={i} className="hover:bg-slate-50">
                          <td className="py-2 px-3 font-semibold text-slate-800">{row.check}</td>
                          <td className="py-2 px-3 font-mono text-[11px]">{row.result}</td>
                          <td className="py-2 px-3 text-slate-600">{row.finding}</td>
                          <td className="py-2 px-3">
                            {row.artifact ? (
                              <button
                                type="button"
                                onClick={() => openLightbox(artifactUrl(row.artifact), row.check)}
                                className="text-emerald-700 font-semibold hover:underline"
                              >
                                View
                              </button>
                            ) : (
                              <span className="text-slate-400">—</span>
                            )}
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Lightbox with Zoom */}
      {lightbox && (
        <div
          className="fixed inset-0 z-[60] bg-black/85 flex flex-col items-center justify-center p-4"
          onClick={() => setLightbox(null)}
        >
          <div
            className="w-full max-w-5xl flex items-center justify-between text-white mb-3 px-2"
            onClick={(e) => e.stopPropagation()}
          >
            <span className="font-bold text-sm">{lightbox.title}</span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setZoom((z) => Math.max(0.5, +(z - 0.25).toFixed(2)))}
                className="p-1.5 rounded bg-white/15 hover:bg-white/25"
                title="Zoom Out"
              >
                <ZoomOut className="w-4 h-4" />
              </button>
              <span className="font-mono text-xs w-12 text-center">{Math.round(zoom * 100)}%</span>
              <button
                type="button"
                onClick={() => setZoom((z) => Math.min(3, +(z + 0.25).toFixed(2)))}
                className="p-1.5 rounded bg-white/15 hover:bg-white/25"
                title="Zoom In"
              >
                <ZoomIn className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={() => setZoom(1)}
                className="p-1.5 rounded bg-white/15 hover:bg-white/25"
                title="Reset Zoom"
              >
                <RotateCcw className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={() => setLightbox(null)}
                className="p-1.5 rounded bg-red-600 hover:bg-red-500 ml-2"
                title="Close Lightbox"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>
          <div
            className="flex-1 w-full overflow-auto flex items-center justify-center"
            onClick={(e) => e.stopPropagation()}
          >
            <img
              src={lightbox.url}
              alt={lightbox.title}
              style={{ transform: `scale(${zoom})`, transformOrigin: 'center center' }}
              className="max-h-[80vh] object-contain transition-transform duration-150 rounded shadow-2xl"
            />
          </div>
        </div>
      )}
    </div>
  );
}
