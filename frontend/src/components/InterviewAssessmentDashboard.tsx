'use client';
import React, { useState } from 'react';

export interface PerQuestionAssessmentData {
  question_key: string;
  question_text: string;
  patient_answer: string;
  response_completeness?: number | null;
  information_consistency?: number | null;
  assessment_status: string;
  explanation: string;
  msw_verification_status?: string;
  rf_predicted_class?: string | null;
  rf_display_label?: string | null;
  rf_relevance_probability?: number | null;
  sbert_cosine_similarity?: number | null;
  uncertainty_flag?: boolean;
}

export interface MLClassificationSummaryData {
  model_name?: string;
  model_version?: string;
  active_status?: string;
  target?: string;
  total_evaluated?: number;
  relevant_count?: number;
  needs_clarification_count?: number;
  uncertain_count?: number;
  mean_sbert_similarity?: number | null;
}

export interface SocioeconomicIndicatorsData {
  total_monthly_income_php?: number | null;
  household_size?: number | null;
  monthly_per_capita_income_php?: number | null;
  monthly_expenses_php?: number | null;
  remaining_household_income_php?: number | null;
  estimated_treatment_cost_php?: number | null;
  treatment_cost_to_income_ratio?: number | null;
  psa_poverty_threshold_monthly_php?: number | null;
  income_to_psa_threshold_ratio?: number | null;
  income_status_note?: string;
  psa_reference?: string;
}

export interface DiscrepancyItemData {
  field_a: string;
  field_b: string;
  comparison_topic: string;
  finding: string;
  discrepancy_type: 'CONTRADICTION' | 'AMBIGUOUS' | 'MISSING_DATA' | 'CONSISTENT' | string;
  explanation: string;
  possible_reasons: string[];
  msw_review_option: string;
  msw_action_status: string;
}

export interface ClarificationItemData {
  question_key?: string;
  original_answer: string;
  clarification_question: string;
  patient_clarification?: string | null;
  resolution_status: string;
  resolution_percentage?: number | null;
  explanation: string;
}

export interface InterviewAssessmentSummaryData {
  patient_id?: string;
  overall_consistency_score?: number | null;
  status?: string;
  interpretation_label?: string;
  provisional_interpretation?: string;
  information_consistency?: number | null;
  response_completeness?: number | null;
  cross_field_consistency?: number | null;
  clarification_resolution?: number | null;
  dimension_weights?: {
    information_consistency: number;
    response_completeness: number;
    cross_field_consistency: number;
    clarification_resolution: number;
  };
  per_question_assessments?: PerQuestionAssessmentData[];
  cross_field_discrepancies?: DiscrepancyItemData[];
  clarification_history?: ClarificationItemData[];
  unresolved_questions?: string[];
  missing_information?: string[];
  ml_classification_summary?: MLClassificationSummaryData | null;
  socioeconomic_indicators?: SocioeconomicIndicatorsData | null;
  execution_mode?: string;
  model_representation?: string;
  score_label?: string;
  msw_verification_status?: string;
  disclaimer?: string;
}

interface Props {
  assessment: InterviewAssessmentSummaryData | null;
  isLoading?: boolean;
  onRefreshAssessment?: () => void;
  isReadOnly?: boolean;
}

