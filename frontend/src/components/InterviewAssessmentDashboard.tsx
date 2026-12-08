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

  if (isLoading) {
    return (
      <div className="p-4 rounded-xl border border-[#E2E8F0] bg-white text-xs text-slate-600">
        Evaluating interview responses…
      </div>
    );
  }

  const perQ = assessment?.per_question_assessments || [];
  const ml = assessment?.ml_classification_summary;
  const modelUnavailable = !assessment || (perQ.length === 0 && !ml);

  const answered = perQ.filter((q) => Boolean((q.patient_answer || '').trim()));
  const unanswered = perQ.filter((q) => !(q.patient_answer || '').trim());

  const relevantCount =
    ml?.relevant_count !== undefined
      ? ml.relevant_count
      : answered.filter(
          (q) =>
            String(q.rf_predicted_class || q.assessment_status || '')
              .toUpperCase()
              .includes('RELEVANT') &&
            !String(q.rf_predicted_class || q.assessment_status || '')
              .toUpperCase()
              .includes('IRRELEVANT')
        ).length;

  const clarificationCount =
    ml?.needs_clarification_count !== undefined
      ? ml.needs_clarification_count
      : answered.filter(
          (q) =>
            q.uncertainty_flag ||
            String(q.rf_predicted_class || q.assessment_status || '')
              .toUpperCase()
              .includes('CLARIF') ||
            String(q.rf_predicted_class || q.assessment_status || '')
              .toUpperCase()
              .includes('IRRELEVANT')
        ).length;

  return (
    <div className="p-4 rounded-xl border border-[#E2E8F0] bg-white space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-2 border-b border-[#EEF2EF]">
        <div>
          <div className="font-bold text-[#0B6B3A] uppercase tracking-wide text-xs">
            Interview Response Summary
          </div>
          <div className="text-[11px] text-slate-500">
            Multilingual semantic relevance screening (English, Filipino, Taglish)
          </div>
        </div>
        {!isReadOnly && onRefreshAssessment && (
          <button
            type="button"
            onClick={onRefreshAssessment}
            className="px-3 py-1.5 rounded-lg bg-[#0B6B3A] text-white text-[11px] font-semibold hover:bg-[#09572F] transition"
          >
            Evaluate Responses
          </button>
        )}
      </div>

      {modelUnavailable ? (
        <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-slate-600 text-[11px]">
          <strong>Not Evaluated</strong> — Enter patient responses and click <em>Evaluate Responses</em> to run semantic
          relevance screening.
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <div className="p-3 rounded-lg border border-slate-200 bg-white">
              <div className="text-[11px] text-slate-500">Answered Questions</div>
              <div className="text-lg font-bold text-slate-800">{answered.length}</div>
            </div>
            <div className="p-3 rounded-lg border border-emerald-200 bg-emerald-50/40">
              <div className="text-[11px] text-emerald-800">Relevant Responses</div>
              <div className="text-lg font-bold text-[#0B6B3A]">{relevantCount}</div>
            </div>
            <div className="p-3 rounded-lg border border-amber-200 bg-amber-50/40">
              <div className="text-[11px] text-amber-800">Responses Needing Clarification</div>
              <div className="text-lg font-bold text-amber-900">{clarificationCount}</div>
            </div>
            <div className="p-3 rounded-lg border border-slate-200 bg-slate-50">
              <div className="text-[11px] text-slate-500">Unanswered Questions</div>
              <div className="text-lg font-bold text-slate-700">{unanswered.length}</div>
            </div>
          </div>

          <p className="text-[11px] text-slate-500 m-0">
            Unanswered questions are not classified as irrelevant. Responses flagged for clarification are advisory
            prompts for follow-up only and do not indicate dishonesty or patient ineligibility.
          </p>

          {perQ.length > 0 && (
            <div>
              <button
                type="button"
                onClick={() => setShowDetails((v) => !v)}
                className="text-[11px] font-semibold text-[#0B6B3A] hover:underline"
              >
                {showDetails ? 'Hide Per-Question Details' : 'View Per-Question Details'}
              </button>
              {showDetails && (
                <div className="mt-2 divide-y divide-slate-100 border border-slate-200 rounded-lg overflow-hidden">
                  {perQ.map((q, idx) => {
                    const isBlank = !(q.patient_answer || '').trim();
                    const statusText = isBlank
                      ? 'Unanswered'
                      : q.rf_display_label || q.assessment_status || 'Evaluated';
                    return (
                      <div key={q.question_key || idx} className="p-2.5 bg-white space-y-1">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-semibold text-slate-800">{q.question_text}</span>
                          <span className="px-2 py-0.5 rounded-full text-[10.5px] font-semibold bg-slate-100 text-slate-700 shrink-0">
                            {statusText}
                          </span>
                        </div>
                        <div className="text-[11px] text-slate-600">
                          {isBlank ? <span className="italic text-slate-400">No response entered.</span> : q.patient_answer}
                        </div>
                        {!isBlank && q.explanation && (
                          <div className="text-[10.5px] text-slate-500">{q.explanation}</div>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          )}
        </>
      )}
    </div>
  );
}
