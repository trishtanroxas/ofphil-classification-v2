'use client';

import { API_BASE_URL } from '@/lib/api';
import React, { useEffect, useMemo, useState } from 'react';
import { resolveDocumentAssessment } from '@/lib/documentAssessment';
import {
  X,
  ZoomIn,
  ZoomOut,
  RotateCcw,
  FileText,
  FileSignature,
  ShieldAlert,
  Scale,
  CheckCircle2,
  AlertTriangle,
  HelpCircle,
  Image as ImageIcon,
  ChevronDown,
  ChevronRight,
  Info,
  Maximize2,
  Minimize2,
  ScanText,
  Layers,
  ClipboardCheck,
  ShieldCheck,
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
  | 'classification'
  | 'ocr'
  | 'elements'
  | 'element_binary'
  | 'manipulation'
  | 'forensics'
  | 'requirements'
  | 'validation'
  | 'summary';

const FORENSIC_ARTIFACTS = [
  { key: 'ela', label: 'Error Level Analysis (ELA)', desc: 'Compression residual map' },
  { key: 'laplacian', label: 'Noise Residual Map', desc: 'High-frequency noise variance' },
  { key: 'orb_copy_move', label: 'Copy-Move Keypoints', desc: 'Duplicated region links' },
  { key: 'edge_gradient', label: 'Edge Gradient Map', desc: 'Edge sharpness disparity' },
  { key: 'anomaly_heatmap', label: 'Anomaly Heatmap', desc: 'Combined spatial anomaly map' },
  { key: 'anomaly_overlay', label: 'Anomaly Overlay', desc: 'Heatmap overlaid on document' },
];

function humanizeLabel(raw?: string | null): string {
  if (!raw) return 'Not available';
  return String(raw)
    .replace(/[_-]+/g, ' ')
    .trim()
    .toLowerCase()
    .replace(/\b\w/g, (c) => c.toUpperCase())
    .replace(/\bId\b/g, 'ID')
    .replace(/\bOcr\b/g, 'OCR')
    .replace(/\bMsw\b/g, 'MSW');
}

function maskIdNumber(raw?: string | null): string | null {
  if (!raw) return null;
  const clean = raw.trim();
  if (clean.length <= 4) return '••••';
  return `${'•'.repeat(Math.max(4, clean.length - 4))}${clean.slice(-4)}`;
}

function extractStructuredFields(categoryRaw: string, text: string): { label: string; value: string }[] {
  const cat = (categoryRaw || '').toLowerCase();
  const lines = (text || '')
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter(Boolean);
  const full = lines.join('\n');

  const matchFirst = (patterns: RegExp[]): string | null => {
    for (const rx of patterns) {
      const m = full.match(rx);
      if (m && m[1] && m[1].trim().length >= 2) {
        const val = m[1].trim().replace(/\s+/g, ' ');
        // Guard against treating issuing officers as patient/beneficiary
        if (!/\b(punong barangay|barangay captain|secretary|chairman|mayor|officer)\b/i.test(val)) {
          return val;
        }
      }
    }
    return null;
  };

  if (cat.includes('indigency')) {
    return [
      {
        label: 'Full Name of Beneficiary',
        value:
          matchFirst([
            /certify\s+that\s+(?:mr\.?|ms\.?|mrs\.?)?\s*([A-Z][A-Za-z.\s,'-]{3,60}?)(?:,|\s+of\s+legal|\s+is\s+a|\n)/i,
            /beneficiary\s*[:\-]\s*([^\n]{3,60})/i,
          ]) || 'Not extracted',
      },
      {
        label: 'Purpose',
        value:
          matchFirst([
            /purpose\s*(?:of)?\s*[:\-]?\s*([^\n.]{4,90})/i,
            /for\s+(medical\s+assistance|financial\s+assistance|hospitalization|charity\s+assistance|burial\s+assistance|educational\s+assistance)[^\n.]*/i,
          ]) || 'Not extracted',
      },
      {
        label: 'Date Issued',
        value:
          matchFirst([
            /(?:issued|given)\s+(?:this\s+)?([0-9]{1,2}(?:st|nd|rd|th)?\s+day\s+of\s+[A-Za-z]+\s*,?\s*[0-9]{4})/i,
            /(?:date\s+issued|date)\s*[:\-]\s*([A-Za-z0-9,\s/\-]{6,30})/i,
          ]) || 'Not extracted',
      },
    ];
  }

  if (cat.includes('government') || cat.includes('id') || cat.includes('license') || cat.includes('passport') || cat.includes('philid') || cat.includes('umid')) {
    const idType =
      /driver'?s?\s+license/i.test(full)
        ? "Driver's License"
        : /philippine\s+identification|philsys|philid/i.test(full)
          ? 'Philippine Identification (PhilID)'
          : /passport/i.test(full)
            ? 'Philippine Passport'
            : /umid|unified\s+multi/i.test(full)
              ? 'UMID'
              : 'Not extracted';
    const rawIdNo = matchFirst([
      /(?:license\s*no\.?|id\s*no\.?|crn|pcn|passport\s*no\.?)\s*[:\-]?\s*([A-Z0-9\-]{5,24})/i,
    ]);
    return [
      {
        label: 'Full Name',
        value:
          matchFirst([
            /(?:last\s*name|name)\s*[:\-]?\s*([A-Z][A-Za-z,\s.'-]{4,60})/i,
          ]) || 'Not extracted',
      },
      {
        label: 'Date of Birth',
        value:
          matchFirst([
            /(?:date\s+of\s+birth|birth\s*date|dob)\s*[:\-]?\s*([A-Za-z0-9,/\-\s]{6,25})/i,
          ]) || 'Not extracted',
      },
      {
        label: 'Address',
        value:
          matchFirst([/(?:address)\s*[:\-]?\s*([^\n]{6,100})/i]) || 'Not extracted',
      },
      { label: 'ID Type', value: idType },
      { label: 'Masked ID Number', value: maskIdNumber(rawIdNo) || 'Not extracted' },
      {
        label: 'Expiration Date',
        value:
          matchFirst([
            /(?:expiration\s+date|valid\s+until|expiry)\s*[:\-]?\s*([A-Za-z0-9,/\-\s]{6,25})/i,
          ]) || 'Not extracted',
      },
    ];
  }

  if (cat.includes('electric') || cat.includes('water') || cat.includes('bill')) {
    return [
      {
        label: 'Account Holder',
        value:
          matchFirst([
            /(?:account\s+name|customer\s+name|name)\s*[:\-]\s*([^\n]{3,60})/i,
          ]) || 'Not extracted',
      },
      {
        label: 'Service Address',
        value:
          matchFirst([
            /(?:service\s+address|address)\s*[:\-]\s*([^\n]{6,100})/i,
          ]) || 'Not extracted',
      },
      {
        label: 'Billing Period',
        value:
          matchFirst([
            /(?:billing\s+period|bill\s+period|statement\s+date)\s*[:\-]\s*([^\n]{5,50})/i,
          ]) || 'Not extracted',
      },
    ];
  }

  if (cat.includes('medical')) {
    return [
      {
        label: 'Patient Name',
        value:
          matchFirst([/(?:patient\s*name|name)\s*[:\-]\s*([^\n]{3,60})/i]) || 'Not extracted',
      },
      {
        label: 'Diagnosis',
        value:
          matchFirst([/(?:diagnosis|impression)\s*[:\-]\s*([^\n]{3,100})/i]) || 'Not extracted',
      },
      {
        label: 'Date Issued',
        value:
          matchFirst([/(?:date\s+issued|date)\s*[:\-]\s*([A-Za-z0-9,\s/\-]{6,30})/i]) || 'Not extracted',
      },
      {
        label: 'Attending Physician',
        value:
          matchFirst([
            /(?:attending\s+physician|physician|doctor)\s*[:\-]\s*([^\n]{3,60})/i,
            /(Dr\.?\s+[A-Z][A-Za-z.\s'-]{3,50})/,
          ]) || 'Not extracted',
      },
    ];
  }

  return [
    { label: 'Extracted Text Status', value: full ? 'Text extracted (expand below to review)' : 'Not extracted' },
  ];
}

export function DocumentAuthenticityModal({
  doc,
  apiBase = API_BASE_URL,
  onClose,
}: DocumentAuthenticityModalProps) {
  const [activeTab, setActiveTab] = useState<ModalTab>('classification');
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [progressData, setProgressData] = useState<any>(null);
  const [fullDoc, setFullDoc] = useState<any>(doc);
  const [lightbox, setLightbox] = useState<{ url: string; title: string } | null>(null);
  const [zoom, setZoom] = useState<number>(1);
  const [brokenImages, setBrokenImages] = useState<Record<string, boolean>>({});
  const [blobUrls, setBlobUrls] = useState<Record<string, string>>({});

  // Expandable disclosures (collapsed by default for clean MSW UX)
  const [showRawOcr, setShowRawOcr] = useState(false);
  const [showProcessingStatus, setShowProcessingStatus] = useState(false);
  const [showElementTech, setShowElementTech] = useState(false);
  const [showForensicVisuals, setShowForensicVisuals] = useState(false);
  const [showForensicTech, setShowForensicTech] = useState(false);
  const [editingCategory, setEditingCategory] = useState(false);
  const [selectedCategory, setSelectedCategory] = useState('government_id');
  const [savingCategory, setSavingCategory] = useState(false);

  const handleSaveCategoryCorrection = async () => {
    if (!docId || savingCategory) return;
    setSavingCategory(true);
    try {
      const res = await fetch(`${apiBase}/documents/${encodeURIComponent(docId)}/category`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
        body: JSON.stringify({
          category: selectedCategory,
          reason: 'Authorized MSW category correction from verification modal',
        }),
      });
      if (res.ok) {
        const updated = await res.json();
        setFullDoc((prev: any) => ({
          ...prev,
          document_type: updated.document_type,
          canonical_category: updated.canonical_category,
          document_subtype: updated.document_subtype,
          validation_result: updated.validation_result || prev.validation_result,
        }));
        setEditingCategory(false);
      }
    } catch {} finally {
      setSavingCategory(false);
    }
  };

  const docId = doc?.id || doc?.document_id;

  const getAuthHeaders = (): Record<string, string> => {
    const token =
      typeof window !== 'undefined'
        ? localStorage.getItem('ofphil_token') || sessionStorage.getItem('ofphil_token')
        : null;
    return token ? { Authorization: `Bearer ${token}` } : {};
  };

  useEffect(() => {
    if (!docId) return;
    const headers = getAuthHeaders();
    fetch(`${apiBase}/documents/${encodeURIComponent(docId)}`, { headers })
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d) setFullDoc((prev: any) => ({ ...prev, ...d }));
      })
      .catch(() => {});

    fetch(`${apiBase}/documents/${encodeURIComponent(docId)}/progress`, { headers })
      .then((r) => (r.ok ? r.json() : null))
      .then((p) => {
        if (p) setProgressData(p);
      })
      .catch(() => {});
  }, [docId, apiBase]);

  const artifactUrl = (name: string) =>
    `${apiBase}/documents/${encodeURIComponent(docId)}/artifacts/${encodeURIComponent(name)}`;
  const originalUrl = `${apiBase}/documents/${encodeURIComponent(docId)}/download`;

  const ensureAuthorizedImage = (url: string) => {
    if (!url || blobUrls[url] || brokenImages[url]) return;
    fetch(url, { headers: getAuthHeaders() })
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

  const openAuthorizedLightbox = async (url: string, title: string) => {
    setZoom(1);
    if (url.startsWith('blob:')) {
      setLightbox({ url, title });
      return;
    }
    if (blobUrls[url]) {
      setLightbox({ url: blobUrls[url], title });
      return;
    }
    try {
      const r = await fetch(url, { headers: getAuthHeaders() });
      if (!r.ok) return;
      const blob = await r.blob();
      const objUrl = URL.createObjectURL(blob);
      setBlobUrls((prev) => ({ ...prev, [url]: objUrl }));
      setLightbox({ url: objUrl, title });
    } catch {}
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

  const cls = fullDoc?.classification_result || {};
  const ocr = fullDoc?.ocr_result || {};
  const forensics = fullDoc?.forensics_result || {};
  const sig = fullDoc?.signature_result || {};
  const logo = fullDoc?.logo_result || {};
  const stamp = fullDoc?.stamp_result || {};
  const stage4a = fullDoc?.edgedoc_result || fullDoc?.forgery_result || {};
  const stage4b = fullDoc?.stage4b_element_forensics || {};
  const stage4cStruct = fullDoc?.stage4c_structural_forensics || {};
  const acquisition = fullDoc?.acquisition_assessment || {};
  const reliability = fullDoc?.forensic_reliability || {};
  const reliabilityFindings: any[] = Array.isArray(reliability?.findings) ? reliability.findings : [];
  const reliableIndicators = reliabilityFindings.filter((f) => f.evidence_state === 'Potential Indicator Detected');
  const uncertainFindings = reliabilityFindings.filter((f) => f.evidence_state === 'Insufficient Evidence');
  const qualityWarnings = reliabilityFindings.filter((f) => f.evidence_state === 'Image Quality Warning');
  const validation = fullDoc?.validation_result || {};
  const auth = fullDoc?.authenticity_result || {};

  const submittedCategory = humanizeLabel(fullDoc?.doc_type || fullDoc?.document_type || 'Not specified');
  const detectedCategory = humanizeLabel(cls?.category_name || 'Not evaluated');
  const categoryMismatch =
    cls?.category_name &&
    (fullDoc?.doc_type || fullDoc?.document_type) &&
    !submittedCategory.toLowerCase().includes(detectedCategory.toLowerCase()) &&
    !detectedCategory.toLowerCase().includes(submittedCategory.toLowerCase());

  const stage4aEvaluated =
    typeof stage4a?.manipulation_probability === 'number' ||
    String(stage4a?.predicted_label || '').toUpperCase().includes('AUTHENTIC') ||
    String(stage4a?.predicted_label || '').toUpperCase().includes('MANIPULATED');

  const isManipFlagged =
    String(stage4a?.predicted_label || '').toUpperCase().includes('MANIPULATED') ||
    String(stage4a?.status || '').toUpperCase().includes('MANIPULATED') ||
    (typeof stage4a?.manipulation_probability === 'number' &&
      typeof stage4a?.threshold === 'number' &&
      stage4a.manipulation_probability >= stage4a.threshold);

  const canonicalAssessment = resolveDocumentAssessment(fullDoc);
  const headerStatusLabel = canonicalAssessment.label;
  const badgeColor = canonicalAssessment.badgeCls;

  const rawOcrText = ocr?.extracted_text || fullDoc?.extracted_text || '';
  const structuredFields = useMemo<{ label: string; value: string }[]>(() => {
    if (Array.isArray(ocr?.structured_fields) && ocr.structured_fields.length > 0) {
      return ocr.structured_fields.map((f: any) => ({
        label: String(f.label || ''),
        value: String(f.value || 'Not Extracted'),
      }));
    }
    return extractStructuredFields(cls?.category_name || fullDoc?.document_type || '', rawOcrText);
  }, [ocr?.structured_fields, cls?.category_name, fullDoc?.document_type, rawOcrText]);

  const totalDetectedElements =
    (sig?.signatures_detected_count ?? 0) +
    (stamp?.stamps_detected_count ?? 0) +
    (logo?.logos_detected_count ?? 0);
  const totalAnalyzedElements = stage4b?.elements_analyzed ?? stage4b?.elements_evaluated ?? 0;

  const tabs: { id: ModalTab; label: string; icon: React.ReactNode }[] = [
    { id: 'classification', label: '1. Classification', icon: <FileText className="w-3.5 h-3.5" /> },
    { id: 'ocr', label: '2. OCR & Text', icon: <ScanText className="w-3.5 h-3.5" /> },
    { id: 'elements', label: '3. Element Detection', icon: <FileSignature className="w-3.5 h-3.5" /> },
    { id: 'element_binary', label: '4. Element Binary', icon: <Layers className="w-3.5 h-3.5" /> },
    { id: 'manipulation', label: '5. Manipulation', icon: <ShieldAlert className="w-3.5 h-3.5" /> },
    { id: 'forensics', label: '6. Forensics', icon: <Info className="w-3.5 h-3.5" /> },
    { id: 'requirements', label: '7. Requirements', icon: <ClipboardCheck className="w-3.5 h-3.5" /> },
    { id: 'validation', label: '8. Validation', icon: <Scale className="w-3.5 h-3.5" /> },
    { id: 'summary', label: '9. Overall Result', icon: <ShieldCheck className="w-3.5 h-3.5" /> },
  ];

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
            <div className="text-xs font-semibold text-slate-800">{title}</div>
            {subtitle && <div className="text-[11px] text-slate-500">{subtitle}</div>}
          </div>
          {!isBroken && resolvedSrc && (
            <button
              type="button"
              onClick={() => openAuthorizedLightbox(resolvedSrc, title)}
              className="text-[11px] font-semibold text-[#0B6B3A] hover:underline flex items-center gap-1"
            >
              <ZoomIn className="w-3.5 h-3.5" /> Zoom
            </button>
          )}
        </div>
        <div className="p-2 flex-1 flex items-center justify-center bg-slate-50/50 min-h-[150px]">
          {isBroken ? (
            <div className="text-center text-slate-400 text-xs py-6 px-3 flex flex-col items-center gap-1.5">
              <ImageIcon className="w-5 h-5 opacity-50" />
              <span>Preview not available</span>
            </div>
          ) : !resolvedSrc ? (
            <div className="text-center text-slate-400 text-xs py-6 px-3">Loading preview…</div>
          ) : (
            <img
              src={resolvedSrc}
              alt={title}
              onClick={() => openAuthorizedLightbox(resolvedSrc, title)}
              onError={() => setBrokenImages((prev) => ({ ...prev, [url]: true }))}
              className="max-h-52 object-contain rounded cursor-zoom-in"
            />
          )}
        </div>
      </div>
    );
  };

  return (
    <div className={`fixed inset-0 z-50 bg-black/60 flex items-center justify-center ${isFullscreen ? 'p-0' : 'p-4'}`}>
      <div className={`bg-white shadow-2xl border border-slate-200 w-full flex flex-col overflow-hidden ${isFullscreen ? 'h-screen max-w-none rounded-none' : 'rounded-2xl max-w-6xl max-h-[92vh]'}`}>
        {/* Header */}
        <div className="px-5 py-3.5 bg-[#0B6B3A] text-white flex items-center justify-between shrink-0 gap-3">
          <div className="min-w-0">
            <h2 className="text-sm font-bold tracking-tight truncate">
              Document Verification — {fullDoc?.filename || docId}
            </h2>
            <p className="text-[11px] text-emerald-100 truncate">
              Patient: {fullDoc?.patient_id || 'N/A'} · Submitted: {submittedCategory}
            </p>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <span className={`px-2.5 py-1 rounded-full text-[11px] font-semibold border ${badgeColor}`}>
              {headerStatusLabel}
            </span>
            <button
              type="button"
              onClick={() => setIsFullscreen((v) => !v)}
              className="p-1.5 rounded-lg hover:bg-white/15 transition"
              aria-label={isFullscreen ? 'Exit full screen' : 'Expand full screen'}
              title={isFullscreen ? 'Exit full screen' : 'Full-screen view (for Chapter 4 screenshots)'}
            >
              {isFullscreen ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
            </button>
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

        {/* 4-Tab Navigation */}
        <div className="px-5 py-2.5 bg-white border-b border-slate-200 flex flex-wrap gap-2 shrink-0">
          {tabs.map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setActiveTab(t.id)}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition border ${
                activeTab === t.id
                  ? 'bg-[#E8F5EC] border-[#0B6B3A] text-[#0B6B3A]'
                  : 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50'
              }`}
            >
              {t.icon}
              <span>{t.label}</span>
            </button>
          ))}
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-5 space-y-4 text-xs bg-white">
          {/* TAB 1: DOCUMENT CLASSIFICATION (ResNet-50) */}
          {activeTab === 'classification' && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              <div className="space-y-4">
                {/* Document Category */}
                <div className="p-4 rounded-xl border border-slate-200 bg-white space-y-2">
                  <div className="flex items-center justify-between">
                    <div className="font-bold text-slate-800 text-xs">Document Category</div>
                    <button
                      type="button"
                      onClick={() => setEditingCategory((v) => !v)}
                      className="text-[11px] font-semibold text-[#0B6B3A] hover:underline"
                    >
                      {editingCategory ? 'Cancel' : 'Correct Category'}
                    </button>
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    <div>
                      <div className="text-[11px] text-slate-500">Submitted Category</div>
                      <div className="font-semibold text-slate-800">
                        {submittedCategory}
                        {fullDoc?.document_subtype ? ` (${fullDoc.document_subtype})` : ''}
                      </div>
                    </div>
                    <div>
                      <div className="text-[11px] text-slate-500">AI-Detected Category</div>
                      <div className="font-semibold text-[#0B6B3A]">{detectedCategory}</div>
                    </div>
                  </div>
                  {editingCategory && (
                    <div className="pt-2 border-t border-slate-100 flex flex-wrap items-center gap-2">
                      <select
                        value={selectedCategory}
                        onChange={(e) => setSelectedCategory(e.target.value)}
                        className="px-2.5 py-1.5 rounded-lg border border-slate-300 text-xs bg-white"
                      >
                        <option value="government_id">Government-Issued ID</option>
                        <option value="certificate_of_indigency">Certificate of Indigency</option>
                        <option value="electricity_bill">Electricity Bill</option>
                        <option value="water_bill">Water Bill</option>
                        <option value="medical_certificate">Medical Certificate</option>
                      </select>
                      <button
                        type="button"
                        disabled={savingCategory}
                        onClick={handleSaveCategoryCorrection}
                        className="px-3 py-1.5 rounded-lg bg-[#0B6B3A] text-white text-xs font-semibold hover:bg-[#09572F] disabled:opacity-50"
                      >
                        {savingCategory ? 'Saving…' : 'Save Correction'}
                      </button>
                    </div>
                  )}
                  {categoryMismatch && (
                    <div className="text-[11px] text-amber-800 bg-amber-50 border border-amber-200 rounded-lg px-2.5 py-1.5 flex items-start gap-1.5">
                      <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                      <span>
                        Submitted category differs from the AI-detected document type. Please verify before approval.
                      </span>
                    </div>
                  )}
                  <div className="grid grid-cols-2 gap-2 pt-2 border-t border-slate-100 text-[11px]">
                    <div className="p-2 rounded-lg bg-slate-50 border border-slate-200">
                      <div className="text-slate-500">ResNet-50 Confidence</div>
                      <div className="font-bold text-slate-800">
                        {typeof cls?.confidence === 'number' ? `${(cls.confidence * 100).toFixed(1)}%` : 'Unavailable'}
                      </div>
                    </div>
                    <div className="p-2 rounded-lg bg-slate-50 border border-slate-200">
                      <div className="text-slate-500">Category Comparison</div>
                      <div className={`font-bold ${categoryMismatch ? 'text-amber-700' : 'text-emerald-700'}`}>
                        {categoryMismatch ? 'Category Mismatch' : cls?.category_name ? 'Correct Category' : 'Inconclusive Classification'}
                      </div>
                    </div>
                  </div>
                </div>

                {/* Compact Expandable Processing Status */}
                <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
                  <button
                    type="button"
                    onClick={() => setShowProcessingStatus((v) => !v)}
                    className="w-full px-4 py-2.5 flex items-center justify-between text-left hover:bg-slate-50"
                  >
                    <div className="flex items-center gap-2">
                      {showProcessingStatus ? (
                        <ChevronDown className="w-3.5 h-3.5 text-slate-500" />
                      ) : (
                        <ChevronRight className="w-3.5 h-3.5 text-slate-500" />
                      )}
                      <span className="font-semibold text-slate-800">Overall Processing Status</span>
                    </div>
                    <span className="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 text-[11px] font-semibold">
                      {humanizeLabel(
                        progressData?.processing_status ||
                          fullDoc?.processing_state?.processing_status ||
                          'Completed'
                      )}
                    </span>
                  </button>
                  {showProcessingStatus && (
                    <div className="px-4 pb-3 pt-1 border-t border-slate-100 space-y-1.5">
                      {(progressData?.stages || [
                        { label: 'Document Classification', status: cls?.model_loading_status || 'Completed' },
                        { label: 'Information Extraction', status: ocr?.status || 'Completed' },
                        { label: 'Element Localization', status: totalDetectedElements > 0 ? 'Detected' : 'None detected' },
                        { label: 'Manipulation & Forensic Screening', status: stage4a?.status || 'Completed' },
                        { label: 'Information Validation', status: validation?.status || 'Completed' },
                      ]).map((st: any, idx: number) => (
                        <div key={idx} className="flex items-center justify-between text-[11px]">
                          <span className="text-slate-600">{st.label || st.stage || st.name}</span>
                          <span className="font-medium text-slate-800">{humanizeLabel(st.status)}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              <div>{renderArtifactCard('original', 'Original Document', fullDoc?.filename, originalUrl)}</div>
            </div>
          )}

          {/* TAB 2: ELEMENTS */}
          {activeTab === 'elements' && (
            <div className="space-y-4">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <div className="p-3 rounded-xl border border-slate-200 bg-white">
                  <div className="text-[11px] text-slate-500">Signatures Detected</div>
                  <div className="text-lg font-bold text-slate-800">{sig?.signatures_detected_count ?? 0}</div>
                </div>
                <div className="p-3 rounded-xl border border-slate-200 bg-white">
                  <div className="text-[11px] text-slate-500">Seals / Stamps Detected</div>
                  <div className="text-lg font-bold text-slate-800">{stamp?.stamps_detected_count ?? 0}</div>
                </div>
                <div className="p-3 rounded-xl border border-slate-200 bg-white">
                  <div className="text-[11px] text-slate-500">Logos Detected</div>
                  <div className="text-lg font-bold text-slate-800">{logo?.logos_detected_count ?? 0}</div>
                </div>
                <div className="p-3 rounded-xl border border-slate-200 bg-white">
                  <div className="text-[11px] text-slate-500">Elements Analyzed (Forensics)</div>
                  <div className="text-lg font-bold text-[#0B6B3A]">
                    {totalAnalyzedElements} / {stage4b?.elements_detected ?? totalDetectedElements}
                  </div>
                </div>
              </div>

              {/* Localized Crops */}
              {(sig?.crop_artifacts?.length > 0 ||
                stamp?.crop_artifacts?.length > 0 ||
                logo?.crop_artifacts?.length > 0) && (
                <div className="space-y-2">
                  <div className="font-bold text-slate-800">Localized Element Crops</div>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    {(sig?.crop_artifacts || []).map((c: string, i: number) =>
                      renderArtifactCard(c, `Signature #${i + 1}`)
                    )}
                    {(stamp?.crop_artifacts || []).map((c: string, i: number) =>
                      renderArtifactCard(c, `Seal / Stamp #${i + 1}`)
                    )}
                    {(logo?.crop_artifacts || []).map((c: string, i: number) =>
                      renderArtifactCard(c, `Logo #${i + 1}`)
                    )}
                  </div>
                </div>
              )}

              {/* Stroke Segmentation Overlays */}
              {Array.isArray(sig?.stroke_artifacts) && sig.stroke_artifacts.length > 0 && (
                <div className="space-y-2">
                  <div className="font-bold text-slate-800">Signature Stroke Segmentation</div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {sig.stroke_artifacts.map((s: string, i: number) =>
                      renderArtifactCard(s, `Signature Stroke #${i + 1}`, 'Crop · Ink Mask · Thinned Skeleton')
                    )}
                  </div>
                </div>
              )}

              {/* Element Forensic Measurements */}
              {Array.isArray(stage4b?.elements) && stage4b.elements.length > 0 && (
                <div className="p-4 rounded-xl border border-slate-200 bg-white space-y-2">
                  <div className="font-bold text-slate-800">Visual &amp; Stroke Measurements</div>
                  <div className="divide-y divide-slate-100">
                    {stage4b.elements.map((el: any, idx: number) => {
                      const etype = String(el.element_type || '').toUpperCase();
                      const sc = el.stroke_characteristics || {};
                      const gc = el.geometric_characteristics || {};
                      const cd = el.crop_dimensions || {};
                      const sLen = el.stroke_length_px ?? sc.skeleton_length_px;
                      const sThick = el.stroke_thickness_mean_px ?? sc.stroke_width_mean_px;
                      const sCont = el.stroke_continuity ?? sc.stroke_continuity_px_per_cc;
                      const fgRat = el.foreground_ratio ?? gc.foreground_coverage_ratio;
                      const inkPct = typeof fgRat === 'number' ? `${(fgRat * 100).toFixed(1)}%` : null;
                      const circ = el.circularity ?? gc.circularity;
                      const edgeD = el.edge_density ?? gc.edge_density;
                      const aspect = el.aspect_ratio ?? cd.aspect_ratio;
                      const isEval = el.status === 'EVALUATED';

                      let metricText = el.reason || 'Measurements unavailable due to insufficient foreground segmentation.';
                      if (isEval) {
                        if (etype === 'SIGNATURE') {
                          metricText = `Stroke length: ${sLen} px · Mean thickness: ${sThick} px · Ink coverage: ${inkPct ?? 'N/A'} · Continuity: ${sCont} px/cc`;
                        } else if (etype === 'SEAL_OR_STAMP' || etype === 'SEAL' || etype === 'STAMP') {
                          const sub = el.seal_subtype === 'dry_or_embossed_seal'
                            ? 'Dry/Embossed Seal (no ink required)'
                            : el.seal_subtype === 'ink_stamp'
                            ? `Ink Stamp (ink: ${inkPct ?? 'N/A'})`
                            : 'Unknown Subtype';
                          metricText = `${sub} · Circularity: ${circ} · Edge density: ${edgeD}`;
                        } else {
                          metricText = `Aspect ratio: ${aspect} · Circularity: ${circ} · Edge density: ${edgeD} · Coverage: ${inkPct ?? 'N/A'}`;
                        }
                      }

                      return (
                        <div key={idx} className="py-2 flex flex-wrap items-center justify-between gap-2 text-[11px]">
                          <span className="font-semibold text-slate-800">
                            {humanizeLabel(el.element_type)} #{idx + 1}
                          </span>
                          <span className="text-slate-600">{metricText}</span>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* Experimental Stage 4B Element-Level Manipulation Screening (Advisory Only) */}
              {fullDoc?.stage4b_element_manipulation && (
                <div className="p-4 rounded-xl border border-slate-200 bg-white space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="font-bold text-slate-800 text-[12px]">
                      Element-Level Manipulation Screening (Experimental · Advisory)
                    </div>
                    <span className="inline-flex items-center whitespace-nowrap px-2.5 py-0.5 rounded-full text-[10px] font-semibold bg-slate-100 text-slate-700 border border-slate-200">
                      {fullDoc.stage4b_element_manipulation.enabled ? 'Active (Advisory)' : 'Disabled by Feature Flag'}
                    </span>
                  </div>
                  {Array.isArray(fullDoc.stage4b_element_manipulation.elements) && fullDoc.stage4b_element_manipulation.elements.length > 0 ? (
                    <div className="divide-y divide-slate-100">
                      {fullDoc.stage4b_element_manipulation.elements.map((item: any, idx: number) => {
                        const res = String(item.screening_result || 'Unable to assess');
                        const isFlag = res.toLowerCase().includes('potential');
                        const isClean = res.toLowerCase().includes('no manipulation');
                        return (
                          <div key={idx} className="py-2 flex flex-wrap items-center justify-between gap-2 text-[11px]">
                            <span className="font-semibold text-slate-800">
                              {humanizeLabel(item.element_category || 'Element')} #{idx + 1}
                            </span>
                            <div className="flex items-center gap-2">
                              {typeof item.manipulation_score === 'number' && (
                                <span className="text-slate-500 font-mono text-[10px]">
                                  Score: {(item.manipulation_score * 100).toFixed(1)}%
                                </span>
                              )}
                              <span className={`inline-flex items-center whitespace-nowrap px-2.5 py-0.5 rounded-full text-[10px] font-semibold border ${
                                isClean
                                  ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                                  : isFlag
                                    ? 'bg-rose-50 text-rose-800 border-rose-200'
                                    : 'bg-amber-50 text-amber-800 border-amber-200'
                              }`}>
                                {isClean ? 'Unaltered (No Manipulation Detected)' : isFlag ? 'Manipulated (Potential Manipulation)' : res}
                              </span>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  ) : (
                    <p className="text-[11px] text-slate-500 m-0">
                      {fullDoc.stage4b_element_manipulation.notice || 'Experimental element-level screening is disabled by default and requires authorized reviewer activation.'}
                    </p>
                  )}
                </div>
              )}

              {/* Expandable Technical Details */}
              <div className="rounded-xl border border-slate-200 bg-white">
                <button
                  type="button"
                  onClick={() => setShowElementTech((v) => !v)}
                  className="w-full px-4 py-2.5 flex items-center gap-2 text-left text-[11px] font-semibold text-slate-600 hover:bg-slate-50"
                >
                  {showElementTech ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
                  Technical Details &amp; Annotated Full-Page Boxes
                </button>
                {showElementTech && (
                  <div className="p-4 pt-2 border-t border-slate-100 space-y-3">
                    <div className="text-[11px] text-slate-600">
                      Localization Engine: <span className="font-mono">{sig?.localization_source || 'YOLO11s'}</span>
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                      {renderArtifactCard('annotated_signatures', 'Signature Bounding Boxes')}
                      {renderArtifactCard('annotated_stamps', 'Seal / Stamp Bounding Boxes')}
                      {renderArtifactCard('annotated_logos', 'Logo Bounding Boxes')}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* TAB 2: TEXT DETECTION & RECOGNITION (PaddleOCR) */}
          {activeTab === 'ocr' && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              <div className="space-y-4">
                <div className="p-4 rounded-xl border border-slate-200 bg-white space-y-2">
                  <div className="flex items-center justify-between">
                    <div className="font-bold text-slate-800 text-xs">1. Text Detection &amp; Recognition Status (PaddleOCR)</div>
                    <span className="inline-flex items-center whitespace-nowrap px-2.5 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-50 text-emerald-800 border border-emerald-200">
                      {rawOcrText ? 'Text Extracted' : 'No Text Extracted'}
                    </span>
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-[11px]">
                    <div className="p-2 rounded-lg bg-slate-50 border border-slate-200">
                      <div className="text-slate-500">Recognition Confidence</div>
                      <div className="font-semibold text-slate-800">
                        {typeof ocr?.confidence === 'number' ? `${(ocr.confidence * 100).toFixed(1)}%` : 'Unavailable'}
                      </div>
                    </div>
                    <div className="p-2 rounded-lg bg-slate-50 border border-slate-200">
                      <div className="text-slate-500">Detected Text Regions</div>
                      <div className="font-semibold text-slate-800">
                        {Array.isArray(ocr?.boxes) ? ocr.boxes.length : 'N/A'}
                      </div>
                    </div>
                  </div>
                </div>

                <div className="p-4 rounded-xl border border-slate-200 bg-white space-y-2">
                  <div className="font-bold text-slate-800 text-xs">2. Important Extracted Information ({detectedCategory})</div>
                  <div className="divide-y divide-slate-100">
                    {structuredFields.map((f, i) => (
                      <div key={i} className="py-1.5 flex items-center justify-between gap-3 text-xs">
                        <span className="text-slate-500">{f.label}</span>
                        <span className={f.value === 'Not Extracted' || f.value === 'Not extracted' ? 'text-amber-700 italic font-medium' : 'font-semibold text-slate-800 text-right'}>
                          {f.value}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="p-4 rounded-xl border border-slate-200 bg-white space-y-2">
                  <div className="font-bold text-slate-800 text-xs">3. Full Recognized Text</div>
                  <pre className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-[11px] text-slate-700 whitespace-pre-wrap max-h-56 overflow-y-auto font-mono">
                    {rawOcrText || 'No text extracted from document.'}
                  </pre>
                </div>
              </div>
              <div className="space-y-4">
                {renderArtifactCard('original', 'Original Submitted Document', fullDoc?.filename)}
              </div>
            </div>
          )}

          {/* TAB 4: ELEMENT BINARY CLASSIFICATION (Experimental EfficientNetV2-S) */}
          {activeTab === 'element_binary' && (
            <div className="space-y-4">
              <div className="p-4 rounded-xl border border-amber-200 bg-amber-50/50 space-y-1.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="font-bold text-amber-900 text-xs">
                    Document Element Binary Classification (Experimental · Advisory Only)
                  </div>
                  <span className="inline-flex items-center whitespace-nowrap px-2.5 py-0.5 rounded-full text-[10px] font-semibold bg-white text-amber-800 border border-amber-300">
                    {fullDoc?.stage4b_element_manipulation?.enabled ? 'Enabled (Experimental)' : 'Disabled in Production (Feature-Flagged)'}
                  </span>
                </div>
                <p className="text-[11px] text-amber-900 m-0">
                  Flow: <strong>YOLO11s-Seg Element Detection → Element Cropping → Element Binary Classification (Unaltered vs. Manipulated, Threshold 0.31) → Element-Level Assessment → Overall Verification</strong>.
                  Outputs are strictly advisory and do not establish legal authenticity; known experimental crop contamination limitations apply.
                </p>
              </div>
              {Array.isArray(fullDoc?.stage4b_element_manipulation?.elements) && fullDoc.stage4b_element_manipulation.elements.length > 0 ? (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {fullDoc.stage4b_element_manipulation.elements.map((item: any, idx: number) => {
                    const res = String(item.screening_result || 'Unable to assess');
                    const isFlag = res.toLowerCase().includes('potential');
                    const isClean = res.toLowerCase().includes('no manipulation');
                    return (
                      <div key={idx} className="p-3.5 rounded-xl border border-slate-200 bg-white flex items-center justify-between gap-3">
                        <div>
                          <div className="font-bold text-slate-800 text-xs">{humanizeLabel(item.element_category || 'Element')} #{idx + 1}</div>
                          <div className="text-[11px] text-slate-500">
                            Manipulation Probability: {typeof item.manipulation_score === 'number' ? `${(item.manipulation_score * 100).toFixed(1)}%` : 'N/A'} · Threshold: 31.0%
                          </div>
                        </div>
                        <span className={`inline-flex items-center whitespace-nowrap px-2.5 py-1 rounded-full text-[10px] font-semibold border ${
                          isClean ? 'bg-emerald-50 text-emerald-800 border-emerald-200' : isFlag ? 'bg-rose-50 text-rose-800 border-rose-200' : 'bg-amber-50 text-amber-800 border-amber-200'
                        }`}>
                          {isClean ? 'Unaltered' : isFlag ? 'Manipulated (Risk Flag)' : res}
                        </span>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div className="p-5 rounded-xl border border-slate-200 bg-slate-50 text-center text-slate-600 text-xs">
                  {fullDoc?.stage4b_element_manipulation?.notice || 'Element Binary Classification is currently disabled by default (ENABLE_STAGE4B_EXPERIMENTAL=false). Enable for authorized reviewer evaluation to display per-element Unaltered / Manipulated scores.'}
                </div>
              )}
            </div>
          )}

          {/* TAB 5: WHOLE-DOCUMENT MANIPULATION DETECTION (EfficientNetV2-S) */}
          {activeTab === 'manipulation' && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              <div className="space-y-4">
                <div className="p-4 rounded-xl border border-slate-200 bg-white space-y-2.5">
                  <div className="font-bold text-slate-800 text-xs">Whole-Document Manipulation Detection (EfficientNetV2-S)</div>
                  <div className="grid grid-cols-2 gap-2 text-[11px]">
                    <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                      <div className="text-slate-500">Model Assessment</div>
                      <div className="font-bold text-slate-800">
                        {headerStatusLabel.toLowerCase().includes('authentic')
                          ? 'No Manipulation Indicator Flagged'
                          : headerStatusLabel.toLowerCase().includes('manip') || headerStatusLabel.toLowerCase().includes('forg')
                            ? 'Potential Manipulation Detected'
                            : headerStatusLabel}
                      </div>
                    </div>
                    <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                      <div className="text-slate-500">Manipulation Probability</div>
                      <div className="font-bold text-slate-800">
                        {typeof stage4a?.manipulation_probability === 'number'
                          ? `${(stage4a.manipulation_probability * 100).toFixed(1)}%`
                          : typeof stage4a?.forgery_probability === 'number'
                            ? `${(stage4a.forgery_probability * 100).toFixed(1)}%`
                            : 'Unavailable'}
                      </div>
                    </div>
                  </div>
                  <p className="text-[11px] text-slate-600 m-0">
                    Whole-document manipulation screening is distinct from localized element-level analysis and never establishes legal document authenticity.
                    The anomaly heatmap below is a <strong>forensic visualization</strong> (ELA + Noise + Edge Gradient), not a neural network explanation.
                  </p>
                  <details className="pt-1 border-t border-slate-100 text-[11px] text-slate-600">
                    <summary className="cursor-pointer font-semibold text-[#0B6B3A]">Technical Details</summary>
                    <div className="pt-2 space-y-1">
                      <div>Applied Threshold: <span className="font-mono">{stage4a?.threshold ?? '0.28'}</span></div>
                      <div>Temperature Scaling: <span className="font-mono">{stage4a?.temperature ?? '1.35'}</span></div>
                      <div>Scope: Whole-Document RGB Image (384 × 384)</div>
                    </div>
                  </details>
                </div>
                {renderArtifactCard('anomaly_heatmap', 'Forensic Anomaly Heatmap (Supplementary)', 'ELA + Noise + Edge Gradient')}
              </div>
              <div className="space-y-4">
                {renderArtifactCard('original', 'Original Submitted Document', fullDoc?.filename)}
              </div>
            </div>
          )}

          {/* TAB 7: DOCUMENT REQUIREMENTS & LEGITIMACY ASSESSMENT */}
          {activeTab === 'requirements' && (
            <div className="space-y-4">
              <div className="p-4 rounded-xl border border-slate-200 bg-white space-y-3">
                <div className="font-bold text-slate-800 text-xs">Institutional Document Requirements &amp; Consistency Assessment ({detectedCategory})</div>
                <p className="text-[11px] text-slate-600 m-0">
                  Compares extracted fields and localized elements against OFPHIL institutional supporting document requirements.
                  <strong> Note:</strong> This is an institutional consistency check only and does <em>not</em> confirm official government legitimacy or issuing-authority authenticity.
                </p>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-[11px] border-collapse">
                    <thead>
                      <tr className="border-b border-slate-200 text-slate-500">
                        <th className="py-1.5 pr-3 font-semibold">Requirement</th>
                        <th className="py-1.5 pr-3 font-semibold">Detected or Extracted Evidence</th>
                        <th className="py-1.5 font-semibold">Assessment</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {structuredFields.map((f, idx) => {
                        const isMissing = !f.value || f.value === 'Not Extracted' || f.value === 'Not extracted';
                        return (
                          <tr key={`req-f-${idx}`}>
                            <td className="py-1.5 pr-3 font-medium text-slate-800">{f.label} (Information)</td>
                            <td className="py-1.5 pr-3 text-slate-600">{isMissing ? 'Not Extracted' : f.value}</td>
                            <td className="py-1.5 whitespace-nowrap">
                              <span className={`inline-flex items-center whitespace-nowrap px-2.5 py-0.5 rounded-full text-[10px] font-semibold border ${isMissing ? 'bg-amber-50 text-amber-800 border-amber-200' : 'bg-emerald-50 text-emerald-800 border-emerald-200'}`}>
                                {isMissing ? 'Missing' : 'Present'}
                              </span>
                            </td>
                          </tr>
                        );
                      })}
                      {[
                        { label: 'Signature (Visual Element)', count: sig?.signatures_detected_count ?? 0 },
                        { label: 'Seal or Stamp (Visual Element)', count: stamp?.stamps_detected_count ?? 0 },
                        { label: 'Institutional Logo (Visual Element)', count: logo?.logos_detected_count ?? 0 },
                      ].map((el, idx) => (
                        <tr key={`req-e-${idx}`}>
                          <td className="py-1.5 pr-3 font-medium text-slate-800">{el.label}</td>
                          <td className="py-1.5 pr-3 text-slate-600">{el.count > 0 ? `${el.count} region(s) localized` : 'None localized'}</td>
                          <td className="py-1.5 whitespace-nowrap">
                            <span className={`inline-flex items-center whitespace-nowrap px-2.5 py-0.5 rounded-full text-[10px] font-semibold border ${el.count > 0 ? 'bg-emerald-50 text-emerald-800 border-emerald-200' : 'bg-amber-50 text-amber-800 border-amber-200'}`}>
                              {el.count > 0 ? 'Detected' : 'Not Detected'}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* TAB 9: OVERALL DOCUMENT VERIFICATION RESULT */}
          {activeTab === 'summary' && (() => {
            const missingFieldsCount = structuredFields.filter((f) => !f.value || f.value === 'Not Extracted' || f.value === 'Not extracted').length;
            const mismatchedFieldsCount = Array.isArray(validation?.field_comparisons)
              ? validation.field_comparisons.filter((fc: any) => fc.status === 'Mismatched').length
              : 0;
            const hasManipFlag = reliableIndicators.length > 0 || headerStatusLabel.toLowerCase().includes('manip') || headerStatusLabel.toLowerCase().includes('forg');
            const overallStatus = hasManipFlag
              ? 'Potential Manipulation Flagged'
              : (mismatchedFieldsCount > 0 || categoryMismatch || missingFieldsCount > 0)
                ? 'Requires Manual Review'
                : 'No Issues Flagged in Evaluated Checks';
            const overallBadgeCls = hasManipFlag
              ? 'bg-rose-50 text-rose-800 border-rose-200'
              : overallStatus === 'Requires Manual Review'
                ? 'bg-amber-50 text-amber-800 border-amber-200'
                : 'bg-emerald-50 text-emerald-800 border-emerald-200';
            return (
              <div className="space-y-4">
                <div className="p-4 rounded-xl border border-slate-200 bg-slate-50/70 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="font-bold text-slate-800 text-xs">Overall Document Verification Result</div>
                    <span className={`inline-flex items-center whitespace-nowrap px-3 py-1 rounded-full text-[11px] font-semibold border ${overallBadgeCls}`}>
                      {overallStatus}
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-700 m-0">
                    {overallStatus === 'Requires Manual Review'
                      ? `Manual Medical Social Worker review is required (${missingFieldsCount} missing field(s), ${mismatchedFieldsCount} mismatched field(s)${categoryMismatch ? ', category mismatch' : ''}).`
                      : overallStatus === 'Potential Manipulation Flagged'
                        ? 'Potential manipulation indicators were flagged; manual Medical Social Worker inspection is required.'
                        : 'No issues were flagged across evaluated checks. Final document acceptance remains under authorized Medical Social Worker review.'}
                  </p>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                  <div className="p-3.5 rounded-xl border border-slate-200 bg-white space-y-1">
                    <div className="text-slate-500 text-[11px]">1. Document Category</div>
                    <div className="font-semibold text-slate-800">{detectedCategory} ({categoryMismatch ? 'Category Mismatch' : 'Correct Category'})</div>
                  </div>
                  <div className="p-3.5 rounded-xl border border-slate-200 bg-white space-y-1">
                    <div className="text-slate-500 text-[11px]">2. Text Extraction Completeness</div>
                    <div className="font-semibold text-slate-800">{structuredFields.length - missingFieldsCount} / {structuredFields.length} required fields extracted</div>
                  </div>
                  <div className="p-3.5 rounded-xl border border-slate-200 bg-white space-y-1">
                    <div className="text-slate-500 text-[11px]">3. Required Document Elements</div>
                    <div className="font-semibold text-slate-800">{totalDetectedElements} visual element(s) localized (Presence only)</div>
                  </div>
                  <div className="p-3.5 rounded-xl border border-slate-200 bg-white space-y-1">
                    <div className="text-slate-500 text-[11px]">4. Information Consistency</div>
                    <div className="font-semibold text-slate-800">{mismatchedFieldsCount} discrepancy(ies) detected against patient record</div>
                  </div>
                </div>
              </div>
            );
          })()}

          {/* TAB 3: FORENSIC ANALYSIS */}
          {activeTab === 'forensics' && (
            <div className="space-y-4">
              {/* Manipulation Screening */}
              <div className="p-4 rounded-xl border border-slate-200 bg-white space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="font-bold text-slate-800">Document Manipulation Screening</div>
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${
                      isManipFlagged
                        ? 'bg-amber-50 text-amber-900 border-amber-300'
                        : 'bg-emerald-50 text-emerald-800 border-emerald-200'
                    }`}
                  >
                    {isManipFlagged
                      ? 'Needs Verification — Potential Manipulation Indicator'
                      : 'No Manipulation Indicator Flagged'}
                  </span>
                </div>
                {acquisition?.display_label && (
                  <div className="text-[11px] text-slate-600">
                    Document Acquisition:{' '}
                    <span className="font-semibold text-slate-800">{acquisition.display_label}</span>
                  </div>
                )}
                <div className="text-[11px] text-slate-600 bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 flex items-start gap-2">
                  <Info className="w-3.5 h-3.5 shrink-0 mt-0.5 text-[#0B6B3A]" />
                  <span>
                    {isManipFlagged
                      ? 'An automated screening indicator requires verification. This finding alone does not establish document manipulation.'
                      : reliability?.disclaimer ||
                        'Supplementary screening evidence only. Automated indicators do not constitute proof of forgery and never automatically disqualify a patient.'}
                  </span>
                </div>
              </div>

              {/* Acquisition-Aware Reliability Findings */}
              {reliabilityFindings.length > 0 && (
                <div className="p-4 rounded-xl border border-slate-200 bg-white space-y-2">
                  <div className="font-bold text-slate-800">Forensic Reliability Breakdown</div>
                  <div className="divide-y divide-slate-100">
                    {reliabilityFindings.map((f: any, idx: number) => (
                      <div key={idx} className="py-2 flex flex-wrap items-start justify-between gap-2 text-[11px]">
                        <div className="space-y-0.5 max-w-2xl">
                          <div className="font-semibold text-slate-800">{f.module}</div>
                          <div className="text-slate-600">{f.explanation}</div>
                        </div>
                        <span className="px-2 py-0.5 rounded-full text-[10.5px] font-semibold border bg-slate-50 text-slate-700 border-slate-200 shrink-0">
                          {f.evidence_state}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Digital & Structural Forensic Findings */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="p-4 rounded-xl border border-slate-200 bg-white space-y-1.5">
                  <div className="font-bold text-slate-800">Digital Forensic Findings</div>
                  <div className="text-slate-600">
                    Metadata Status:{' '}
                    <span className="font-semibold text-slate-800">
                      {humanizeLabel(forensics?.metadata_analysis?.status || 'Not evaluated')}
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-600 m-0">
                    {forensics?.metadata_analysis?.details || 'No metadata anomalies recorded.'}
                  </p>
                </div>
                <div className="p-4 rounded-xl border border-slate-200 bg-white space-y-1.5">
                  <div className="font-bold text-slate-800">Structural Forensic Findings</div>
                  <div className="text-slate-600">
                    Layout Consistency:{' '}
                    <span className="font-semibold text-slate-800">
                      {humanizeLabel(stage4cStruct?.status || 'Completed')}
                    </span>
                  </div>
                  <p className="text-[11px] text-slate-600 m-0">
                    {stage4cStruct?.summary || 'Structural layout checks completed.'}
                  </p>
                </div>
              </div>

              {/* Expandable Supporting Visualizations */}
              <div className="rounded-xl border border-slate-200 bg-white">
                <button
                  type="button"
                  onClick={() => setShowForensicVisuals((v) => !v)}
                  className="w-full px-4 py-2.5 flex items-center gap-2 text-left text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  {showForensicVisuals ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
                  Supporting Forensic Visualizations (ELA, Noise, Edge, Overlay)
                </button>
                {showForensicVisuals && (
                  <div className="p-4 pt-2 border-t border-slate-100 grid grid-cols-1 md:grid-cols-3 gap-3">
                    {FORENSIC_ARTIFACTS.map((item) => renderArtifactCard(item.key, item.label, item.desc))}
                    {stage4a?.localization_artifact &&
                      renderArtifactCard(stage4a.localization_artifact, 'Manipulation Attention Map')}
                  </div>
                )}
              </div>

              {/* Expandable Technical Details */}
              <div className="rounded-xl border border-slate-200 bg-white">
                <button
                  type="button"
                  onClick={() => setShowForensicTech((v) => !v)}
                  className="w-full px-4 py-2.5 flex items-center gap-2 text-left text-[11px] font-semibold text-slate-600 hover:bg-slate-50"
                >
                  {showForensicTech ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
                  Technical Model Details
                </button>
                {showForensicTech && (
                  <div className="p-4 pt-2 border-t border-slate-100 text-[11px] text-slate-600 space-y-1 font-mono">
                    <div>Status: {stage4a?.status || 'NOT_EVALUATED'}</div>
                    <div>Model Loading: {stage4a?.model_loading_status || 'NOT_LOADED'}</div>
                    {typeof stage4a?.manipulation_probability === 'number' && (
                      <div>Raw Probability: {(stage4a.manipulation_probability * 100).toFixed(2)}%</div>
                    )}
                    {typeof stage4a?.threshold === 'number' && (
                      <div>Operating Threshold: {(stage4a.threshold * 100).toFixed(0)}%</div>
                    )}
                    {typeof stage4a?.temperature === 'number' && (
                      <div>Calibration Temperature: {stage4a.temperature}</div>
                    )}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* TAB 4: VALIDATION */}
          {activeTab === 'validation' && (
            <div className="space-y-4">
              {/* Consolidated Summary */}
              <div className="p-4 rounded-xl border border-slate-200 bg-white space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="font-bold text-slate-800">Consolidated Document Evidence Summary</div>
                  <span className={`px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${badgeColor}`}>
                    {headerStatusLabel}
                  </span>
                </div>
                <p className="text-slate-700 leading-relaxed m-0">
                  {auth?.assessment_explanation || auth?.reason || 'Automated screening completed for caseworker review.'}
                </p>
                <p className="text-[11px] text-slate-500 italic m-0">
                  {auth?.disclaimer ||
                    'Automated screening provides supporting evidence only and never automatically rejects a patient.'}
                </p>
              </div>

              {/* Required Information & Cross-Checks */}
              {validation?.status && (
                <div className="p-4 rounded-xl border border-slate-200 bg-white space-y-2">
                  <div className="font-bold text-slate-800">Required Information &amp; Consistency Checks</div>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-2 text-[11px]">
                    <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                      <div className="text-slate-500">Extracted Text Check</div>
                      <div className="font-semibold text-slate-800">
                        {(() => {
                          const totalF = structuredFields.length;
                          const extractedF = structuredFields.filter((f) => f.value && f.value !== 'Not Extracted').length;
                          if (totalF === 0) return 'Not Evaluated';
                          if (extractedF === 0) return 'Not Extracted';
                          if (extractedF < totalF) return `Incomplete (${extractedF}/${totalF} fields)`;
                          return `Extracted (${extractedF}/${totalF} fields)`;
                        })()}
                      </div>
                    </div>
                    <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                      <div className="text-slate-500">Document Category Check</div>
                      <div className={`font-semibold ${categoryMismatch ? 'text-amber-700' : 'text-slate-800'}`}>
                        {categoryMismatch
                          ? 'Category Mismatch'
                          : cls?.category_name
                            ? 'Matched'
                            : humanizeLabel(validation?.cross_checks?.document_type_check || 'Not evaluated')}
                      </div>
                    </div>
                    <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200">
                      <div className="text-slate-500">Visual Elements Check</div>
                      <div className="font-semibold text-slate-800">
                        {humanizeLabel(validation?.cross_checks?.localized_elements_check || 'Not evaluated')}
                      </div>
                    </div>
                  </div>
                  {validation?.details && <p className="text-[11px] text-slate-600 m-0">{validation.details}</p>}
                  {Array.isArray(validation?.field_comparisons) && validation.field_comparisons.length > 0 && (
                    <div className="overflow-x-auto pt-2">
                      <table className="w-full text-left text-[11px] border-collapse">
                        <thead>
                          <tr className="border-b border-slate-200 text-slate-500">
                            <th className="py-1.5 pr-2 font-semibold">Field</th>
                            <th className="py-1.5 pr-2 font-semibold">Reference</th>
                            <th className="py-1.5 pr-2 font-semibold">Extracted</th>
                            <th className="py-1.5 pr-2 font-semibold">Status</th>
                            <th className="py-1.5 font-semibold">Explanation</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {validation.field_comparisons.map((fc: any, idx: number) => (
                            <tr key={idx}>
                              <td className="py-1.5 pr-2 font-medium text-slate-800">{fc.field}</td>
                              <td className="py-1.5 pr-2 text-slate-600">{fc.reference_value}</td>
                              <td className="py-1.5 pr-2 text-slate-800">{fc.extracted_value}</td>
                              <td className="py-1.5 pr-2 whitespace-nowrap">
                                <span className={`inline-flex items-center whitespace-nowrap px-2.5 py-0.5 rounded-full text-[10px] font-semibold border ${
                                  fc.status === 'Matched'
                                    ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                                    : fc.status === 'Mismatched'
                                      ? 'bg-rose-50 text-rose-800 border-rose-200'
                                      : 'bg-amber-50 text-amber-800 border-amber-200'
                                }`}>
                                  {fc.status}
                                </span>
                              </td>
                              <td className="py-1.5 text-slate-600">{fc.explanation}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              )}

              {/* Separated Findings: Potential Manipulation / Uncertain Forensic / Information Discrepancies / Image Quality */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div className="p-3.5 rounded-xl border border-amber-200 bg-amber-50/40">
                  <div className="font-bold text-amber-900 flex items-center gap-1.5 mb-1.5">
                    <AlertTriangle className="w-3.5 h-3.5" /> Potential Manipulation Indicators ({reliableIndicators.length})
                  </div>
                  <ul className="list-disc pl-4 space-y-0.5 text-amber-950 text-[11px]">
                    {reliableIndicators.length === 0 ? (
                      <li>None flagged</li>
                    ) : (
                      reliableIndicators.map((f: any, idx: number) => (
                        <li key={idx}><strong>{f.module}:</strong> {f.explanation}</li>
                      ))
                    )}
                  </ul>
                </div>

                <div className="p-3.5 rounded-xl border border-slate-200 bg-slate-50/70">
                  <div className="font-bold text-slate-800 flex items-center gap-1.5 mb-1.5">
                    <HelpCircle className="w-3.5 h-3.5" /> Uncertain Forensic Findings ({uncertainFindings.length})
                  </div>
                  <ul className="list-disc pl-4 space-y-0.5 text-slate-700 text-[11px]">
                    {uncertainFindings.length === 0 ? (
                      <li>None</li>
                    ) : (
                      uncertainFindings.map((f: any, idx: number) => (
                        <li key={idx}><strong>{f.module}:</strong> {f.explanation}</li>
                      ))
                    )}
                  </ul>
                </div>

                <div className="p-3.5 rounded-xl border border-slate-200 bg-white">
                  <div className="font-bold text-slate-800 flex items-center gap-1.5 mb-1.5">
                    <Info className="w-3.5 h-3.5" /> Document Information Discrepancies ({categoryMismatch ? 1 : 0})
                  </div>
                  <ul className="list-disc pl-4 space-y-0.5 text-slate-700 text-[11px]">
                    {categoryMismatch ? (
                      <li>Submitted category ({submittedCategory}) differs from AI-detected category ({detectedCategory})</li>
                    ) : (
                      <li>No document category discrepancies</li>
                    )}
                  </ul>
                </div>

                <div className="p-3.5 rounded-xl border border-slate-200 bg-white">
                  <div className="font-bold text-slate-800 flex items-center gap-1.5 mb-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 text-[#0B6B3A]" /> Image Quality Warnings ({qualityWarnings.length})
                  </div>
                  <ul className="list-disc pl-4 space-y-0.5 text-slate-700 text-[11px]">
                    {qualityWarnings.length === 0 ? (
                      <li>None recorded (quality warnings never constitute proof of manipulation)</li>
                    ) : (
                      qualityWarnings.map((f: any, idx: number) => <li key={idx}>{f.explanation}</li>)
                    )}
                  </ul>
                </div>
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
