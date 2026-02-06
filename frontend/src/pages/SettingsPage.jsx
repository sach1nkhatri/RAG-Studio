import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { toast } from 'react-toastify';
import ConfirmDialog from '../components/ConfirmDialog';
import { deleteDocument, listBots, deleteBot } from '../api/ragService';
import './SettingsPage.css';

function SettingsPage() {
  const { user, updateUser } = useAuth();
  const [theme, setTheme] = useState(user?.theme || 'light');
  const [showDeleteDoc, setShowDeleteDoc] = useState(false);
  const [showDeleteBot, setShowDeleteBot] = useState(false);
  const [showDangerZone, setShowDangerZone] = useState(false);
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [selectedBot, setSelectedBot] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [bots, setBots] = useState([]);

  useEffect(() => {
    if (user?.theme) {
      setTheme(user.theme);
      document.body.setAttribute('data-theme', user.theme);
    }
  }, [user]);

  useEffect(() => {
    // Load documents and bots for deletion
    // This would need to be implemented based on your API
  }, []);

  const handleThemeChange = async (newTheme) => {
    setTheme(newTheme);
    document.body.setAttribute('data-theme', newTheme);
    try {
      await updateUser({ theme: newTheme });
      toast.success('Theme updated');
    } catch (err) {
      toast.error('Failed to update theme');
      setTheme(user?.theme || 'light');
    }
  };

  const handleDeleteDocument = async () => {
    if (!selectedDoc) return;
    try {
      await deleteDocument(selectedDoc.id);
      toast.success('Document deleted');
      setDocuments(documents.filter(d => d.id !== selectedDoc.id));
      setShowDeleteDoc(false);
      setSelectedDoc(null);
    } catch (err) {
      toast.error('Failed to delete document');
    }
  };

  const handleDeleteBot = async () => {
    if (!selectedBot) return;
    try {
      await deleteBot(selectedBot.id);
      toast.success('Bot deleted');
      setBots(bots.filter(b => b.id !== selectedBot.id));
      setShowDeleteBot(false);
      setSelectedBot(null);
    } catch (err) {
      toast.error('Failed to delete bot');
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
          <p className="muted">Irreversible actions</p>

          <div className="danger-actions">
            <div className="danger-item">
              <div>
                <h3>Delete all documents</h3>
                <p>Remove all uploaded documents and their vectorized data</p>
              </div>
              <button
                className="btn danger"
                onClick={() => setShowDangerZone(true)}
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
                onClick={() => {
                  if (bots.length > 0) {
                    setSelectedBot(bots[0]);
                    setShowDeleteBot(true);
                  }
                }}
              >
                Delete all
              </button>
            </div>
          </div>
        </section>
      </div>

      <ConfirmDialog
        open={showDeleteDoc}
        title="Delete document"
        message={`Are you sure you want to delete "${selectedDoc?.name}"? This action cannot be undone.`}
        confirmText="Delete"
        cancelText="Cancel"
        variant="danger"
        onConfirm={handleDeleteDocument}
        onCancel={() => {
          setShowDeleteDoc(false);
          setSelectedDoc(null);
        }}
      />

      <ConfirmDialog
        open={showDeleteBot}
        title="Delete bot"
        message={`Are you sure you want to delete "${selectedBot?.botName}"? All associated documents and data will be removed.`}
        confirmText="Delete"
        cancelText="Cancel"
        variant="danger"
        onConfirm={handleDeleteBot}
        onCancel={() => {
          setShowDeleteBot(false);
          setSelectedBot(null);
        }}
      />

      <ConfirmDialog
        open={showDangerZone}
        title="Delete all documents"
        message="This will permanently delete all uploaded documents and their vectorized data. This action cannot be undone."
        confirmText="Delete all"
        cancelText="Cancel"
        variant="danger"
        onConfirm={async () => {
          // Implement bulk delete
          toast.info('Bulk delete not yet implemented');
          setShowDangerZone(false);
        }}
        onCancel={() => setShowDangerZone(false)}
      />
    </div>
  );
}

export default SettingsPage;

