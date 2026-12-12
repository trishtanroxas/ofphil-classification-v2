'use client';
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { DashboardLayout } from '@/components/DashboardLayout';
import { toast } from 'sonner';
import PasswordStrengthMeter from '@/components/PasswordStrengthMeter';
import { NumericInput } from '@/components/ui/NumericInput';
import { fetchApi } from '@/lib/api';

const STAFF_ROLES = {
  admin: 'Administrator',
  msw: 'Medical Social Worker',
  nurse: 'Intake Nurse',
} as const;

interface StaffUser {
  id: string;
  name: string;
  username: string;
  email: string;
  role: keyof typeof STAFF_ROLES;
  status: 'Active' | 'Suspended';
  department: string;
  contactNumber: string;
  builtIn: boolean;
}

export default function AdminRoleManagementPage() {
  const [staffList, setStaffList] = useState<StaffUser[]>([]);
  const [loadState, setLoadState] = useState<'loading' | 'ready' | 'error'>('loading');
  const [isSaving, setIsSaving] = useState(false);
  const saving = useRef(false);
  const [editingStaff, setEditingStaff] = useState<StaffUser | null>(null);
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);

  const [newName, setNewName] = useState('');
  const [newUsername, setNewUsername] = useState('');
  const [newEmail, setNewEmail] = useState('');
  const [newRole, setNewRole] = useState<StaffUser['role']>('nurse');
  const [newDepartment, setNewDepartment] = useState('Patient Admissions');
  const [newLicenseNo, setNewLicenseNo] = useState('');
  const [newContactNumber, setNewContactNumber] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const loadStaff = useCallback(async () => {
    setLoadState('loading');
    try {
      setStaffList(await fetchApi('/admin/staff'));
      setLoadState('ready');
    } catch {
      setLoadState('error');
    }
  }, []);

  useEffect(() => {
    void loadStaff();
  }, [loadStaff]);

  const handleGenerateStaffPassword = () => {
    const bytes = window.crypto.getRandomValues(new Uint8Array(16));
    const password = Array.from(bytes, (byte) => byte.toString(16).padStart(2, '0')).join('');
    setNewPassword(password);
    setConfirmPassword(password);
    toast.success('Generated staff password');
  };

  const saveStaff = async (endpoint: string, options: RequestInit, onSaved: (staff: StaffUser) => void) => {
    if (saving.current) return;
    saving.current = true;
    setIsSaving(true);
    try {
      const staff: StaffUser = await fetchApi(endpoint, options);
      onSaved(staff);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Unable to save the staff account.');
    } finally {
      saving.current = false;
      setIsSaving(false);
    }
  };

  const handleSaveStaffChanges = (event: React.FormEvent) => {
    event.preventDefault();
    if (!editingStaff) return;
    const { id, name, email, role, status, department } = editingStaff;
    void saveStaff(`/admin/staff/${id}`, {
      method: 'PUT',
      body: JSON.stringify({ name, email, role, status, department }),
    }, (staff) => {
      setStaffList((previous) => previous.map((entry) => entry.id === staff.id ? staff : entry));
      setEditingStaff(null);
      toast.success(`Access updated for ${staff.name}.`);
    });
  };

  const closeAddModal = () => {
    setIsAddModalOpen(false);
    setNewPassword('');
    setConfirmPassword('');
    setShowPassword(false);
    setShowConfirmPassword(false);
  };

  const handleCreateStaff = (event: React.FormEvent) => {
    event.preventDefault();
    if (newPassword !== confirmPassword) {
      toast.error('Passwords do not match.');
      return;
    }

    void saveStaff('/admin/staff', {
      method: 'POST',
      body: JSON.stringify({
        name: newName.trim(),
        username: newUsername.trim().replace(/^@/, ''),
        email: newEmail.trim(),
        role: newRole,
        department: newDepartment.trim(),
        contactNumber: newContactNumber.trim(),
        licenseNo: newLicenseNo.trim(),
        password: newPassword,
      }),
    }, (staff) => {
      setStaffList((previous) => [...previous, staff]);
      closeAddModal();
      setNewName('');
      setNewUsername('');
      setNewEmail('');
      setNewRole('nurse');
      setNewDepartment('Patient Admissions');
      setNewLicenseNo('');
      setNewContactNumber('');
      const login = staff.role === 'msw' ? 'MSW Login' : 'Admin / Staff Login';
      toast.success(`Created @${staff.username}. Use ${login} to sign in.`);
    });
  };

  return (
    <DashboardLayout
      title="Staff Roles & Access Governance"
      subtitle="Ophthalmological Foundation of the Philippines — Patient Intake & Evaluation"
    >
      <div className="w-full pb-12 space-y-5 text-xs font-sans">
        {/* Top Control Bar matching screenshot */}
        <div className="bg-white border border-[#D5E2D9] rounded-2xl p-4 sm:p-5 shadow-xs flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-full bg-[#E8F5EC] text-[#0B6B3A] flex items-center justify-center text-sm border border-[#A7F3D0]">
              <i className="fa-solid fa-user-shield" />
            </div>
            <div>
              <h2 className="font-['Outfit'] text-base font-bold text-[#10241A] flex items-center gap-2.5 m-0">
                <span>Staff Roles &amp; Permissions</span>
                <span className="text-[11px] text-[#0B6B3A] bg-[#E8F5EC] border border-[#A7F3D0] px-2.5 py-0.5 rounded-full font-bold">
                  {loadState === 'ready' ? `${staffList.filter((s) => s.status === 'Active').length} Active Staff Accounts` : 'Staff Accounts'}
                </span>
              </h2>
              <p className="text-[11.5px] text-[#5A7466] m-0 mt-0.5">
                Role-based access governance for medical caseworkers, triage nurses, and foundation administration.
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => setIsAddModalOpen(true)}
            disabled={loadState !== 'ready' || isSaving}
            className="px-4 py-2 rounded-xl bg-[#0B6B3A] hover:bg-[#064826] text-white font-semibold flex items-center gap-2 transition cursor-pointer shadow-xs border-0 text-xs"
          >
            <i className="fa-solid fa-user-plus text-xs" />
            <span>Add Staff User</span>
          </button>
        </div>

        {loadState === 'loading' && <p role="status">Loading staff accounts?</p>}
        {loadState === 'error' && (
          <p role="alert">
            Staff accounts could not be loaded.{' '}
            <button type="button" onClick={loadStaff} className="underline">Retry</button>
          </p>
        )}
        {/* Staff Table matching screenshot */}
        <div className="bg-white border border-[#D5E2D9] rounded-2xl shadow-xs overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#FAFBF8] text-[#5A7466] uppercase text-[10.5px] border-b border-[#EEF2EF] tracking-wider">
                <tr>
                  <th className="py-3.5 px-6 font-bold">Staff Name</th>
                  <th className="py-3.5 px-6 font-bold">Username</th>
                  <th className="py-3.5 px-6 font-bold">System Role</th>
                  <th className="py-3.5 px-6 font-bold">Account Status</th>
                  <th className="py-3.5 px-6 font-bold text-center">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EEF2EF]">
                {staffList.map((staff) => (
                  <tr key={staff.id} className="hover:bg-[#FAFBF8] transition">
                    {/* Staff Name & Email */}
                    <td className="py-4 px-6 font-semibold text-[#10241A]">
                      <div className="font-bold text-[13px] text-[#10241A]">{staff.name}</div>
                      <div className="text-[11px] text-[#64748B] font-normal flex items-center gap-2 flex-wrap">
                        <span>{staff.email}</span>
                        {staff.contactNumber && (
                          <span className="text-[#0B6B3A] font-mono font-medium flex items-center gap-1">
                            <i className="fa-solid fa-phone text-[9px]" />
                            <span>{staff.contactNumber}</span>
                          </span>
                        )}
                      </div>
                    </td>

                    {/* Username */}
                    <td className="py-4 px-6 font-mono text-[#5A7466] text-xs">
                      @{staff.username}
                    </td>

                    {/* System Role */}
                    <td className="py-4 px-6">
                      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg text-[11px] font-bold bg-[#E8F5EC] text-[#0B6B3A] border border-[#A7F3D0]/60">
                        <i
                          className={`fa-solid text-[10px] ${
                            staff.role === 'admin'
                              ? 'fa-shield-halved'
                              : staff.role === 'msw'
                              ? 'fa-user-doctor'
                              : 'fa-user-nurse'
                          }`}
                        />
                        <span>{STAFF_ROLES[staff.role]}</span>
                      </span>
                    </td>

                    {/* Account status */}
                    <td className="py-4 px-6">
                      <span
                        className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10.5px] font-bold border ${
                          staff.status === 'Active'
                            ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                            : 'bg-red-50 text-red-700 border-red-200'
                        }`}
                      >
                        <span
                          className={`w-1.5 h-1.5 rounded-full ${
                            staff.status === 'Active' ? 'bg-emerald-600' : 'bg-red-600'
                          }`}
                        />
                        <span>{staff.status}</span>
                      </span>
                    </td>

                    {/* Action Button */}
                    <td className="py-4 px-6 text-center">
                      {staff.builtIn ? <span className="text-[#64748B]">Built-in account</span> : <button
                        type="button"
                        disabled={isSaving}
                        onClick={() => setEditingStaff(staff)}
                        className="px-3.5 py-1.5 rounded-lg border border-[#D5E2D9] hover:bg-[#FAFBF8] text-[#10241A] font-semibold text-xs transition cursor-pointer hover:border-[#0B6B3A] shadow-2xs"
                      >
                        Edit Access
                      </button>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* ========================================================
          EDIT ACCESS MODAL
         ======================================================== */}
      {editingStaff && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-xs">
          <div className="bg-white rounded-2xl max-w-lg w-full border border-[#D5E2D9] shadow-2xl p-6 text-xs font-sans animate-in fade-in zoom-in-95 duration-150">
            <div className="flex items-center justify-between pb-3.5 border-b border-[#EEF2EF] mb-4">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-full bg-[#E8F5EC] text-[#0B6B3A] flex items-center justify-center text-sm font-bold">
                  <i className="fa-solid fa-user-gear" />
                </div>
                <div>
                  <h3 className="font-['Outfit'] text-base font-bold text-[#10241A] m-0">
                    Edit Staff Access
                  </h3>
                  <div className="text-[11px] text-[#64748B]">
                    {editingStaff.name} (@{editingStaff.username})
                  </div>
                </div>
              </div>

              <button
                type="button"
                onClick={() => setEditingStaff(null)}
                  disabled={isSaving}
                className="w-7 h-7 rounded-lg hover:bg-slate-100 text-[#64748B] flex items-center justify-center cursor-pointer border-0 bg-transparent text-sm"
              >
                <i className="fa-solid fa-xmark" />
              </button>
            </div>

            <form onSubmit={handleSaveStaffChanges} className="space-y-4">
              {/* Full Name & Role */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                <div>
                  <label className="block text-[11px] font-bold text-[#334155] mb-1">
                    Staff Name
                  </label>
                  <input
                    type="text"
                    value={editingStaff.name}
                    onChange={(e) => setEditingStaff({ ...editingStaff, name: e.target.value })}
                    className="w-full h-9 px-3 border border-[#D5E2D9] rounded-lg text-xs bg-white text-[#10241A] focus:outline-none focus:border-[#0B6B3A]"
                    required
                  />
                </div>

                <div>
                  <label className="block text-[11px] font-bold text-[#334155] mb-1">
                    System Role
                  </label>
                  <select
                    value={editingStaff.role}
                    onChange={(e) =>
                      setEditingStaff({ ...editingStaff, role: e.target.value as StaffUser['role'] })
                    }
                    className="w-full h-9 px-2.5 border border-[#D5E2D9] rounded-lg text-xs bg-white text-[#10241A] focus:outline-none focus:border-[#0B6B3A]"
                  >
                    <option value="admin">Administrator</option>
                    <option value="msw">Medical Social Worker</option>
                    <option value="nurse">Intake Nurse</option>
                  </select>
                </div>
              </div>

              {/* Email & Status */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                <div>
                  <label className="block text-[11px] font-bold text-[#334155] mb-1">
                    Institutional Email
                  </label>
                  <input
                    type="email"
                    value={editingStaff.email}
                    onChange={(e) => setEditingStaff({ ...editingStaff, email: e.target.value })}
                    className="w-full h-9 px-3 border border-[#D5E2D9] rounded-lg text-xs bg-white text-[#10241A] focus:outline-none focus:border-[#0B6B3A]"
                    required
                  />
                </div>

                <div>
                  <label className="block text-[11px] font-bold text-[#334155] mb-1">
                    Account Status
                  </label>
                  <select
                    value={editingStaff.status}
                    onChange={(e) =>
                      setEditingStaff({ ...editingStaff, status: e.target.value as StaffUser['status'] })
                    }
                    className="w-full h-9 px-2.5 border border-[#D5E2D9] rounded-lg text-xs bg-white text-[#10241A] focus:outline-none focus:border-[#0B6B3A]"
                  >
                    <option value="Active">Active (Granted Access)</option>
                    <option value="Suspended">Suspended (Access Revoked)</option>
                  </select>
                </div>
              </div>

              {/* Department */}
              <div>
                <label className="block text-[11px] font-bold text-[#334155] mb-1">
                  Assigned Clinic Department
                </label>
                <input
                  type="text"
                  value={editingStaff.department}
                  onChange={(e) => setEditingStaff({ ...editingStaff, department: e.target.value })}
                  className="w-full h-9 px-3 border border-[#D5E2D9] rounded-lg text-xs bg-white text-[#10241A] focus:outline-none focus:border-[#0B6B3A]"
                />
              </div>

              <p className="text-[#64748B]">Access follows the assigned system role.</p>

              <div className="pt-3 flex items-center justify-end gap-2 border-t border-[#EEF2EF]">
                <button
                  type="button"
                  onClick={() => setEditingStaff(null)}
                  disabled={isSaving}
                  className="px-4 py-2 rounded-lg border border-[#D5E2D9] text-[#64748B] font-semibold hover:bg-slate-50 cursor-pointer bg-transparent"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSaving}
                  className="px-5 py-2 rounded-lg bg-[#0B6B3A] hover:bg-[#064826] text-white font-bold cursor-pointer border-0 shadow-xs flex items-center gap-1.5"
                >
                  <i className="fa-solid fa-floppy-disk text-xs" />
                  <span>Save Access</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ========================================================
          ADD STAFF USER MODAL
         ======================================================== */}
      {isAddModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-xs">
          <div className="bg-white rounded-2xl max-w-lg w-full border border-[#D5E2D9] shadow-2xl p-6 text-xs font-sans animate-in fade-in zoom-in-95 duration-150">
            <div className="flex items-center justify-between pb-3.5 border-b border-[#EEF2EF] mb-4">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-full bg-[#E8F5EC] text-[#0B6B3A] flex items-center justify-center text-sm font-bold">
                  <i className="fa-solid fa-user-plus" />
                </div>
                <div>
                  <h3 className="font-['Outfit'] text-base font-bold text-[#10241A] m-0">
                    Add Authorized Staff User
                  </h3>
                  <div className="text-[11px] text-[#64748B]">
                    Provision clinical access for administrators, social workers, and intake nurses
                  </div>
                </div>
              </div>

              <button
                type="button"
                onClick={closeAddModal}
                  disabled={isSaving}
                className="w-7 h-7 rounded-lg hover:bg-slate-100 text-[#64748B] flex items-center justify-center cursor-pointer border-0 bg-transparent text-sm"
              >
                <i className="fa-solid fa-xmark" />
              </button>
            </div>

            <form onSubmit={handleCreateStaff} className="space-y-4">
              {/* Full Name & Username */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                <div>
                  <label className="block text-[11px] font-bold text-[#334155] mb-1">
                    Staff Full Name <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="text"
                    placeholder="e.g. Nurse Elena Cruz"
                    value={newName}
                    onChange={(e) => setNewName(e.target.value)}
                    className="w-full h-9 px-3 border border-[#D5E2D9] rounded-lg text-xs bg-white text-[#10241A] focus:outline-none focus:border-[#0B6B3A]"
                    required
                  />
                </div>

                <div>
                  <label className="block text-[11px] font-bold text-[#334155] mb-1">
                    Staff Username <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="text"
                    placeholder="e.g. nurse_elena"
                    value={newUsername}
                    onChange={(e) => setNewUsername(e.target.value)}
                    className="w-full h-9 px-3 border border-[#D5E2D9] rounded-lg text-xs bg-white text-[#10241A] focus:outline-none focus:border-[#0B6B3A]"
                    required
                  />
                </div>
              </div>

              {/* Email & System Role */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                <div>
                  <label className="block text-[11px] font-bold text-[#334155] mb-1">
                    Institutional Email <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="email"
                    placeholder="elena.cruz@ofphil.org.ph"
                    value={newEmail}
                    onChange={(e) => setNewEmail(e.target.value)}
                    className="w-full h-9 px-3 border border-[#D5E2D9] rounded-lg text-xs bg-white text-[#10241A] focus:outline-none focus:border-[#0B6B3A]"
                    required
                  />
                </div>

                <div>
                  <label className="block text-[11px] font-bold text-[#334155] mb-1">
                    Assigned Role <span className="text-red-500">*</span>
                  </label>
                  <select
                    value={newRole}
                    onChange={(e) => setNewRole(e.target.value as StaffUser['role'])}
                    className="w-full h-9 px-2.5 border border-[#D5E2D9] rounded-lg text-xs bg-white text-[#10241A] focus:outline-none focus:border-[#0B6B3A]"
                  >
                    <option value="nurse">Intake Nurse</option>
                    <option value="msw">Medical Social Worker</option>
                    <option value="admin">Administrator</option>
                  </select>
                </div>
              </div>

              {/* Department & License */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                <div>
                  <label className="block text-[11px] font-bold text-[#334155] mb-1">
                    Clinic Department
                  </label>
                  <input
                    type="text"
                    placeholder="e.g. Triage & Admissions"
                    value={newDepartment}
                    onChange={(e) => setNewDepartment(e.target.value)}
                    className="w-full h-9 px-3 border border-[#D5E2D9] rounded-lg text-xs bg-white text-[#10241A] focus:outline-none focus:border-[#0B6B3A]"
                  />
                </div>

                <div>
                  <label className="block text-[11px] font-bold text-[#334155] mb-1">
                    PRC License No. (Optional)
                  </label>
                  <input
                    type="text"
                    placeholder="e.g. PRC-RN-012938"
                    value={newLicenseNo}
                    onChange={(e) => setNewLicenseNo(e.target.value)}
                    className="w-full h-9 px-3 border border-[#D5E2D9] rounded-lg text-xs bg-white text-[#10241A] focus:outline-none focus:border-[#0B6B3A]"
                  />
                </div>
              </div>

              {/* Mobile Phone Number */}
              <div>
                <label className="block text-[11px] font-bold text-[#334155] mb-1">
                  Mobile Phone Number <span className="text-red-500">*</span>
                </label>
                <div className="relative">
                  <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-gray-400">
                    <i className="fa-solid fa-phone text-xs" />
                  </div>
                  <NumericInput
                    mode="integer"
                    maxDigits={11}
                    placeholder="09178881678"
                    value={newContactNumber}
                    onValueChange={(v) => setNewContactNumber(v)}
                    className="w-full pl-9 pr-3 h-9 border border-[#D5E2D9] rounded-lg text-xs bg-white text-[#10241A] focus:outline-none focus:border-[#0B6B3A]"
                    required
                  />
                </div>
              </div>

              {/* Staff Password & Password Strength Meter */}
              <div className="p-3 bg-[#FAFBF8] border border-[#D5E2D9] rounded-xl space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-bold text-[#10241A] flex items-center gap-1.5">
                    <i className="fa-solid fa-key text-[#0B6B3A]" />
                    <span>Account Credentials & Password Security</span>
                  </span>
                  <button
                    type="button"
                    onClick={handleGenerateStaffPassword}
                    className="text-[10.5px] font-semibold text-[#0B6B3A] hover:underline cursor-pointer bg-transparent border-0 flex items-center gap-1"
                  >
                    <i className="fa-solid fa-wand-magic-sparkles text-[9px]" />
                    <span>Auto-Generate Password</span>
                  </button>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                  <div>
                    <label className="block text-[10.5px] font-bold text-[#334155] mb-1">
                      Staff Password <span className="text-red-500">*</span>
                    </label>
                    <div className="relative">
                      <input
                        type={showPassword ? 'text' : 'password'}
                        placeholder="Minimum 8 characters"
                        minLength={8}
                        maxLength={128}
                        autoComplete="new-password"
                        value={newPassword}
                        onChange={(e) => setNewPassword(e.target.value)}
                        className="w-full h-9 pl-3 pr-8 border border-[#D5E2D9] rounded-lg text-xs bg-white text-[#10241A] focus:outline-none focus:border-[#0B6B3A]"
                        required
                      />
                      <button
                        type="button"
                        onClick={() => setShowPassword(!showPassword)}
                        className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[#8F9E96] hover:text-[#10241A] text-xs bg-transparent border-none cursor-pointer"
                      >
                        <i className={`fa-regular ${showPassword ? 'fa-eye-slash' : 'fa-eye'}`} />
                      </button>
                    </div>
                  </div>

                  <div>
                    <label className="block text-[10.5px] font-bold text-[#334155] mb-1">
                      Confirm Password <span className="text-red-500">*</span>
                    </label>
                    <div className="relative">
                      <input
                        type={showConfirmPassword ? 'text' : 'password'}
                        placeholder="Repeat password"
                        autoComplete="new-password"
                        value={confirmPassword}
                        onChange={(e) => setConfirmPassword(e.target.value)}
                        className="w-full h-9 pl-3 pr-8 border border-[#D5E2D9] rounded-lg text-xs bg-white text-[#10241A] focus:outline-none focus:border-[#0B6B3A]"
                        required
                      />
                      <button
                        type="button"
                        onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                        className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[#8F9E96] hover:text-[#10241A] text-xs bg-transparent border-none cursor-pointer"
                      >
                        <i className={`fa-regular ${showConfirmPassword ? 'fa-eye-slash' : 'fa-eye'}`} />
                      </button>
                    </div>
                  </div>
                </div>

                {/* Password Strength Meter */}
                <PasswordStrengthMeter password={newPassword} showChecks={true} />
              </div>

              {/* Modal Actions */}
              <div className="pt-3 flex items-center justify-end gap-2 border-t border-[#EEF2EF]">
                <button
                  type="button"
                  onClick={closeAddModal}
                  disabled={isSaving}
                  className="px-4 py-2 rounded-lg border border-[#D5E2D9] text-[#64748B] font-semibold hover:bg-slate-50 cursor-pointer bg-transparent"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSaving}
                  className="px-5 py-2 rounded-lg bg-[#0B6B3A] hover:bg-[#064826] text-white font-bold cursor-pointer border-0 shadow-xs flex items-center gap-1.5"
                >
                  <i className="fa-solid fa-user-check text-xs" />
                  <span>{isSaving ? 'Saving?' : 'Create Staff Account'}</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
