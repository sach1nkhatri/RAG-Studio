import React, { useEffect, useState, useCallback } from 'react';
import { uploadDocument, listBots, listDocuments, deleteDocument } from '../../api/ragService';
import { confirmDeleteDocument } from '../../utils/swal';
import { socket } from '../../sockets/socket';
import ProgressPanel from '../../components/ProgressPanel';
import DocumentList from '../../components/DocumentList';
import PipelineStatus from '../../components/PipelineStatus';
import '../css/UploadPage.css';

const tips = [
  'Combine related docs into one PDF to keep context together.',
  'Small files (under 5MB) process faster and finish embedding sooner.',
  'Re-uploading appends new chunks to the selected bot automatically.',
];

function UploadPage() {
  const [file, setFile] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const [botId, setBotId] = useState('');
  const [bots, setBots] = useState([]);
  const [events, setEvents] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [status, setStatus] = useState('');
  const [progress, setProgress] = useState(0);
  const [documents, setDocuments] = useState([]);
  const [docsLoading, setDocsLoading] = useState(false);
  const [deletingId, setDeletingId] = useState(null);

  useEffect(() => {
    listBots().then(setBots).catch(() => setBots([]));
  }, []);

  const fetchDocuments = useCallback(async () => {
    if (!botId) {
      setDocuments([]);
      return;
    }
    setDocsLoading(true);
    try {
      const docs = await listDocuments(botId);
      setDocuments(docs);
    } catch {
      setDocuments([]);
    } finally {
      setDocsLoading(false);
    }
  }, [botId]);

  useEffect(() => {
    fetchDocuments();
  }, [fetchDocuments]);

  useEffect(() => {
    const handler = (payload) => {
      setEvents((prev) => [...prev, payload]);
      // Check for bot_ready status (from finalize stage or bot_ready event)
      if (payload.status === 'bot_ready' || (payload.currentStage === 'bot_ready' && payload.status === 'completed')) {
        setStatus('All chunks embedded — your bot can use this document now.');
        setProgress(100);
        fetchDocuments();
      }
      if (payload.status === 'failed') {
        setStatus(payload.message || payload.payload?.message || 'Vectorization failed.');
        setProgress(0);
      }
    };
    // Listen to both ingest_progress (new format) and vectorize_progress (legacy)
    socket.on('ingest_progress', handler);
    socket.on('vectorize_progress', handler);
    return () => {
      socket.off('ingest_progress', handler);
      socket.off('vectorize_progress', handler);
    };
  }, [fetchDocuments]);

  const onSubmit = async (e) => {
    e.preventDefault();
    if (!file || !botId) {
      setStatus('Pick both a bot and a file before uploading.');
      return;
    }
    setUploading(true);
    setEvents([]);
    setStatus('Uploading file...');
    setProgress(0);
    try {
      const res = await uploadDocument(file, botId, (evt) => {
        if (!evt.total) return;
        setProgress(Math.round((evt.loaded / evt.total) * 100));
      });
      setStatus(`Upload complete. Index stored at ${res.indexPath}`);
      fetchDocuments();
    } catch (err) {
      setStatus(err.response?.data?.error || 'Upload failed.');
    } finally {
      setUploading(false);
    }
  };

  const handleFileChange = (e) => {
    const f = e.target.files?.[0];
    if (f) setFile(f);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const f = e.dataTransfer?.files?.[0];
    if (f) setFile(f);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    if (!e.currentTarget.contains(e.relatedTarget)) setIsDragging(false);
  };

  const clearFile = (e) => {
    if (e) e.preventDefault();
    setFile(null);
    const input = document.getElementById('file-upload');
    if (input) input.value = '';
  };

  const handleDelete = async (doc) => {
    const ok = await confirmDeleteDocument(doc.name);
    if (!ok) return;
    setDeletingId(doc.id);
    try {
      await deleteDocument(doc.id);
      fetchDocuments();
      setStatus(`Deleted ${doc.name}`);
    } catch (err) {
      setStatus(err.response?.data?.error || 'Failed to delete document.');
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="page upload-page">
      <section className="panel">
        <p className="pill">Add knowledge</p>
        <h2>Upload a document and watch the pipeline work</h2>
        <p className="muted">Pick a bot, drop a file, and keep the page open to see chunking, embedding, and FAISS building.</p>
      </section>
      <div className="layout">
        <form className="panel upload-card" onSubmit={onSubmit}>
          <div className="field">
            <label className="label">Which bot should learn from this file?</label>
            <select className="input" value={botId} onChange={(e) => setBotId(e.target.value)}>
              <option value="">Choose a bot...</option>
              {bots.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.botName}
                </option>
              ))}
            </select>
          </div>

          <div className="field">
            <label className="label">Upload PDF, Markdown, or text</label>
            <div
              className={`file-drop-zone ${isDragging ? 'dragging' : ''} ${file ? 'has-file' : ''}`}
              onDrop={handleDrop}
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
            >
              <input
                id="file-upload"
                type="file"
                accept=".pdf,.md,.txt,.mdx,.rst"
                onChange={handleFileChange}
                className="file-input-hidden"
              />
              <label htmlFor="file-upload" className="file-drop-label">
                {file ? (
                  <span className="file-selected">
                    <span className="file-icon">📄</span>
                    <span className="file-name">{file.name}</span>
                    <span className="file-size">({((file?.size || 0) / 1024).toFixed(1)} KB)</span>
                    <button type="button" className="file-clear" onClick={(e) => { e.stopPropagation(); clearFile(e); }} aria-label="Remove file">
                      ✕
                    </button>
                  </span>
                ) : (
                  <>
                    <span className="drop-icon">📁</span>
                    <span className="drop-text">
                      <strong>Choose a file</strong> or drag and drop here
                    </span>
                    <span className="drop-hint">PDF, Markdown, or text files</span>
                  </>
                )}
              </label>
            </div>
          </div>

          <div className="progress-indicator">
            <div className="bar">
              <div className="fill" style={{ width: `${progress}%` }} />
            </div>
            <small>{progress}%</small>
          </div>

          <button className="btn" type="submit" disabled={uploading}>
            {uploading ? 'Uploading...' : 'Start vectorization'}
          </button>
          <p className="muted">{status}</p>
        </form>
        <div className="status-column">
          <PipelineStatus events={events} />
          <div className="panel tips-card">
            <h3>Uploaded documents</h3>
            {docsLoading ? <p className="muted">Loading...</p> : (
              <DocumentList documents={documents} onDelete={handleDelete} deletingId={deletingId} />
            )}
            <h3>Upload tips</h3>
            <ul>
              {tips.map((tip) => (
                <li key={tip}>{tip}</li>
              ))}
            </ul>
            <ProgressPanel events={events} />
          </div>
        </div>
      </div>
    </div>
  );
}

export default UploadPage;
