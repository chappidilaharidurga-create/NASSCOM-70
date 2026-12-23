import React, { useState } from 'react';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { extractErrorMessage, profileApi } from '@/services/api';
import type { LanguageOption } from '@/types/api';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';

export const ProfilePage: React.FC = () => {
  const { user, setUser } = useAuth();
  const { showToast } = useToast();

  const [fullName, setFullName] = useState(user?.full_name || '');
  const [organization, setOrganization] = useState(user?.organization || '');
  const [preferredLanguage, setPreferredLanguage] = useState<LanguageOption>(
    (user?.preferred_language as LanguageOption) || 'auto'
  );
  const [savingProfile, setSavingProfile] = useState(false);

  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [savingPassword, setSavingPassword] = useState(false);

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingProfile(true);
    try {
      const updated = await profileApi.update({
        full_name: fullName,
        organization,
        preferred_language: preferredLanguage,
      });
      setUser(updated);
      showToast('Profile updated.', 'success');
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not update profile.'), 'error');
    } finally {
      setSavingProfile(false);
    }
  };

  const changePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingPassword(true);
    try {
      await profileApi.changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      setCurrentPassword('');
      setNewPassword('');
      showToast('Password updated successfully.', 'success');
    } catch (err) {
      showToast(extractErrorMessage(err, 'Could not update password.'), 'error');
    } finally {
      setSavingPassword(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <Card>
        <h2 className="text-base font-semibold text-ink">Account Profile</h2>
        <p className="mt-1 font-mono text-xs text-muted">
          Role: {user?.role.toUpperCase()} · Created:{' '}
          {user?.created_at ? new Date(user.created_at).toLocaleDateString() : '—'}
        </p>

        <form onSubmit={saveProfile} className="mt-5 space-y-4">
          <div>
            <label className="mb-1 block text-xs text-muted">Email</label>
            <input
              type="email"
              value={user?.email || ''}
              disabled
              className="w-full rounded-xl border border-charcoal bg-void/60 px-3.5 py-2 text-sm text-muted"
            />
          </div>
          <div>
            <label htmlFor="pf-name" className="mb-1 block text-xs text-muted">Full Name</label>
            <input
              id="pf-name"
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2 text-sm text-ink focus:border-neon focus:outline-none"
            />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="pf-org" className="mb-1 block text-xs text-muted">Organization</label>
              <input
                id="pf-org"
                type="text"
                value={organization}
                onChange={(e) => setOrganization(e.target.value)}
                className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2 text-sm text-ink focus:border-neon focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="pf-lang" className="mb-1 block text-xs text-muted">Preferred Language</label>
              <select
                id="pf-lang"
                value={preferredLanguage}
                onChange={(e) => setPreferredLanguage(e.target.value as LanguageOption)}
                className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2 text-sm text-ink focus:border-neon focus:outline-none"
              >
                <option value="auto">Auto-detect</option>
                <option value="en">English</option>
                <option value="te">Telugu</option>
                <option value="hi">Hindi</option>
              </select>
            </div>
          </div>
          <Button type="submit" loading={savingProfile}>Save Profile</Button>
        </form>
      </Card>

      <Card>
        <h2 className="text-base font-semibold text-ink">Security — Change Password</h2>
        <form onSubmit={changePassword} className="mt-4 space-y-4">
          <div>
            <label htmlFor="cur-pw" className="mb-1 block text-xs text-muted">Current Password</label>
            <input
              id="cur-pw"
              type="password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2 text-sm text-ink focus:border-neon focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="new-pw" className="mb-1 block text-xs text-muted">New Password (min 8 chars)</label>
            <input
              id="new-pw"
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="w-full rounded-xl border border-charcoal bg-elevated px-3.5 py-2 text-sm text-ink focus:border-neon focus:outline-none"
            />
          </div>
          <Button type="submit" variant="secondary" loading={savingPassword}>
            Update Password
          </Button>
        </form>
      </Card>

      <Card className="text-xs text-muted">
        <strong className="text-ink">Data Retention & Deletion:</strong> Uploaded files are stored
        outside the public web root with randomized UUID filenames. Deleting an analysis record from
        your History permanently deletes its database metadata and removes the associated media file
        from disk.
      </Card>
    </div>
  );
};
