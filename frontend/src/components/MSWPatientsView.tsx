'use client';
import React, { useState, useEffect, useMemo, Suspense } from 'react';
import Link from 'next/link';
import { useRouter, useSearchParams } from 'next/navigation';
import { DashboardLayout } from '@/components/DashboardLayout';
import { useAuth } from '@/context/AuthContext';
import { toast } from 'sonner';
import { fetchApi } from '@/lib/api';

export interface PatientRecordItem {
  id: string;
  patient_id: string;
  first_name: string;
  last_name: string;
  age: number | null;
  sex: 'M' | 'F' | string;
  residence_city: string;
  residence_region: string;
  contact: string;
  category: 'CHARITY' | 'REGULAR' | string;
  status: 'APPROVED' | 'DISAPPROVED/PROMISSORY' | 'PENDING' | string;
  email?: string;
  civil_status?: string;
  birthdate?: string;
  diagnosis?: string;
  assigned_msw?: string;
  registration_date?: string;
  has_account?: boolean;
  encounters?: any[];
  assistance_history?: any;
  disapproved_badge?: string;
  promissory_badge?: string;
  charity_case_no?: string;
}

export interface ReferralRecordItem {
  id: string;
  referral_no?: string;
  patient_id: string;
  patient_name: string;
  encounter_id?: string | null;
  encounter_date?: string | null;
  diagnosis: string;
  procedure: string;
  particulars?: { id?: number | string; name?: string; description?: string; amount: number }[];
  total: number;
  attending_doctor?: string;
  doctor_signature_title?: string;
  referring_individual?: string;
  referring_signature_title?: string;
  status: string;
  charity_case_no?: string;
  approved_by?: string;
  approved_at?: string;
  rejected_by?: string;
  rejected_at?: string;
  rejection_reason?: string;
  assessment_id?: string;
  created_at?: string;
  contact?: string;
  assistance_history?: {
    classification: string;
    badge_label: string;
    is_first_assistance: boolean;
    is_repeat_assistance: boolean;
    total_previous_requests: number;
    previous_msw_approved_cases: number;
    previous_final_approved_grants: number;
    most_recent_request_date?: string | null;
  };
}

