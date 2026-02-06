import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { toast } from 'react-toastify';
import ConfirmTypeDialog from '../../components/ConfirmTypeDialog';
import {
  deleteDocument,
  listBots,
  deleteBot,
  listDocuments,
  deleteAccount,
} from '../../api/ragService';
import '../css/SettingsPage.css';

function SettingsPage() {
  const { user, updateUser, logout } = useAuth();
  const navigate = useNavigate();
  const [theme, setTheme] = useState(user?.theme || 'light');
  const [editName, setEditName] = useState(user?.name || '');
  const [isEditingName, setIsEditingName] = useState(false);
  const [isSavingName, setIsSavingName] = useState(false);
  const [showDeleteAllDocs, setShowDeleteAllDocs] = useState(false);
  const [showDeleteAllBots, setShowDeleteAllBots] = useState(false);
  const [showDeleteAccount, setShowDeleteAccount] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [bots, setBots] = useState([]);

  useEffect(() => {
    if (user?.theme) {
      setTheme(user.theme);
    }
  }, [user]);

  useEffect(() => {
    if (user?.name) {
      setEditName(user.name);
    }
  }, [user?.name]);

  useEffect(() => {
    listBots().then(setBots).catch(() => setBots([]));
  }, []);

  const handleThemeChange = async (newTheme) => {
    setTheme(newTheme);
    try {
      await updateUser({ theme: newTheme });
      toast.success('Theme updated');
    } catch (err) {
      toast.error('Failed to update theme');
      setTheme(user?.theme || 'light');
    }
  };

  const handleSaveName = async () => {
    if (editName.trim() === (user?.name || '')) {
      setIsEditingName(false);
      return;
    }
    setIsSavingName(true);
    try {
      await updateUser({ name: editName.trim() });
      toast.success('Name updated');
      setIsEditingName(false);
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to update name');
    } finally {
      setIsSavingName(false);
    }
  };

  const handleDeleteAllDocuments = async () => {
    setIsDeleting(true);
    try {
      let totalDeleted = 0;
      for (const bot of bots) {
        const docs = await listDocuments(bot.id);
        for (const doc of docs) {
          await deleteDocument(doc.id);
          totalDeleted++;
        }
      }
      toast.success(`Deleted ${totalDeleted} document${totalDeleted !== 1 ? 's' : ''}`);
      setShowDeleteAllDocs(false);
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to delete documents');
    } finally {
      setIsDeleting(false);
    }
  };

  const handleDeleteAllBots = async () => {
    setIsDeleting(true);
    try {
      for (const bot of bots) {
        await deleteBot(bot.id);
      }
      setBots([]);
      toast.success(`Deleted ${bots.length} bot${bots.length !== 1 ? 's' : ''}`);
      setShowDeleteAllBots(false);
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to delete bots');
    } finally {
      setIsDeleting(false);
    }
  };

  const handleDeleteAccount = async () => {
    setIsDeleting(true);
    try {
      await deleteAccount();
      logout();
      navigate('/');
      toast.success('Account deleted');
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to delete account');
    } finally {
      setIsDeleting(false);
      setShowDeleteAccount(false);
    }
  };

  return (
    <div className="page settings-page">
      <div className="settings-header">
        <h1>Settings</h1>
        <p>Manage your account and preferences</p>
      </div>

      <div className="settings-sections">
        <section className="settings-section">
          <h2>Profile</h2>
          <div className="profile-preview">
            <div className="profile-field">
              <label>Email</label>
              <p className="profile-value">{user?.email || '—'}</p>
            </div>
            <div className="profile-field">
              <label>Name</label>
              {isEditingName ? (
                <div className="profile-edit-row">
                  <input
                    type="text"
                    className="input profile-input"
                    value={editName}
                    onChange={(e) => setEditName(e.target.value)}
                    placeholder="Your name"
                    autoFocus
                    onKeyDown={(e) => e.key === 'Enter' && handleSaveName()}
                  />
                  <button
                    className="btn"
                    onClick={handleSaveName}
                    disabled={isSavingName}
                  >
                    {isSavingName ? 'Saving…' : 'Save'}
                  </button>
                  <button
                    className="btn ghost"
                    onClick={() => {
                      setEditName(user?.name || '');
                      setIsEditingName(false);
                    }}
                  >
                    Cancel
                  </button>
                </div>
              ) : (
                <div className="profile-value-row">
                  <p className="profile-value">{user?.name || 'Not set'}</p>
                  <button
                    className="btn ghost small"
                    onClick={() => setIsEditingName(true)}
                  >
                    Edit
                  </button>
                </div>
              )}
            </div>
          </div>
        </section>

        <section className="settings-section">
          <h2>Appearance</h2>
          <div className="setting-item">
            <div>
              <label>Theme</label>
              <p className="muted">Choose your preferred color scheme</p>
            </div>
            <div className="theme-toggle">
              <button
                className={`theme-option ${theme === 'light' ? 'active' : ''}`}
                onClick={() => handleThemeChange('light')}
              >
                Light
              </button>
              <button
                className={`theme-option ${theme === 'dark' ? 'active' : ''}`}
                onClick={() => handleThemeChange('dark')}
              >
                Dark
              </button>
            </div>
          </div>
        </section>

        <section className="settings-section danger-zone">
          <h2>Danger Zone</h2>
          <p className="muted">Irreversible actions. Type CONFIRM to proceed.</p>

          <div className="danger-actions">
            <div className="danger-item">
              <div>
                <h3>Delete all documents</h3>
                <p>Remove all uploaded documents and their vectorized data</p>
              </div>
              <button
                className="btn danger"
                onClick={() => setShowDeleteAllDocs(true)}
                disabled={bots.length === 0}
              >
                Delete all
              </button>
            </div>

            <div className="danger-item">
              <div>
                <h3>Delete all bots</h3>
                <p>Remove all bot configurations and associated data</p>
              </div>
              <button
                className="btn danger"
                onClick={() => setShowDeleteAllBots(true)}
                disabled={bots.length === 0}
              >
                Delete all
              </button>
            </div>

            <div className="danger-item">
              <div>
                <h3>Delete account</h3>
                <p>Permanently delete your account, bots, and documents</p>
              </div>
              <button
                className="btn danger"
                onClick={() => setShowDeleteAccount(true)}
              >
                Delete account
              </button>
            </div>
          </div>
        </section>
      </div>

      <ConfirmTypeDialog
        open={showDeleteAllDocs}
        title="Delete all documents"
        message="This will permanently delete all uploaded documents and their vectorized data. This action cannot be undone."
        confirmWord="CONFIRM"
        confirmText={isDeleting ? 'Deleting…' : 'Delete all'}
        cancelText="Cancel"
        variant="danger"
        disabled={isDeleting}
        onConfirm={handleDeleteAllDocuments}
        onCancel={() => !isDeleting && setShowDeleteAllDocs(false)}
      />

      <ConfirmTypeDialog
        open={showDeleteAllBots}
        title="Delete all bots"
        message="This will permanently delete all your bots and their associated documents. This action cannot be undone."
        confirmWord="CONFIRM"
        confirmText={isDeleting ? 'Deleting…' : 'Delete all'}
        cancelText="Cancel"
        variant="danger"
        disabled={isDeleting}
        onConfirm={handleDeleteAllBots}
        onCancel={() => !isDeleting && setShowDeleteAllBots(false)}
      />

      <ConfirmTypeDialog
        open={showDeleteAccount}
        title="Delete account"
        message="This will permanently delete your account, all bots, and all documents. You will need to register again to use the app. This cannot be undone."
        confirmWord="CONFIRM"
        confirmText={isDeleting ? 'Deleting…' : 'Delete account'}
        cancelText="Cancel"
        variant="danger"
        disabled={isDeleting}
        onConfirm={handleDeleteAccount}
        onCancel={() => !isDeleting && setShowDeleteAccount(false)}
      />
    </div>
  );
}

export default SettingsPage;