export function InterviewAssessmentDashboard({
  assessment,
  isLoading = false,
  onRefreshAssessment,
  isReadOnly = false,
}: Props) {
  const [showDetails, setShowDetails] = useState(false);
  const [detailTab, setDetailTab] = useState<'per_question' | 'cross_field' | 'clarifications'>('per_question');

  const getScoreBadge = (score?: number | null) => {
    if (score === null || score === undefined) {
      return {
        text: 'Insufficient Data',
        cls: 'bg-slate-100 text-slate-700 border-slate-300',
        barCls: 'bg-slate-400',
      };
    }
    if (score >= 85) {
      return {
        text: 'Generally Consistent',
        cls: 'bg-emerald-50 text-emerald-800 border-emerald-300',
        barCls: 'bg-[#0B6B3A]',
      };
    }
    if (score >= 70) {
      return {
        text: 'Minor Inconsistencies',
        cls: 'bg-blue-50 text-blue-800 border-blue-300',
        barCls: 'bg-blue-600',
      };
    }
    if (score >= 50) {
      return {
        text: 'Requires Clarification',
        cls: 'bg-amber-50 text-amber-800 border-amber-300',
        barCls: 'bg-amber-500',
      };
    }
    return {
      text: 'Significant Unresolved Issues',
      cls: 'bg-rose-50 text-rose-800 border-rose-300',
      barCls: 'bg-rose-600',
    };
  };

  const overall = assessment?.overall_consistency_score;
  const badgeInfo = getScoreBadge(overall);
  const mlSummary = assessment?.ml_classification_summary;
  const socio = assessment?.socioeconomic_indicators;

  const dimensions = [
    { label: 'Information Consistency', weight: '35%', val: assessment?.information_consistency },
    { label: 'Response Completeness', weight: '25%', val: assessment?.response_completeness },
    { label: 'Cross-Field Consistency', weight: '25%', val: assessment?.cross_field_consistency },
    { label: 'Clarification Resolution', weight: '15%', val: assessment?.clarification_resolution },
  ];

  const flaggedDiscrepancies = (assessment?.cross_field_discrepancies || []).filter(
    (d) => d.discrepancy_type === 'CONTRADICTION' || d.discrepancy_type === 'AMBIGUOUS'
  );
  const missingItems = assessment?.missing_information || [];
  const unresolvedItems = assessment?.unresolved_questions || [];

  return (
    <div className="bg-white rounded-xl border border-[#CBD5E1] shadow-xs overflow-hidden">
      {/* Compact Header */}
      <div className="px-4 py-3 bg-[#F0FDF4] border-b border-[#E2E8F0] flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-[#0B6B3A] text-white flex items-center justify-center text-sm font-bold">
            <i className="fa-solid fa-clipboard-check" />
          </div>
          <div>
            <h3 className="font-['Outfit'] font-bold text-sm text-[#10241A] m-0">
              Interview Semantic Assessment
            </h3>
            <p className="text-[11px] text-[#5A7466] m-0">
              Supporting summary for Medical Social Worker review (final authority remains with MSW).
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <span className={`text-xs font-semibold px-2.5 py-1 rounded-full border ${badgeInfo.cls}`}>
            {assessment?.interpretation_label || badgeInfo.text}
          </span>
          {onRefreshAssessment && !isReadOnly && (
            <button
              type="button"
              onClick={onRefreshAssessment}
              disabled={isLoading}
              className="text-xs font-semibold px-3 py-1.5 rounded-lg bg-[#0B6B3A] text-white hover:bg-[#08552E] disabled:opacity-50 transition cursor-pointer"
            >
              {isLoading ? 'Updating...' : 'Refresh Assessment'}
            </button>
          )}
        </div>
      </div>

      {/* Primary Summary Body */}
      <div className="p-4 space-y-4">
        {/* Overall Score + 4 Dimensions */}
        <div className="grid grid-cols-1 md:grid-cols-5 gap-3 items-center">
          <div className="md:col-span-1 p-3 rounded-lg bg-[#FAFBF8] border border-[#E2E8F0] text-center">
            <div className="text-[11px] font-semibold uppercase tracking-wide text-[#5A7466]">
              Overall Score
            </div>
            <div className="text-2xl font-bold text-[#10241A] mt-0.5">
              {overall !== null && overall !== undefined ? `${overall.toFixed(1)}%` : '—'}
            </div>
          </div>

          <div className="md:col-span-4 grid grid-cols-2 sm:grid-cols-4 gap-2.5">
            {dimensions.map((d) => {
              const v = d.val;
              const pct = v !== null && v !== undefined ? Math.max(0, Math.min(100, v)) : 0;
              return (
                <div key={d.label} className="p-2.5 rounded-lg border border-[#E2E8F0] bg-white">
                  <div className="flex items-center justify-between text-[11px] text-[#475569]">
                    <span className="font-medium truncate">{d.label}</span>
                    <span className="text-[10px] text-[#64748B] ml-1">{d.weight}</span>
                  </div>
                  <div className="text-sm font-bold text-[#10241A] mt-1">
                    {v !== null && v !== undefined ? `${v.toFixed(1)}%` : '—'}
                  </div>
                  <div className="w-full h-1.5 bg-slate-100 rounded-full mt-1.5 overflow-hidden">
                    <div className={`h-full rounded-full ${badgeInfo.barCls}`} style={{ width: `${pct}%` }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Compact Key Findings Row */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
          {/* Response Classification Summary */}
          <div className="p-3 rounded-lg border border-[#E2E8F0] bg-[#FAFBF8]">
            <div className="font-semibold text-[#10241A] mb-1.5">Response Review Summary</div>
            {mlSummary && (mlSummary.total_evaluated || 0) > 0 ? (
              <div className="space-y-1 text-[#334155]">
                <div>Evaluated Responses: <strong>{mlSummary.total_evaluated}</strong></div>
                <div className="flex flex-wrap gap-1.5 mt-1">
                  <span className="px-2 py-0.5 rounded bg-emerald-50 text-emerald-800 border border-emerald-200">
                    Relevant: {mlSummary.relevant_count ?? 0}
                  </span>
                  <span className="px-2 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200">
                    Clarify: {(mlSummary.needs_clarification_count ?? 0) + (mlSummary.uncertain_count ?? 0)}
                  </span>
                </div>
              </div>
            ) : (
              <div className="text-[#64748B]">No evaluated interview responses yet.</div>
            )}
          </div>

          {/* Missing & Clarification Items */}
          <div className="p-3 rounded-lg border border-[#E2E8F0] bg-[#FAFBF8]">
            <div className="font-semibold text-[#10241A] mb-1.5">Missing & Clarification Items</div>
            {missingItems.length === 0 && unresolvedItems.length === 0 && flaggedDiscrepancies.length === 0 ? (
              <div className="text-emerald-700">No unresolved issues or missing items flagged.</div>
            ) : (
              <ul className="list-disc pl-4 space-y-0.5 text-[#334155] m-0">
                {flaggedDiscrepancies.slice(0, 2).map((d, i) => (
                  <li key={`disc-${i}`}>{d.comparison_topic}: {d.finding}</li>
                ))}
                {missingItems.slice(0, 2).map((m, i) => (
                  <li key={`miss-${i}`}>{m}</li>
                ))}
                {unresolvedItems.slice(0, 2).map((u, i) => (
                  <li key={`unres-${i}`}>{u}</li>
                ))}
              </ul>
            )}
          </div>

          {/* Socioeconomic Snapshot */}
          <div className="p-3 rounded-lg border border-[#E2E8F0] bg-[#FAFBF8]">
            <div className="font-semibold text-[#10241A] mb-1.5">Socioeconomic Snapshot</div>
            {socio && (socio.total_monthly_income_php !== null && socio.total_monthly_income_php !== undefined) ? (
              <div className="space-y-0.5 text-[#334155]">
                <div>Monthly Income: <strong>₱{socio.total_monthly_income_php.toLocaleString()}</strong></div>
                {socio.monthly_per_capita_income_php !== null && socio.monthly_per_capita_income_php !== undefined && (
                  <div>Per Capita: <strong>₱{socio.monthly_per_capita_income_php.toLocaleString()}</strong></div>
                )}
                <div className="text-[11px] text-[#5A7466] mt-1">{socio.income_status_note}</div>
              </div>
            ) : (
              <div className="text-[#64748B]">
                {socio?.income_status_note || 'Financial details will appear here once recorded.'}
              </div>
            )}
          </div>
        </div>

        {/* Expandable Assessment Details */}
        <div className="border-t border-[#E2E8F0] pt-3">
          <button
            type="button"
            onClick={() => setShowDetails((prev) => !prev)}
            className="text-xs font-semibold text-[#0B6B3A] hover:underline flex items-center gap-1.5 cursor-pointer bg-transparent border-0 p-0"
          >
            <i className={`fa-solid fa-chevron-${showDetails ? 'up' : 'down'} text-[10px]`} />
            {showDetails ? 'Hide Detailed Assessment & Technical Breakdown' : 'Show Detailed Assessment & Technical Breakdown'}
          </button>

          {showDetails && (
            <div className="mt-3 space-y-3">
              <div className="flex gap-2 border-b border-[#E2E8F0] pb-2">
                {(['per_question', 'cross_field', 'clarifications'] as const).map((t) => (
                  <button
                    key={t}
                    type="button"
                    onClick={() => setDetailTab(t)}
                    className={`text-xs px-3 py-1 rounded-md font-medium cursor-pointer border ${
                      detailTab === t
                        ? 'bg-[#0B6B3A] text-white border-[#0B6B3A]'
                        : 'bg-white text-[#475569] border-[#CBD5E1]'
                    }`}
                  >
                    {t === 'per_question'
                      ? `Per-Question (${assessment?.per_question_assessments?.length || 0})`
                      : t === 'cross_field'
                      ? `Cross-Field Checks (${assessment?.cross_field_discrepancies?.length || 0})`
                      : `Clarifications (${assessment?.clarification_history?.length || 0})`}
                  </button>
                ))}
              </div>

              {detailTab === 'per_question' && (
                <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
                  {(assessment?.per_question_assessments || []).map((q, idx) => (
                    <div key={`${q.question_key}-${idx}`} className="p-2.5 rounded-lg border border-[#E2E8F0] text-xs bg-white">
                      <div className="flex flex-wrap justify-between gap-2 font-semibold text-[#10241A]">
                        <span>{q.question_text}</span>
                        <span className="text-[11px] font-medium text-[#5A7466]">
                          {q.rf_display_label || q.assessment_status}
                          {q.sbert_cosine_similarity !== null && q.sbert_cosine_similarity !== undefined
                            ? ` • Similarity: ${(q.sbert_cosine_similarity * 100).toFixed(0)}%`
                            : ''}
                        </span>
                      </div>
                      <p className="text-[#334155] my-1">{q.patient_answer || 'No response recorded.'}</p>
                      <div className="text-[11px] text-[#64748B]">
                        Completeness: {q.response_completeness ?? '—'}% | Consistency: {q.information_consistency ?? '—'}%
                        {q.rf_relevance_probability !== null && q.rf_relevance_probability !== undefined
                          ? ` | Relevance Prob: ${(q.rf_relevance_probability * 100).toFixed(1)}%`
                          : ''}
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {detailTab === 'cross_field' && (
                <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
                  {(assessment?.cross_field_discrepancies || []).length === 0 ? (
                    <div className="text-xs text-[#64748B]">No cross-field discrepancies recorded.</div>
                  ) : (
                    (assessment?.cross_field_discrepancies || []).map((d, idx) => (
                      <div key={idx} className="p-2.5 rounded-lg border border-[#E2E8F0] text-xs bg-white">
                        <div className="flex justify-between font-semibold text-[#10241A]">
                          <span>{d.comparison_topic}</span>
                          <span className="text-[11px] uppercase text-[#5A7466]">{d.discrepancy_type}</span>
                        </div>
                        <p className="text-[#334155] my-1">{d.finding}</p>
                        <div className="text-[11px] text-[#64748B]">{d.explanation}</div>
                      </div>
                    ))
                  )}
                </div>
              )}

              {detailTab === 'clarifications' && (
                <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
                  {(assessment?.clarification_history || []).map((c, idx) => (
                    <div key={idx} className="p-2.5 rounded-lg border border-[#E2E8F0] text-xs bg-white">
                      <div className="flex justify-between font-semibold text-[#10241A]">
                        <span>{c.clarification_question}</span>
                        <span className="text-[11px] text-[#5A7466]">{c.resolution_status}</span>
                      </div>
                      <p className="text-[#334155] my-1">{c.explanation}</p>
                    </div>
                  ))}
                </div>
              )}

              {/* Technical Model & Formula Footer */}
              <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-200 text-[11px] text-[#475569] space-y-1">
                <div>
                  <strong>Scoring Formula (Provisional Research Rubric):</strong> Overall = (Information Consistency × 0.35) + (Response Completeness × 0.25) + (Cross-Field Consistency × 0.25) + (Clarification Resolution × 0.15)
                </div>
                <div>
                  <strong>Semantic Engine:</strong> {assessment?.model_representation || 'Interview Semantic Assessment (SBERT v3 + Random Forest v1.0.0)'}
                </div>
                <div className="text-[#64748B]">
                  {assessment?.disclaimer ||
                    'Supporting decision-aid only. Does not represent patient truthfulness, financial capacity, or charity eligibility.'}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