export function MSWPatientsContent({
  initialTab,
}: {
  initialTab?: 'charity' | 'referrals' | 'approved_cases' | 'pending' | 'promissory';
}) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const tabFromQuery = searchParams?.get('tab');

  const [patients, setPatients] = useState<PatientRecordItem[]>([]);
  const [referrals, setReferrals] = useState<ReferralRecordItem[]>([]);
  const [selectedReferral, setSelectedReferral] = useState<ReferralRecordItem | null>(null);
  const [approvalModalReferral, setApprovalModalReferral] = useState<ReferralRecordItem | null>(null);
  const [approvalConfirmed, setApprovalConfirmed] = useState(false);
  const [isApproving, setIsApproving] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'charity' | 'referrals' | 'approved_cases' | 'pending' | 'promissory'>(
    initialTab || (tabFromQuery as any) || 'charity'
  );
  const [searchQuery, setSearchQuery] = useState('');
  const [sexFilter, setSexFilter] = useState('All');
  const [statusFilter, setStatusFilter] = useState('All');
  const [rowsPerPage, setRowsPerPage] = useState('10');
  const [currentPage, setCurrentPage] = useState(1);
  const [assessmentsList, setAssessmentsList] = useState<any[]>([]);
  const [assessmentsByPatient, setAssessmentsByPatient] = useState<Record<string, any>>({});

  // Synchronize tab from URL query or initialTab
  useEffect(() => {
    if (initialTab) {
      setActiveTab(initialTab);
    } else if (tabFromQuery === 'referrals') {
      setActiveTab('referrals');
    } else if (tabFromQuery === 'approved_cases') {
      setActiveTab('approved_cases');
    } else if (tabFromQuery === 'pending') {
      setActiveTab('pending');
    } else if (tabFromQuery === 'promissory' || tabFromQuery === 'disapproved') {
      setActiveTab('promissory');
    } else {
      setActiveTab('charity');
    }
  }, [tabFromQuery, initialTab]);

  const fetchSeqRef = React.useRef(0);

  const isReferralRejected = (r: ReferralRecordItem): boolean => {
    const s = String(r.status || '').trim().toUpperCase();
    return s === 'MSW REJECTED' || s === 'REJECTED' || s === 'DECLINED' || s === 'CANCELLED';
  };

  const isReferralMswApproved = (r: ReferralRecordItem): boolean => {
    if (isReferralRejected(r)) return false;
    const s = String(r.status || '').trim().toUpperCase();
    return (
      s === 'MSW APPROVED' ||
      s === 'APPROVED' ||
      s === 'ASSESSMENT IN PROGRESS' ||
      s === 'ASSESSMENT_IN_PROGRESS' ||
      s === 'SUBMITTED' ||
      s === 'PENDING_APPROVAL' ||
      s === 'PENDING INSTITUTIONAL APPROVAL' ||
      s === 'COMPLETED' ||
      Boolean(r.charity_case_no) ||
      Boolean(r.approved_at)
    );
  };

  const fetchPatientsAndReferrals = async () => {
    const seq = ++fetchSeqRef.current;
    setIsLoading(true);
    try {
      const [patientsRes, referralsRes, assessmentsRes] = await Promise.allSettled([
        fetchApi('/patients'),
        fetchApi('/referrals'),
        fetchApi('/assessments'),
      ]);

      if (seq !== fetchSeqRef.current) return;

      const rejectedAuth = [patientsRes, referralsRes, assessmentsRes].find(
        (r) => r.status === 'rejected' && (r.reason as any)?.status === 401
      );
      if (rejectedAuth) {
        toast.error('Your MSW session has expired or is unauthorized. Please sign in again.');
        return;
      }

      const patientsData = patientsRes.status === 'fulfilled' ? patientsRes.value : [];
      const referralsData = referralsRes.status === 'fulfilled' ? referralsRes.value : { referrals: [] };
      const assessmentsData = assessmentsRes.status === 'fulfilled' ? assessmentsRes.value : [];

      if (Array.isArray(assessmentsData)) {
        setAssessmentsList(assessmentsData);
        const map: Record<string, any> = {};
        for (const a of assessmentsData) {
          if (a?.patient_id && !map[a.patient_id]) {
            map[a.patient_id] = a;
          }
        }
        setAssessmentsByPatient(map);
      }

      const refList: ReferralRecordItem[] = Array.isArray(referralsData?.referrals)
        ? referralsData.referrals
        : [];

      const approvedPatientIds = new Set(
        refList
          .filter((r) => isReferralMswApproved(r))
          .map((r) => String(r.patient_id || '').trim().toUpperCase())
      );

      if (Array.isArray(patientsData)) {
        // Include patients with category === 'CHARITY' OR an MSW-approved referral / charity case no
        const charityOnly = patientsData.filter(
          (p: any) =>
            p.category === 'CHARITY' ||
            Boolean(p.charity_case_no) ||
            approvedPatientIds.has(String(p.patient_id || '').trim().toUpperCase())
        );
        setPatients(charityOnly);
      }

      setReferrals(refList);
    } catch (err: any) {
      if (seq !== fetchSeqRef.current) return;
      toast.error('Failed to load registered patients and referral records.');
    } finally {
      if (seq === fetchSeqRef.current) {
        setIsLoading(false);
      }
    }
  };

  useEffect(() => {
    fetchPatientsAndReferrals();
  }, []);

  const handleConfirmApproval = async () => {
    if (!approvalModalReferral || !approvalConfirmed || isApproving) return;
    setIsApproving(true);
    try {
      const res = await fetchApi(`/referrals/${encodeURIComponent(approvalModalReferral.id)}/approve`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'x-user-role': 'msw',
          'x-user-id': 'msw_lead',
        },
        body: JSON.stringify({
          patient_id: approvalModalReferral.patient_id,
          notes: 'MSW confirmed approval via review modal.',
        }),
      });

      if (res && res.referral) {
        toast.success(`Referral ${approvalModalReferral.id} approved! Charity Case No: ${res.referral.charity_case_no || 'Assigned'}`);
        setApprovalModalReferral(null);
        setApprovalConfirmed(false);
        if (selectedReferral && selectedReferral.id === approvalModalReferral.id) {
          setSelectedReferral(res.referral);
        }
        await fetchPatientsAndReferrals();
      } else {
        toast.error('Failed to approve referral. Please try again.');
      }
    } catch (err: any) {
      toast.error(err?.message || 'Error occurred while approving referral.');
    } finally {
      setIsApproving(false);
    }
  };

  // Filter Charity Patients
  const filteredPatients = useMemo(() => {
    return patients.filter((p) => {
      if (activeTab === 'pending') {
        if (p.status !== 'PENDING') return false;
      } else if (activeTab === 'promissory') {
        const isPromissory =
          p.status === 'DISAPPROVED/PROMISSORY' ||
          p.status?.includes('PROMISSORY') ||
          p.status?.includes('DISAPPROVED');
        if (!isPromissory) return false;
      }

      if (sexFilter !== 'All' && p.sex !== sexFilter) return false;
      if (statusFilter !== 'All' && p.status !== statusFilter) return false;

      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        const fullName = `${p.first_name} ${p.last_name}`.toLowerCase();
        const pid = (p.patient_id || '').toLowerCase();
        const diag = (p.diagnosis || '').toLowerCase();
        const city = (p.residence_city || '').toLowerCase();
        if (!fullName.includes(q) && !pid.includes(q) && !diag.includes(q) && !city.includes(q)) {
          return false;
        }
      }
      return true;
    });
  }, [patients, activeTab, sexFilter, statusFilter, searchQuery]);

  // Pending Referrals (Awaiting MSW Approval) — strictly mutually exclusive with MSW-Approved Charity Cases
  const pendingReferrals = useMemo(() => {
    return referrals.filter((r) => !isReferralMswApproved(r) && !isReferralRejected(r));
  }, [referrals]);

  // MSW-Approved Charity Cases — strictly mutually exclusive with Pending Referrals
  const approvedCharityCases = useMemo(() => {
    return referrals.filter((r) => isReferralMswApproved(r));
  }, [referrals]);

  // Filter Pending Referrals
  const filteredPendingReferrals = useMemo(() => {
    return pendingReferrals.filter((r) => {
      if (!searchQuery.trim()) return true;
      const q = searchQuery.toLowerCase();
      const pid = (r.patient_id || '').toLowerCase();
      const name = (r.patient_name || '').toLowerCase();
      const diag = (r.diagnosis || '').toLowerCase();
      const proc = (r.procedure || '').toLowerCase();
      const refId = (r.id || '').toLowerCase();
      const doc = (r.referring_individual || '').toLowerCase();
      return pid.includes(q) || name.includes(q) || diag.includes(q) || proc.includes(q) || refId.includes(q) || doc.includes(q);
    });
  }, [pendingReferrals, searchQuery]);

  // Filter Approved Cases
  const filteredApprovedCases = useMemo(() => {
    return approvedCharityCases.filter((r) => {
      if (!searchQuery.trim()) return true;
      const q = searchQuery.toLowerCase();
      const pid = (r.patient_id || '').toLowerCase();
      const name = (r.patient_name || '').toLowerCase();
      const diag = (r.diagnosis || '').toLowerCase();
      const proc = (r.procedure || '').toLowerCase();
      const refId = (r.id || '').toLowerCase();
      const caseNo = (r.charity_case_no || '').toLowerCase();
      const doc = (r.referring_individual || '').toLowerCase();
      return pid.includes(q) || name.includes(q) || diag.includes(q) || proc.includes(q) || refId.includes(q) || caseNo.includes(q) || doc.includes(q);
    });
  }, [approvedCharityCases, searchQuery]);

  // Pagination
  const pageSize = parseInt(rowsPerPage, 10);
  const currentItemsCount =
    activeTab === 'referrals'
      ? filteredPendingReferrals.length
      : activeTab === 'approved_cases'
      ? filteredApprovedCases.length
      : filteredPatients.length;
  const totalPages = Math.ceil(currentItemsCount / pageSize) || 1;

  const paginatedPatients = filteredPatients.slice(
    (currentPage - 1) * pageSize,
    currentPage * pageSize
  );

  const paginatedPendingReferrals = filteredPendingReferrals.slice(
    (currentPage - 1) * pageSize,
    currentPage * pageSize
  );

  const paginatedApprovedCases = filteredApprovedCases.slice(
    (currentPage - 1) * pageSize,
    currentPage * pageSize
  );

  const formatReferralStatusLabel = (status?: string) => {
    const raw = String(status || '').trim();
    if (!raw) return 'Awaiting MSW Review';
    if (raw.toUpperCase() === 'ENDORSED FOR FINANCIAL ASSISTANCE') {
      return raw === raw.toUpperCase() ? 'ENDORSED FOR MEDICAL ASSISTANCE' : 'Endorsed for Medical Assistance';
    }
    return raw;
  };

  // -------------------------------------------------------------
  // IN-PAGE REFERRAL DETAILS VIEW (NOT MODAL)
  // -------------------------------------------------------------
  if (selectedReferral) {
    return (
      <DashboardLayout
        title={`Referral ${selectedReferral.id} · Clinical Dossier`}
        subtitle="Ophthalmological Foundation of the Philippines — Official Clinical Referral for Medical Assistance (Procedure Quotation Subsidy)"
      >
        <div className="space-y-6 animate-in fade-in duration-150">
          {/* Top Bar with Back Navigation & Direct Assess Action */}
          <div className="bg-white rounded-2xl p-4 sm:p-5 border border-[#EEF2EF] shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <button
              type="button"
              onClick={() => setSelectedReferral(null)}
              className="px-4 py-2.5 rounded-xl border border-[#D5E2D9] bg-white hover:bg-[#FAFBF8] text-xs font-bold text-[#10241A] transition flex items-center gap-2 cursor-pointer shadow-2xs"
            >
              <i className="fa-solid fa-arrow-left text-[#0B6B3A] text-xs" />
              <span>Back to Referrals Directory</span>
            </button>

            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => window.print()}
                className="px-4 py-2.5 rounded-xl border border-[#D5E2D9] bg-white hover:bg-[#FAFBF8] text-xs font-semibold text-[#5A7466] transition flex items-center gap-2 cursor-pointer shadow-2xs"
              >
                <i className="fa-solid fa-print text-xs" />
                <span>Print Referral Slip</span>
              </button>
              <Link
                href={`/patients/${encodeURIComponent(selectedReferral.patient_id)}?tab=referral`}
                className="px-4 py-2.5 rounded-xl bg-[#0B6B3A] hover:bg-[#064826] text-white text-xs font-bold transition flex items-center gap-2 shadow-xs no-underline cursor-pointer"
              >
                <i className="fa-solid fa-folder-open text-xs" />
                <span>View Patient Dossier</span>
              </Link>
              {selectedReferral.status !== 'MSW APPROVED' && (
                <button
                  type="button"
                  onClick={() => setApprovalModalReferral(selectedReferral)}
                  className="px-5 py-2.5 rounded-xl bg-[#0B6B3A] hover:bg-[#064826] text-white text-xs font-bold transition flex items-center gap-2 shadow-xs cursor-pointer"
                >
                  <i className="fa-solid fa-check text-xs" />
                  <span>Approve Referral</span>
                </button>
              )}
            </div>
          </div>

          {/* Official Referral Slip Dossier Card */}
          <div className="bg-white rounded-2xl border border-[#D5E2D9] shadow-sm p-6 sm:p-8 space-y-6">
            {/* Slip Header Banner */}
            <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4 pb-6 border-b border-[#EEF2EF]">
              <div className="flex items-start gap-4">
                <div className="w-12 h-12 rounded-xl bg-[#E8F5EC] text-[#0B6B3A] flex items-center justify-center text-xl shrink-0">
                  <i className="fa-solid fa-hand-holding-medical" />
                </div>
                <div>
                  <div className="inline-flex items-center gap-2 px-2.5 py-0.5 rounded-md bg-[#E8F5EC] text-[#0B6B3A] text-[11px] font-bold uppercase tracking-wider mb-1">
                    <span>Clinical Medical Assistance Referral</span>
                    <span>&bull;</span>
                    <span className="font-mono">{selectedReferral.id}</span>
                  </div>
                  <h2 className="font-['Outfit'] text-2xl font-bold text-[#10241A]">
                    Official Clinical Referral Slip &amp; Endorsement
                  </h2>
                  <p className="text-xs text-[#5A7466] mt-0.5">
                    Endorsed by attending ophthalmic surgeon to Medical Social Work for clinic procedure quotation subsidy evaluation.
                  </p>
                </div>
              </div>
              <span className="px-3 py-1 rounded-full text-xs font-extrabold bg-amber-50 text-amber-900 border border-amber-300 uppercase tracking-wider inline-flex items-center gap-1.5 self-start">
                <i className="fa-solid fa-handshake-angle text-[10px]" />
                <span>{formatReferralStatusLabel(selectedReferral.status)}</span>
              </span>
            </div>

            {/* Patient & Clinical Details Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 p-5 rounded-xl bg-[#FAFBF8] border border-[#EEF2EF]">
              <div>
                <span className="text-[10.5px] uppercase font-bold text-[#5A7466] block">Referred Patient</span>
                <span className="font-bold text-base text-[#10241A] block mt-0.5">{selectedReferral.patient_name}</span>
                <div className="text-xs text-[#64748B] font-mono mt-1 flex items-center gap-2">
                  <span className="bg-white px-2 py-0.5 rounded border border-[#E2E8F0] font-bold text-[#10241A]">
                    {selectedReferral.patient_id}
                  </span>
                  {selectedReferral.contact && <span>&bull; {selectedReferral.contact}</span>}
                </div>
              </div>

              <div>
                <span className="text-[10.5px] uppercase font-bold text-[#5A7466] block">Referring Clinic Desk</span>
                <span className="font-semibold text-xs text-[#10241A] block mt-0.5">
                  {selectedReferral.referring_individual || 'Clinic Medical Desk'}
                </span>
                <span className="text-[11px] text-[#64748B] block">
                  {selectedReferral.referring_signature_title || 'Clinic Medical Administrator'}
                </span>
              </div>

              <div className="pt-2 border-t border-[#EEF2EF]">
                <span className="text-[10.5px] uppercase font-bold text-[#5A7466] block">Clinical Ophthalmology Diagnosis</span>
                <span className="font-semibold text-sm text-[#10241A] block mt-0.5">{selectedReferral.diagnosis}</span>
              </div>

              <div className="pt-2 border-t border-[#EEF2EF]">
                <span className="text-[10.5px] uppercase font-bold text-[#5A7466] block">Endorsed Procedure / Surgery</span>
                <span className="font-bold text-sm text-[#0B6B3A] block mt-0.5">{selectedReferral.procedure}</span>
                <span className="text-[11px] text-[#64748B] block mt-0.5">
                  Attending Surgeon: {selectedReferral.attending_doctor || 'Attending Ophthalmologist'}
                </span>
              {selectedReferral.encounter_id && (
                <Link
                  href={`/patients/${encodeURIComponent(selectedReferral.patient_id)}?tab=appointments&encounter=${encodeURIComponent(selectedReferral.encounter_id)}`}
                  className="mt-2 inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border border-[#BAE6FD] bg-[#F0F9FF] hover:bg-[#E0F2FE] text-[11px] font-semibold text-[#0369A1] no-underline"
                >
                  <i className="fa-solid fa-link text-[9px]" />
                  <span>Originating Procedure &amp; Checkup:</span>
                  <span className="font-mono font-bold">{selectedReferral.encounter_id}</span>
                  {selectedReferral.encounter_date && <span className="text-[#334155]">({selectedReferral.encounter_date})</span>}
                </Link>
              )}
              </div>
            </div>

            {/* Itemized Quotation & Particulars Breakdown */}
            <div>
              <div className="flex items-center justify-between mb-2.5">
                <h4 className="text-xs font-bold text-[#10241A] uppercase tracking-wider flex items-center gap-2">
                  <i className="fa-solid fa-list-check text-[#0B6B3A]" />
                  <span>Itemized Hospital &amp; Surgical Fee Breakdown</span>
                </h4>
                <span className="text-[11px] text-[#5A7466]">Approved Clinical Quotation</span>
              </div>

              <div className="border border-[#EEF2EF] rounded-xl overflow-hidden bg-white">
                <table className="w-full text-xs">
                  <thead className="bg-[#FAFBF8] border-b border-[#EEF2EF] text-[#5A7466]">
                    <tr>
                      <th className="py-2.5 px-4 text-left font-bold uppercase text-[10px] w-12">No.</th>
                      <th className="py-2.5 px-4 text-left font-bold uppercase text-[10px]">Item Particulars / Description</th>
                      <th className="py-2.5 px-4 text-right font-bold uppercase text-[10px] w-36">Quotation Amount</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#EEF2EF]">
                    {(!selectedReferral.particulars || selectedReferral.particulars.length === 0) ? (
                      <tr>
                        <td colSpan={3} className="py-4 px-4 text-center text-xs text-[#5A7466] italic">
                          Itemized quotation details unavailable
                        </td>
                      </tr>
                    ) : (
                      selectedReferral.particulars.map((p, idx) => (
                        <tr key={idx} className="hover:bg-[#FAFBF8]">
                          <td className="py-2.5 px-4 font-mono text-[#5A7466]">{idx + 1}</td>
                          <td className="py-2.5 px-4 text-[#10241A] font-medium">{p.name || p.description || '—'}</td>
                          <td className="py-2.5 px-4 text-right font-mono text-[#10241A]">
                            ₱{Number(p.amount).toLocaleString('en-US', { minimumFractionDigits: 2 })}
                          </td>
                        </tr>
                      ))
                    )}
                    <tr className="bg-[#E8F5EC]/40 font-bold">
                      <td colSpan={2} className="py-3 px-4 text-[#0B6B3A] uppercase tracking-wider text-[11px]">
                        TOTAL ESTIMATED SURGICAL QUOTATION
                      </td>
                      <td className="py-3 px-4 text-right font-mono text-base font-bold text-[#0B6B3A]">
                        ₱{Number(selectedReferral.total || 0).toLocaleString('en-US', { minimumFractionDigits: 2 })}
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>

            {/* Medical Staff Signatures Block (Matching Admin Referral Form Format) */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-4 border-t border-[#EEF2EF]">
              <div className="p-4 rounded-xl border border-[#EEF2EF] bg-white space-y-3">
                <div className="text-[10.5px] uppercase font-bold text-[#5A7466]">Attending Doctor :</div>
                <div className="h-9 px-3 border border-[#E2E8F0] rounded-lg bg-[#FAFBF8] flex items-center text-xs font-semibold text-[#10241A]">
                  {selectedReferral.attending_doctor || 'Dr. J. E. Garcia, MD'}
                </div>
                <div className="flex items-center justify-between gap-3 pt-1">
                  <span className="text-[10.5px] uppercase font-bold text-[#5A7466]">Signature:</span>
                  <div className="h-8 px-3 border border-[#E2E8F0] rounded-lg bg-[#FAFBF8] flex items-center text-xs italic font-medium text-[#0B6B3A]">
                    {(selectedReferral as any).doctor_signature_title || (selectedReferral as any).attending_signature || (selectedReferral as any).doctor_signature || selectedReferral.attending_doctor || 'Dr. J. E. Garcia, MD'}
                  </div>
                </div>
              </div>

              <div className="p-4 rounded-xl border border-[#EEF2EF] bg-white space-y-3">
                <div className="text-[10.5px] uppercase font-bold text-[#5A7466]">Referring Individual :</div>
                <div className="h-9 px-3 border border-[#E2E8F0] rounded-lg bg-[#FAFBF8] flex items-center text-xs font-semibold text-[#10241A]">
                  {selectedReferral.referring_individual || 'Dr. Roberto Reyes, MD, DPBO'}
                </div>
                <div className="flex items-center justify-between gap-3 pt-1">
                  <span className="text-[10.5px] uppercase font-bold text-[#5A7466]">Signature:</span>
                  <div className="h-8 px-3 border border-[#E2E8F0] rounded-lg bg-[#FAFBF8] flex items-center text-xs italic font-medium text-[#0B6B3A]">
                    {(selectedReferral as any).referring_signature || selectedReferral.referring_individual || 'Dr. Roberto Reyes, MD, DPBO'}
                  </div>
                </div>
              </div>
            </div>

            {/* Bottom Proceed CTA */}
            <div className="pt-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-t border-[#EEF2EF]">
              <button
                type="button"
                onClick={() => setSelectedReferral(null)}
                className="px-4 py-2.5 rounded-xl border border-[#D5E2D9] bg-white hover:bg-[#FAFBF8] text-xs font-semibold text-[#10241A] transition cursor-pointer"
              >
                &larr; Return to Table
              </button>

              <div className="flex items-center gap-3">
                <Link
                  href={`/patients/${encodeURIComponent(selectedReferral.patient_id)}?tab=referral`}
                  className="px-5 py-2.5 rounded-xl border border-[#D5E2D9] bg-white hover:bg-[#FAFBF8] text-[#10241A] text-xs font-bold transition flex items-center justify-center gap-2 shadow-2xs no-underline cursor-pointer"
                >
                  <i className="fa-solid fa-folder-open text-xs text-[#0B6B3A]" />
                  <span>View Patient Dossier</span>
                </Link>

                {selectedReferral.status !== 'MSW APPROVED' ? (
                  <button
                    type="button"
                    onClick={() => setApprovalModalReferral(selectedReferral)}
                    className="px-6 py-2.5 rounded-xl bg-[#0B6B3A] hover:bg-[#064826] text-white text-xs font-bold transition flex items-center justify-center gap-2 shadow-xs cursor-pointer"
                  >
                    <i className="fa-solid fa-check text-xs" />
                    <span>Approve Referral</span>
                  </button>
                ) : (
                  <Link
                    href={`/patients/${encodeURIComponent(selectedReferral.patient_id)}?tab=assessment`}
                    className="px-6 py-2.5 rounded-xl bg-[#0B6B3A] hover:bg-[#064826] text-white text-xs font-bold transition flex items-center justify-center gap-2 shadow-xs no-underline cursor-pointer"
                  >
                    <i className="fa-solid fa-certificate text-xs" />
                    <span>View Approved Case Dossier</span>
                  </Link>
                )}
              </div>
            </div>
          </div>
        </div>
      </DashboardLayout>
    );
  }

  // -------------------------------------------------------------
  // DIRECTORY VIEW (TABLE OF CHARITY PATIENTS / REFERRALS)
  // -------------------------------------------------------------
  return (
    <DashboardLayout
      title={activeTab === 'referrals' ? 'Referrals for Medical Assistance' : 'Charity Patient Records'}
      subtitle="Ophthalmological Foundation of the Philippines — Clinical Social Services & Charity Directory"
    >
      <div className="space-y-6">
        {/* Top Header Card */}
        <div className="bg-white rounded-2xl p-6 border border-[#EEF2EF] shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-[#E8F5EC] text-[#0B6B3A]">
                Clinical Social Services Directory
              </span>
              <span className="text-xs text-[#64748B]">&bull; Charity Grantees &amp; Medical Assistance Referrals</span>
            </div>
            <h2 className="font-['Outfit'] text-2xl font-bold text-[#10241A]">
              {activeTab === 'referrals'
                ? 'Referrals for Medical Assistance'
                : activeTab === 'approved_cases'
                ? 'MSW-Approved Charity Cases'
                : 'Charity Patient Master Records'}
            </h2>
            <p className="text-xs sm:text-sm text-[#5A7466] mt-0.5">
              {activeTab === 'referrals'
                ? 'Review clinic patients officially endorsed by attending eye surgeons for procedure quotation subsidy and medical assistance.'
                : activeTab === 'approved_cases'
                ? 'Physician referrals approved by MSW with generated Charity Case Numbers. Open dossier to start/continue assessment.'
                : 'Review registered indigent beneficiaries, launch clinical assessments, and manage procedure quotation subsidies.'}
            </p>
          </div>

          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={fetchPatientsAndReferrals}
              className="px-4 py-2.5 rounded-xl border border-[#D5E2D9] bg-white hover:bg-[#FAFBF8] text-xs font-semibold text-[#10241A] transition flex items-center gap-2 cursor-pointer shadow-2xs"
            >
              <i className="fa-solid fa-arrows-rotate text-xs text-[#0B6B3A]" />
              <span>Refresh</span>
            </button>
          </div>
        </div>

        {/* Directory Tab Navigation */}
        <div className="flex items-center gap-2 border-b border-[#EEF2EF] pb-2 overflow-x-auto">
          {[
            {
              id: 'charity',
              label: 'Charity Patients',
              icon: 'fa-hand-holding-heart',
              count: patients.length,
            },
            {
              id: 'referrals',
              label: 'Medical Assistance Referrals',
              icon: 'fa-hand-holding-medical',
              count: pendingReferrals.length,
              badgeColor: 'bg-amber-100 text-amber-800 border border-amber-300 font-extrabold',
            },
            {
              id: 'approved_cases',
              label: 'MSW-Approved Charity Cases',
              icon: 'fa-circle-check',
              count: approvedCharityCases.length,
              badgeColor: 'bg-emerald-100 text-[#0B6B3A] border border-emerald-300 font-extrabold',
            },
            {
              id: 'pending',
              label: 'Pending',
              icon: 'fa-clock',
              count: patients.filter((p) => p.status === 'PENDING').length,
            },
            {
              id: 'promissory',
              label: 'Disapproved / Promissory',
              icon: 'fa-file-signature',
              count: patients.filter(
                (p) =>
                  p.status === 'DISAPPROVED/PROMISSORY' ||
                  p.status?.includes('PROMISSORY') ||
                  p.status?.includes('DISAPPROVED')
              ).length,
            },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => {
                setActiveTab(tab.id as any);
                setCurrentPage(1);
              }}
              className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold transition whitespace-nowrap cursor-pointer ${
                activeTab === tab.id
                  ? 'bg-[#0B6B3A] text-white shadow-xs'
                  : 'bg-white text-[#5A7466] hover:bg-[#F8FAFC] border border-[#EEF2EF]'
              }`}
            >
              <i className={`fa-solid ${tab.icon} text-xs ${activeTab === tab.id ? 'text-white' : ''}`} />
              <span>{tab.label}</span>
              <span
                className={`px-1.5 py-0.5 rounded-full text-[10px] ${
                  activeTab === tab.id
                    ? 'bg-white/25 text-white'
                    : tab.badgeColor || 'bg-[#EEF2EF] text-[#334155]'
                }`}
              >
                {tab.count}
              </span>
            </button>
          ))}
        </div>

        {/* Search & Filters */}
        <div className="bg-white rounded-2xl p-4 border border-[#EEF2EF] shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="relative flex-1">
            <i className="fa-solid fa-magnifying-glass absolute left-3.5 top-1/2 -translate-y-1/2 text-gray-400 text-xs" />
            <input
              type="text"
              placeholder={
                activeTab === 'referrals'
                  ? 'Search by Referral #, Patient Name, Diagnosis, or Procedure...'
                  : 'Search by Charity Case No. (MSW_FA_1126-XX), Name, Diagnosis, or City...'
              }
              value={searchQuery}
              onChange={(e) => {
                setSearchQuery(e.target.value);
                setCurrentPage(1);
              }}
              className="w-full pl-9 pr-4 py-2 bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl text-xs text-[#1E293B] focus:outline-none focus:border-[#0B6B3A] focus:bg-white transition"
            />
          </div>

          <div className="flex items-center gap-3">
            {activeTab !== 'referrals' && (
              <>
                <select
                  value={statusFilter}
                  onChange={(e) => {
                    setStatusFilter(e.target.value);
                    setCurrentPage(1);
                  }}
                  className="px-3 py-2 bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl text-xs text-[#1E293B] focus:outline-none focus:border-[#0B6B3A]"
                >
                  <option value="All">Status: All</option>
                  <option value="APPROVED">APPROVED</option>
                  <option value="DISAPPROVED/PROMISSORY">DISAPPROVED/PROMISSORY</option>
                  <option value="PENDING">PENDING</option>
                </select>

                <select
                  value={sexFilter}
                  onChange={(e) => {
                    setSexFilter(e.target.value);
                    setCurrentPage(1);
                  }}
                  className="px-3 py-2 bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl text-xs text-[#1E293B] focus:outline-none focus:border-[#0B6B3A]"
                >
                  <option value="All">Sex: All</option>
                  <option value="M">Male (M)</option>
                  <option value="F">Female (F)</option>
                </select>
              </>
            )}

            <select
              value={rowsPerPage}
              onChange={(e) => {
                setRowsPerPage(e.target.value);
                setCurrentPage(1);
              }}
              className="px-3 py-2 bg-[#F8FAFC] border border-[#E2E8F0] rounded-xl text-xs text-[#1E293B] focus:outline-none focus:border-[#0B6B3A]"
            >
              <option value="10">10 per page</option>
              <option value="25">25 per page</option>
              <option value="50">50 per page</option>
            </select>
          </div>
        </div>

        {/* Directory Tables */}
        <div className="bg-white rounded-2xl border border-[#EEF2EF] shadow-sm overflow-hidden">
          {isLoading ? (
            <div className="py-20 text-center">
              <i className="fa-solid fa-circle-notch fa-spin text-3xl text-[#0B6B3A] mb-3" />
              <p className="text-xs font-semibold text-[#64748B]">Loading records...</p>
            </div>
          ) : activeTab === 'referrals' ? (
            /* TAB: FINANCIAL ASSISTANCE REFERRALS (Pending MSW Review & Approval) */
            filteredPendingReferrals.length === 0 ? (
              <div className="py-16 text-center">
                <div className="w-14 h-14 rounded-full bg-emerald-50 text-[#0B6B3A] border border-emerald-200 flex items-center justify-center mx-auto mb-3 text-2xl">
                  <i className="fa-solid fa-file-invoice" />
                </div>
                <h4 className="text-base font-bold text-[#10241A] mb-1">No Pending Clinical Referrals</h4>
                <p className="text-xs text-[#64748B] max-w-sm mx-auto mb-4">
                  There are currently no physician-endorsed medical assistance referrals awaiting MSW review.
                </p>
                <button
                  type="button"
                  onClick={() => setSearchQuery('')}
                  className="px-4 py-2 rounded-xl bg-[#E8F5EC] text-[#0B6B3A] text-xs font-bold hover:bg-[#D5E6DC] transition cursor-pointer"
                >
                  Clear Search
                </button>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs sm:text-sm text-[#24352B]">
                  <thead className="bg-[#FAFBF8] text-[#5A7466] text-xs uppercase tracking-wider border-b border-[#EEF2EF]">
                    <tr>
                      <th className="py-3.5 px-6 font-semibold">Referred Patient</th>
                      <th className="py-3.5 px-6 font-semibold">Assistance History</th>
                      <th className="py-3.5 px-6 font-semibold">Diagnosis &amp; Procedure</th>
                      <th className="py-3.5 px-6 font-semibold">Quotation / Fee</th>
                      <th className="py-3.5 px-6 font-semibold">Endorsing Physician / Referring Officer</th>
                      <th className="py-3.5 px-6 font-semibold text-center">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#EEF2EF]">
                    {paginatedPendingReferrals.map((ref) => {
                      const historyInfo = ref.assistance_history;
                      const isFirst = historyInfo ? historyInfo.is_first_assistance : true;
                      const isRepeat = historyInfo ? historyInfo.is_repeat_assistance : false;
                      const badgeText = historyInfo?.badge_label || (isRepeat ? 'REPEAT ASSISTANCE' : 'FIRST ASSISTANCE');

                      return (
                        <tr
                          key={ref.id}
                          className="hover:bg-[#FAFBF8] transition cursor-pointer group"
                          onClick={() => router.push(`/patients/${encodeURIComponent(ref.patient_id)}?tab=referral`)}
                        >
                          <td className="py-4 px-6 font-medium text-[#10241A] whitespace-nowrap">
                            <div className="font-bold text-[#10241A] group-hover:text-[#0B6B3A] transition">
                              {ref.patient_name}
                            </div>
                            <div className="text-[11px] text-[#64748B] flex items-center gap-1.5 font-mono">
                              <span className="font-semibold text-emerald-800">{ref.patient_id}</span>
                              <span>&bull;</span>
                              <span className="text-slate-600 font-mono text-[10px]">{ref.id}</span>
                            </div>
                          </td>
                          <td className="py-4 px-6 whitespace-nowrap">
                            {isRepeat ? (
                              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-[11px] font-bold bg-amber-50 text-amber-800 border border-amber-300">
                                <i className="fa-solid fa-clock-rotate-left text-[10px] text-amber-600" />
                                <span>{badgeText}</span>
                              </span>
                            ) : isFirst ? (
                              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-[11px] font-bold bg-emerald-50 text-emerald-800 border border-emerald-300">
                                <i className="fa-solid fa-star text-[10px] text-emerald-600" />
                                <span>FIRST ASSISTANCE</span>
                              </span>
                            ) : (
                              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-[11px] font-semibold bg-slate-100 text-slate-700 border border-slate-300">
                                <i className="fa-solid fa-question-circle text-[10px]" />
                                <span>HISTORY NOT AVAILABLE</span>
                              </span>
                            )}
                          </td>
                          <td className="py-4 px-6 max-w-sm">
                            <div className="font-semibold text-xs text-[#10241A] truncate">{ref.diagnosis}</div>
                            <div className="text-[11px] text-[#0B6B3A] font-medium truncate mt-0.5">{ref.procedure}</div>
                          </td>
                          <td className="py-4 px-6 whitespace-nowrap font-mono font-bold text-[#0B6B3A]">
                            ₱{Number(ref.total || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                          </td>
                          <td className="py-4 px-6 max-w-xs">
                            <div className="font-semibold text-xs text-[#10241A]">
                              {ref.referring_individual || ref.attending_doctor || 'Not Available'}
                            </div>
                            <div className="text-[11px] text-[#64748B] truncate mt-0.5">
                              {ref.referring_signature_title || ref.doctor_signature_title || 'Attending Physician'}
                            </div>
                          </td>
                          <td className="py-4 px-6 text-center whitespace-nowrap" onClick={(e) => e.stopPropagation()}>
                            <div className="flex items-center justify-center gap-2">
                              <Link
                                href={`/patients/${encodeURIComponent(ref.patient_id)}?tab=referral`}
                                className="px-3 py-1.5 rounded-lg border border-[#D5E2D9] bg-white hover:bg-[#FAFBF8] text-[#10241A] font-semibold text-xs transition inline-flex items-center gap-1.5 shadow-2xs no-underline cursor-pointer"
                                title="Open Patient Dossier and inspect referral details"
                              >
                                <i className="fa-solid fa-folder-open text-xs text-[#0B6B3A]" />
                                <span>View Details</span>
                              </Link>

                              <button
                                type="button"
                                onClick={() => {
                                  setApprovalModalReferral(ref);
                                  setApprovalConfirmed(false);
                                }}
                                className="px-3.5 py-1.5 rounded-lg bg-[#0B6B3A] hover:bg-[#064826] text-white font-semibold text-xs transition inline-flex items-center gap-1.5 shadow-xs cursor-pointer"
                                title="Approve referral and generate Charity Case Number"
                              >
                                <i className="fa-solid fa-check text-xs" />
                                <span>Approve</span>
                              </button>
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )
          ) : activeTab === 'approved_cases' ? (
            /* TAB: MSW-APPROVED CHARITY CASES */
            filteredApprovedCases.length === 0 ? (
              <div className="py-16 text-center">
                <div className="w-14 h-14 rounded-full bg-emerald-50 text-[#0B6B3A] border border-emerald-200 flex items-center justify-center mx-auto mb-3 text-2xl">
                  <i className="fa-solid fa-circle-check" />
                </div>
                <h4 className="text-base font-bold text-[#10241A] mb-1">No MSW-Approved Cases Found</h4>
                <p className="text-xs text-[#64748B] max-w-sm mx-auto mb-4">
                  Approved referrals with official Charity Case Numbers will appear here for assessment.
                </p>
                <button
                  type="button"
                  onClick={() => setSearchQuery('')}
                  className="px-4 py-2 rounded-xl bg-[#E8F5EC] text-[#0B6B3A] text-xs font-bold hover:bg-[#D5E6DC] transition cursor-pointer"
                >
                  Clear Search
                </button>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs sm:text-sm text-[#24352B]">
                  <thead className="bg-[#FAFBF8] text-[#5A7466] text-xs uppercase tracking-wider border-b border-[#EEF2EF]">
                    <tr>
                      <th className="py-3.5 px-6 font-semibold">Charity Case #</th>
                      <th className="py-3.5 px-6 font-semibold">Patient Name</th>
                      <th className="py-3.5 px-6 font-semibold">Patient ID</th>
                      <th className="py-3.5 px-6 font-semibold">Referral #</th>
                      <th className="py-3.5 px-6 font-semibold">Diagnosis / Procedure</th>
                      <th className="py-3.5 px-6 font-semibold">Medical Quotation</th>
                      <th className="py-3.5 px-6 font-semibold">Endorsing Physician</th>
                      <th className="py-3.5 px-6 font-semibold">MSW Approval Date</th>
                      <th className="py-3.5 px-6 font-semibold">Assessment Status</th>
                      <th className="py-3.5 px-6 font-semibold text-center">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#EEF2EF]">
                    {paginatedApprovedCases.map((ref) => {
                      const asmt =
                        assessmentsList.find((a: any) => a.referral_id && a.referral_id === ref.id) ||
                        assessmentsList.find((a: any) => !a.referral_id && a.patient_id === ref.patient_id);
                      const asmtId = asmt?.assessment_id || asmt?.id || '';
                      const rawStatus = asmt
                        ? String(asmt.workflow_status || asmt.status || 'DRAFT').toUpperCase()
                        : 'NOT STARTED';
                      const asmtStatus = rawStatus;
                      const isTerminalOrReview =
                        rawStatus === 'APPROVED' ||
                        rawStatus === 'SUBMITTED' ||
                        rawStatus === 'PENDING_APPROVAL' ||
                        rawStatus === 'COMPLETED';
                      const isEditableDraft = Boolean(asmt) && !isTerminalOrReview;
                      return (
                        <tr
                          key={ref.id}
                          className="hover:bg-[#FAFBF8] transition cursor-pointer group"
                          onClick={() => router.push(`/patients/${encodeURIComponent(ref.patient_id)}?tab=assessment`)}
                        >
                          <td className="py-4 px-6 whitespace-nowrap">
                            <span className="font-mono font-bold text-[#0B6B3A] px-2.5 py-1 rounded-md bg-[#E8F5EC] border border-[#A7F3D0] text-[11px] inline-flex items-center gap-1.5">
                              <i className="fa-solid fa-certificate text-[10px] text-emerald-700" />
                              <span>{ref.charity_case_no || ref.patient_id}</span>
                            </span>
                          </td>
                          <td className="py-4 px-6 font-bold text-[#10241A] whitespace-nowrap">
                            {ref.patient_name}
                          </td>
                          <td className="py-4 px-6 font-mono text-xs text-[#64748B] whitespace-nowrap">
                            {ref.patient_id}
                          </td>
                          <td className="py-4 px-6 font-mono text-xs text-[#0B6B3A] whitespace-nowrap">
                            {ref.id}
                          </td>
                          <td className="py-4 px-6 max-w-xs">
                            <div className="font-semibold text-xs text-[#10241A] truncate">{ref.diagnosis}</div>
                            <div className="text-[11px] text-[#0B6B3A] font-medium truncate mt-0.5">{ref.procedure}</div>
                          </td>
                          <td className="py-4 px-6 whitespace-nowrap font-mono font-bold text-[#0B6B3A]">
                            ₱{Number(ref.total || 0).toLocaleString('en-US', { minimumFractionDigits: 2 })}
                          </td>
                          <td className="py-4 px-6 text-xs text-[#334155] whitespace-nowrap">
                            {ref.referring_individual || ref.attending_doctor || 'Dr. J. E. Garcia, MD'}
                          </td>
                          <td className="py-4 px-6 whitespace-nowrap text-xs text-[#64748B]">
                            {ref.approved_at ? ref.approved_at.slice(0, 10) : (ref.created_at || '').slice(0, 10) || '2026-11-23'}
                          </td>
                          <td className="py-4 px-6 whitespace-nowrap">
                            <span
                              className={`px-2.5 py-1 rounded-full text-[10px] font-extrabold uppercase tracking-wider inline-flex items-center gap-1 ${
                                asmtStatus === 'APPROVED'
                                  ? 'bg-emerald-100 text-emerald-800 border border-emerald-300'
                                  : asmtStatus === 'SUBMITTED' || asmtStatus === 'PENDING_APPROVAL'
                                  ? 'bg-blue-100 text-blue-800 border border-blue-300'
                                  : asmtStatus === 'DRAFT' || asmtStatus === 'ASSESSMENT_IN_PROGRESS'
                                  ? 'bg-amber-100 text-amber-800 border border-amber-300'
                                  : 'bg-slate-100 text-slate-700 border border-slate-300'
                              }`}
                            >
                              <span>{asmtStatus}</span>
                            </span>
                          </td>
                          <td className="py-4 px-6 text-center whitespace-nowrap" onClick={(e) => e.stopPropagation()}>
                            <div className="flex items-center justify-center gap-2">
                              {isEditableDraft ? (
                                <Link
                                  href={`/assessment?patient_id=${encodeURIComponent(ref.patient_id)}&referral_id=${encodeURIComponent(ref.id)}${asmtId ? `&assessment_id=${encodeURIComponent(asmtId)}` : ''}`}
                                  className="px-3.5 py-1.5 rounded-lg bg-[#0B6B3A] hover:bg-[#064826] text-white font-semibold text-xs transition inline-flex items-center gap-1.5 shadow-2xs no-underline cursor-pointer"
                                  title="Resume previously saved assessment draft"
                                >
                                  <i className="fa-solid fa-pen-to-square text-xs" />
                                  <span>Resume Assessment</span>
                                </Link>
                              ) : isTerminalOrReview ? (
                                <Link
                                  href={`/patients/${encodeURIComponent(ref.patient_id)}?tab=assessment`}
                                  className="px-3.5 py-1.5 rounded-lg bg-[#0B6B3A] hover:bg-[#064826] text-white font-semibold text-xs transition inline-flex items-center gap-1.5 shadow-2xs no-underline cursor-pointer"
                                  title="View submitted or approved assessment"
                                >
                                  <i className="fa-solid fa-folder-open text-xs" />
                                  <span>View Assessment</span>
                                </Link>
                              ) : (
                                <Link
                                  href={`/assessment?patient_id=${encodeURIComponent(ref.patient_id)}&referral_id=${encodeURIComponent(ref.id)}`}
                                  className="px-3.5 py-1.5 rounded-lg bg-[#0B6B3A] hover:bg-[#064826] text-white font-semibold text-xs transition inline-flex items-center gap-1.5 shadow-2xs no-underline cursor-pointer"
                                  title="Start new MSW assessment for this approved charity case"
                                >
                                  <i className="fa-solid fa-play text-xs" />
                                  <span>Start Assessment</span>
                                </Link>
                              )}
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )
          ) : (
            /* TAB: CHARITY PATIENTS MASTERLIST */
            filteredPatients.length === 0 ? (
              <div className="py-16 text-center">
                <div className="w-14 h-14 rounded-full bg-[#E8F5EC] text-[#0B6B3A] flex items-center justify-center mx-auto mb-3 text-2xl">
                  <i className="fa-solid fa-folder-open" />
                </div>
                <h4 className="text-base font-bold text-[#10241A] mb-1">No Charity Patients Found</h4>
                <p className="text-xs text-[#64748B] max-w-sm mx-auto mb-4">
                  No charity patient records match your current filter parameters or tab selection.
                </p>
                <button
                  type="button"
                  onClick={() => {
                    setSearchQuery('');
                    setSexFilter('All');
                    setStatusFilter('All');
                  }}
                  className="px-4 py-2 rounded-xl bg-[#E8F5EC] text-[#0B6B3A] text-xs font-bold hover:bg-[#D5E6DC] transition cursor-pointer"
                >
                  Clear Filters
                </button>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs sm:text-sm text-[#24352B]">
                  <thead className="bg-[#FAFBF8] text-[#5A7466] text-xs uppercase tracking-wider border-b border-[#EEF2EF]">
                    <tr>
                      <th className="py-3.5 px-6 font-semibold">{activeTab === 'charity' ? 'Charity No. (MSW)' : 'Patient ID'}</th>
                      <th className="py-3.5 px-6 font-semibold">Patient Name</th>
                      <th className="py-3.5 px-6 font-semibold">Contact Number</th>
                      <th className="py-3.5 px-6 font-semibold">Age / Sex</th>
                      <th className="py-3.5 px-6 font-semibold">Residence</th>
                      <th className="py-3.5 px-6 font-semibold">Diagnosis</th>
                      <th className="py-3.5 px-6 font-semibold">Status</th>
                      <th className="py-3.5 px-6 font-semibold text-center">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#EEF2EF]">
                    {paginatedPatients.map((p) => (
                      <tr key={p.id || p.patient_id} className="hover:bg-[#FAFBF8] transition">
                        <td className="py-4 px-6 font-mono font-bold text-[#10241A] whitespace-nowrap">
                          {activeTab === 'charity' ? (p.charity_case_no || p.patient_id) : p.patient_id}
                        </td>
                        <td className="py-4 px-6 font-medium text-[#10241A] whitespace-nowrap">
                          <div className="font-bold text-[#10241A]">
                            {p.first_name} {p.last_name}
                          </div>
                          <div className="text-[11px] text-[#64748B] font-mono">{p.patient_id}</div>
                        </td>
                        <td className="py-4 px-6 font-mono text-xs text-[#10241A] whitespace-nowrap">
                          {p.contact || 'No phone recorded'}
                        </td>
                        <td className="py-4 px-6 text-[#5A7466] whitespace-nowrap">
                          {p.age ?? '—'} yrs &bull; {p.sex}
                        </td>
                        <td className="py-4 px-6 text-[#10241A] whitespace-nowrap">
                          <div className="text-xs font-medium">{p.residence_city || 'Metro Manila'}</div>
                          <div className="text-[10.5px] text-[#64748B]">{p.residence_region || 'NCR'}</div>
                        </td>
                        <td className="py-4 px-6 text-[#10241A] max-w-xs truncate">
                          {p.diagnosis || 'Cataract / Refractive Error'}
                        </td>
                        <td className="py-4 px-6 whitespace-nowrap">
                          <div className="flex flex-col gap-1 items-start">
                            <span
                              className={`px-2.5 py-1 rounded-full text-[10px] font-bold border uppercase tracking-wider inline-flex items-center gap-1 ${
                                p.status === 'APPROVED'
                                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                                  : p.status === 'DISAPPROVED/PROMISSORY' ||
                                    p.status?.includes('PROMISSORY') ||
                                    p.status?.includes('DISAPPROVED')
                                  ? 'bg-rose-50 text-rose-700 border-rose-200'
                                  : 'bg-amber-50 text-amber-800 border-amber-200'
                              }`}
                            >
                              {p.status === 'APPROVED' && <i className="fa-solid fa-circle-check text-[9px] text-emerald-600" />}
                              {(p.status === 'DISAPPROVED/PROMISSORY' ||
                                p.status?.includes('PROMISSORY') ||
                                p.status?.includes('DISAPPROVED')) && (
                                <i className="fa-solid fa-file-signature text-[9px] text-rose-600" />
                              )}
                              {p.status === 'PENDING' && <i className="fa-solid fa-clock text-[9px] text-amber-600" />}
                              <span>{p.status || 'PENDING'}</span>
                            </span>

                            {/* Informational badges for Disapproved or Promissory assistance history */}
                            {p.disapproved_badge && (
                              <span
                                className="px-2 py-0.5 rounded text-[9.5px] font-bold bg-rose-50 text-rose-700 border border-rose-200 inline-flex items-center gap-1"
                                title="Previous assistance request was disapproved. Informational only."
                              >
                                <i className="fa-solid fa-ban text-[8px] text-rose-600" />
                                <span>{p.disapproved_badge}</span>
                              </span>
                            )}
                            {p.promissory_badge && (
                              <span
                                className="px-2 py-0.5 rounded text-[9.5px] font-bold bg-purple-50 text-purple-700 border border-purple-200 inline-flex items-center gap-1"
                                title="Previous promissory arrangement on record. Informational only."
                              >
                                <i className="fa-solid fa-file-signature text-[8px] text-purple-600" />
                                <span>{p.promissory_badge}</span>
                              </span>
                            )}
                          </div>
                        </td>
                        <td className="py-4 px-6 text-center whitespace-nowrap">
                          <Link
                            href={`/patients/${encodeURIComponent(p.patient_id)}?tab=${
                              activeTab === 'pending' || activeTab === 'promissory' ? 'assessment' : 'profile'
                            }`}
                            data-testid={`view-details-${p.patient_id}`}
                            className="px-3.5 py-1.5 rounded-lg bg-[#0B6B3A] hover:bg-[#064826] text-white font-semibold text-xs transition inline-flex items-center gap-1.5 shadow-2xs cursor-pointer"
                            title={`View Complete Patient Dossier for ${p.first_name} ${p.last_name}`}
                          >
                            <i className="fa-solid fa-folder-open text-[10px]" />
                            <span>View Details</span>
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )
          )}

          {/* Pagination Footer */}
          <div className="px-6 py-4 bg-[#FAFBF8] border-t border-[#EEF2EF] flex items-center justify-between text-xs text-[#5A7466]">
            <div>
              Showing {currentItemsCount > 0 ? (currentPage - 1) * pageSize + 1 : 0} to{' '}
              {Math.min(currentPage * pageSize, currentItemsCount)} of {currentItemsCount} records
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={currentPage <= 1}
                onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                className="px-3 py-1.5 rounded-lg border border-[#D5E2D9] bg-white disabled:opacity-40 disabled:cursor-not-allowed hover:bg-[#FAFBF8] transition"
              >
                Previous
              </button>
              <span className="font-semibold text-[#10241A]">
                Page {currentPage} of {totalPages}
              </span>
              <button
                type="button"
                disabled={currentPage >= totalPages}
                onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                className="px-3 py-1.5 rounded-lg border border-[#D5E2D9] bg-white disabled:opacity-40 disabled:cursor-not-allowed hover:bg-[#FAFBF8] transition"
              >
                Next
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* MSW APPROVAL CONFIRMATION MODAL */}
      {approvalModalReferral && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-4 backdrop-blur-xs">
          <div className="bg-white rounded-2xl border border-[#D5E2D9] max-w-xl w-full flex flex-col overflow-hidden shadow-2xl animate-in fade-in duration-200">
            {/* Modal Header */}
            <div className="px-6 py-4 bg-[#F8FBF9] border-b border-[#D5E2D9] flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-emerald-100 text-[#0B6B3A] flex items-center justify-center text-lg">
                  <i className="fa-solid fa-file-signature" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-[#10241A]">
                    Approve Medical Assistance Referral?
                  </h3>
                  <div className="text-[11px] text-[#5A7466]">
                    Permanent ID: <span className="font-mono font-bold text-[#0B6B3A]">{approvalModalReferral.patient_id}</span>
                  </div>
                </div>
              </div>
              <button
                type="button"
                onClick={() => {
                  setApprovalModalReferral(null);
                  setApprovalConfirmed(false);
                }}
                disabled={isApproving}
                className="w-8 h-8 rounded-lg bg-white border border-[#D5E2D9] text-[#64748B] hover:text-[#10241A] flex items-center justify-center cursor-pointer transition"
              >
                <i className="fa-solid fa-xmark text-sm" />
              </button>
            </div>

            {/* Modal Body */}
            <div className="p-6 space-y-4 max-h-[75vh] overflow-y-auto">
              {/* Caution Guidance Note */}
              <div className="p-3.5 bg-amber-50 rounded-xl border border-amber-200 text-xs text-amber-900 leading-relaxed">
                <div className="flex items-start gap-2.5">
                  <i className="fa-solid fa-triangle-exclamation text-amber-600 mt-0.5 text-sm shrink-0" />
                  <div>
                    Before approving this referral, please confirm that you have reviewed the patient's demographic information, clinical diagnosis, proposed procedure, medical quotation, supporting documents, and endorsing physician details. Once approved, this referral will be registered as an MSW-approved charity case and will proceed to the charity assessment process.
                  </div>
                </div>
              </div>

              {/* Review Summary Card */}
              <div className="bg-[#FAFBF8] rounded-xl border border-[#EEF2EF] p-4 space-y-3">
                <div className="text-xs font-bold text-[#5A7466] uppercase tracking-wider border-b border-[#EEF2EF] pb-2">
                  Referral Review Summary
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                  <div>
                    <span className="text-[#64748B] block text-[11px]">Patient Name:</span>
                    <span className="font-bold text-[#10241A]">{approvalModalReferral.patient_name}</span>
                  </div>
                  <div>
                    <span className="text-[#64748B] block text-[11px]">Patient ID:</span>
                    <span className="font-mono font-bold text-[#0B6B3A]">{approvalModalReferral.patient_id}</span>
                  </div>
                  <div>
                    <span className="text-[#64748B] block text-[11px]">Referral Number:</span>
                    <span className="font-mono font-bold text-[#10241A]">{approvalModalReferral.referral_no || approvalModalReferral.id}</span>
                  </div>
                  <div>
                    <span className="text-[#64748B] block text-[11px]">Assistance History / Order:</span>
                    {approvalModalReferral.assistance_history?.is_repeat_assistance ? (
                      <span className="inline-flex items-center gap-1 font-bold text-amber-800 text-[11px]">
                        <i className="fa-solid fa-clock-rotate-left text-amber-600" />
                        {(approvalModalReferral.assistance_history.total_previous_requests || 1) + 1}th/nd/rd Assistance &bull; {approvalModalReferral.assistance_history.badge_label}
                      </span>
                    ) : approvalModalReferral.assistance_history?.is_first_assistance !== false ? (
                      <span className="inline-flex items-center gap-1 font-bold text-emerald-800 text-[11px]">
                        <i className="fa-solid fa-star text-emerald-600" />
                        1st Assistance (FIRST ASSISTANCE)
                      </span>
                    ) : (
                      <span className="font-semibold text-slate-600 text-[11px]">1st Assistance</span>
                    )}
                  </div>
                  <div>
                    <span className="text-[#64748B] block text-[11px]">Charity Case No.:</span>
                    <span className="font-mono font-bold text-[#0B6B3A] text-xs">
                      {approvalModalReferral.charity_case_no || 'Auto-assigned upon approval'}
                    </span>
                  </div>
                  <div className="sm:col-span-2">
                    <span className="text-[#64748B] block text-[11px]">Diagnosis:</span>
                    <span className="font-semibold text-[#10241A]">{approvalModalReferral.diagnosis}</span>
                  </div>
                  <div className="sm:col-span-2">
                    <span className="text-[#64748B] block text-[11px]">Surgical Procedure:</span>
                    <span className="font-semibold text-[#0B6B3A]">{approvalModalReferral.procedure}</span>
                  </div>
                  <div>
                    <span className="text-[#64748B] block text-[11px]">Medical Quotation Total:</span>
                    <span className="font-mono font-bold text-[#0B6B3A] text-sm">
                      ₱{Number(approvalModalReferral.total || 0).toLocaleString('en-US', { minimumFractionDigits: 2 })}
                    </span>
                  </div>
                  <div>
                    <span className="text-[#64748B] block text-[11px]">Endorsing Physician:</span>
                    <span className="font-semibold text-[#10241A]">
                      {approvalModalReferral.referring_individual || approvalModalReferral.attending_doctor || 'Dr. Roberto Reyes, MD'}
                    </span>
                  </div>
                </div>
              </div>

              {/* Required Checkbox */}
              <div className="pt-2">
                <label className="flex items-start gap-3 p-3 rounded-xl border border-[#D5E2D9] bg-white hover:bg-emerald-50/50 transition cursor-pointer select-none">
                  <input
                    type="checkbox"
                    checked={approvalConfirmed}
                    onChange={(e) => setApprovalConfirmed(e.target.checked)}
                    disabled={isApproving}
                    className="mt-0.5 h-4 w-4 rounded text-[#0B6B3A] focus:ring-[#0B6B3A] border-gray-300 cursor-pointer"
                  />
                  <span className="text-xs font-semibold text-[#10241A] leading-relaxed">
                    I confirm that I have reviewed the referral details and supporting information.
                  </span>
                </label>
              </div>
            </div>

            {/* Modal Footer */}
            <div className="px-6 py-4 bg-[#F8FBF9] border-t border-[#D5E2D9] flex items-center justify-end gap-3">
              <button
                type="button"
                onClick={() => {
                  setApprovalModalReferral(null);
                  setApprovalConfirmed(false);
                }}
                disabled={isApproving}
                className="px-4 py-2.5 rounded-xl border border-[#D5E2D9] bg-white hover:bg-[#FAFBF8] text-xs font-bold text-[#64748B] hover:text-[#10241A] transition cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleConfirmApproval}
                disabled={!approvalConfirmed || isApproving}
                className="px-5 py-2.5 rounded-xl bg-[#0B6B3A] hover:bg-[#064826] disabled:opacity-50 disabled:cursor-not-allowed text-white text-xs font-bold transition flex items-center gap-2 shadow-xs cursor-pointer"
              >
                {isApproving ? (
                  <>
                    <i className="fa-solid fa-circle-notch fa-spin text-xs" />
                    <span>Approving &amp; Generating Case No...</span>
                  </>
                ) : (
                  <>
                    <i className="fa-solid fa-check text-xs" />
                    <span>Confirm Approval</span>
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}

export default MSWPatientsContent;
