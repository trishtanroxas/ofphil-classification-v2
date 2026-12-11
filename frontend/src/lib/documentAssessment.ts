/**
 * Centralized Document Assessment status resolver for OFPHIL Pipeline 1.
 *
 * Maps ONLY actual calibrated EfficientNetV2-S binary model predictions to:
 *   - 'Authentic' (green badge)
 *   - 'Tampered' (red badge)
 *   - 'Evaluation Failed' (rose badge) when processing failed
 *   - 'Pending Evaluation' (slate/blue badge) when no valid prediction is available
 *
 * Never downgrades a valid 'Authentic' prediction due to category mismatch, missing OCR,
 * or image quality warnings, and never fabricates 'Authentic' or 'Tampered' without a model prediction.
 */

export type DocumentAssessmentLabel =
  | 'Authentic'
  | 'Tampered'
  | 'Pending Evaluation'
  | 'Evaluation Failed';

export interface DocumentAssessmentResult {
  label: DocumentAssessmentLabel;
  summary: string;
  badgeCls: string;
  bannerCls: string;
  iconCls: string;
  isPending: boolean;
  isFailed: boolean;
  isEvaluated: boolean;
}

export function resolveDocumentAssessment(docOrAuth: any): DocumentAssessmentResult {
  const procStatus = String(
    docOrAuth?.processing_state?.processing_status ||
      docOrAuth?.processing_status ||
      ''
  )
    .trim()
    .toUpperCase();

  if (procStatus === 'UPLOADED' || procStatus === 'QUEUED' || procStatus === 'PROCESSING') {
    return {
      label: 'Pending Evaluation',
      summary: 'Automated EfficientNetV2-S document evaluation in progress...',
      badgeCls: 'bg-blue-50 text-blue-800 border border-blue-300',
      bannerCls: 'bg-blue-50/80 border-blue-300 text-blue-950',
      iconCls: 'fa-circle-notch fa-spin text-blue-600',
      isPending: true,
      isFailed: false,
      isEvaluated: false,
    };
  }

  if (procStatus === 'FAILED') {
    return {
      label: 'Evaluation Failed',
      summary:
        docOrAuth?.processing_state?.error_message ||
        'Automated document evaluation failed. Retry processing or perform manual MSW review.',
      badgeCls: 'bg-rose-50 text-rose-800 border border-rose-300',
      bannerCls: 'bg-rose-50/80 border-rose-300 text-rose-950',
      iconCls: 'fa-triangle-exclamation text-rose-600',
      isPending: false,
      isFailed: true,
      isEvaluated: false,
    };
  }

  const stage4a =
    docOrAuth?.edgedoc_result ||
    docOrAuth?.forgery_result ||
    docOrAuth?.authenticity_result?.stage4a_result ||
    {};

  const stage4aProb = typeof stage4a?.manipulation_probability === 'number' ? stage4a.manipulation_probability : null;
  const stage4aThr = typeof stage4a?.threshold === 'number' ? stage4a.threshold : 0.28;
  const stage4aLabel = String(stage4a?.predicted_label || stage4a?.status || '').trim().toUpperCase();

  const stage4aEvaluated =
    stage4aProb !== null ||
    stage4aLabel.includes('AUTHENTIC') ||
    stage4aLabel.includes('MANIPULATED') ||
    stage4aLabel.includes('TAMPERED');

  if (stage4aEvaluated) {
    const isTampered =
      stage4aLabel.includes('MANIPULATED') ||
      stage4aLabel.includes('TAMPERED') ||
      (stage4aProb !== null && stage4aProb >= stage4aThr);

    if (isTampered) {
      return {
        label: 'Tampered',
        summary: 'Automated EfficientNetV2-S model assessment: Tampered (manipulation probability at or above threshold).',
        badgeCls: 'bg-rose-100 text-rose-800 border border-rose-300',
        bannerCls: 'bg-rose-50/80 border-rose-300 text-rose-950',
        iconCls: 'fa-shield-halved text-rose-600',
        isPending: false,
        isFailed: false,
        isEvaluated: true,
      };
    }

    return {
      label: 'Authentic',
      summary: 'Automated EfficientNetV2-S model assessment: Authentic (not certified issuing-authority authentication).',
      badgeCls: 'bg-emerald-100 text-emerald-800 border border-emerald-300',
      bannerCls: 'bg-emerald-50/80 border-emerald-300 text-emerald-950',
      iconCls: 'fa-shield-check text-emerald-600',
      isPending: false,
      isFailed: false,
      isEvaluated: true,
    };
  }

  const consolidated = String(
    docOrAuth?.assessment_result || docOrAuth?.authenticity_result?.assessment_result || ''
  )
    .trim()
    .toUpperCase();

  if (consolidated === 'AUTHENTIC') {
    return {
      label: 'Authentic',
      summary: 'Automated model assessment: Authentic (see Validation tab for category or OCR findings).',
      badgeCls: 'bg-emerald-100 text-emerald-800 border border-emerald-300',
      bannerCls: 'bg-emerald-50/80 border-emerald-300 text-emerald-950',
      iconCls: 'fa-shield-check text-emerald-600',
      isPending: false,
      isFailed: false,
      isEvaluated: true,
    };
  }

  if (consolidated === 'COUNTERFEIT' || consolidated === 'TAMPERED') {
    return {
      label: 'Tampered',
      summary: 'Automated model assessment: Tampered.',
      badgeCls: 'bg-rose-100 text-rose-800 border border-rose-300',
      bannerCls: 'bg-rose-50/80 border-rose-300 text-rose-950',
      iconCls: 'fa-shield-halved text-rose-600',
      isPending: false,
      isFailed: false,
      isEvaluated: true,
    };
  }

  return {
    label: 'Pending Evaluation',
    summary: 'No calibrated EfficientNetV2-S model prediction is available yet.',
    badgeCls: 'bg-slate-100 text-slate-700 border border-slate-300',
    bannerCls: 'bg-slate-50 border-slate-200 text-slate-800',
    iconCls: 'fa-clock text-slate-500',
    isPending: true,
    isFailed: false,
    isEvaluated: false,
  };
}
