import React, { useEffect, useState, useCallback } from 'react';
import { toast } from 'react-toastify';
import { startIngestion, getIngestionStatus, retryIngestion, cancelIngestion, listBots, listDocuments, deleteDocument } from '../api/ragService';
import { confirmDeleteDocument, confirmCancelJob } from '../utils/swal';
import { socket } from '../sockets/socket';
import IngestionJobCard from '../components/IngestionJobCard';
import DocumentList from '../components/DocumentList';
import DocumentInsightsModal from '../components/DocumentInsightsModal';
import ReprocessModal from '../components/ReprocessModal';
import './UploadPage.css';

const COMPUTE_MODES = {
  fast: {
    label: 'Fast',
    description: 'Quick processing, basic indexing',
    time: '~2-5 min',
    produces: ['Index', 'Doc summary'],
  },
  balanced: {
    label: 'Balanced',
    description: 'Medium depth, section summaries + topics',
    time: '~5-10 min',
    produces: ['Index', 'Doc summary', 'Section summaries', 'Topics'],
  },
  deep: {
    label: 'Deep',
    description: 'Full analysis, all artifacts',
    time: '~10-20 min',
    produces: ['Index', 'Doc summary', 'Section summaries', 'Keypoints', 'Topics', 'Outline'],
  },
};

function UploadPage() {
  const [file, setFile] = useState(null);
  const [botId, setBotId] = useState('');
  const [computeMode, setComputeMode] = useState('balanced');  // Better RAG: summaries + topics for auto-prompt
  const [bots, setBots] = useState([]);
  const [activeJobs, setActiveJobs] = useState({});
  const [documents, setDocuments] = useState([]);
  const [docsLoading, setDocsLoading] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [insightsDoc, setInsightsDoc] = useState(null);
  const [reprocessDoc, setReprocessDoc] = useState(null);

  useEffect(() => {
    listBots().then(setBots).catch(() => {
      setBots([]);
      toast.error('Failed to load bots');
    });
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
      toast.error('Failed to load documents');
    } finally {
      setDocsLoading(false);
    }
  }, [botId]);

  useEffect(() => {
    fetchDocuments();
  }, [fetchDocuments]);

  useEffect(() => {
    const handler = (payload) => {
      const jobId = payload.jobId || payload.payload?.jobId;
      if (!jobId) return;

      setActiveJobs((prev) => {
        const updated = { ...prev };
        if (!updated[jobId]) {
          updated[jobId] = {
            jobId,
            status: payload.status || 'running',
            currentStage: payload.currentStage || 'extract',
            stageProgress: payload.stageProgress || {},
            computeMode: payload.computeMode || 'fast',
            filename: payload.filename || file?.name || 'Processing...',
            createdAt: new Date().toISOString(),
          };
        } else {
          updated[jobId] = {
            ...updated[jobId],
            status: payload.status || updated[jobId].status,
            currentStage: payload.currentStage || updated[jobId].currentStage,
            stageProgress: payload.stageProgress || updated[jobId].stageProgress,
          };
        }

        if (payload.status === 'completed') {
          toast.success(`Job ${jobId.slice(0, 8)} completed successfully`);
          fetchDocuments();
          setTimeout(() => {
            setActiveJobs((prev) => {
              const next = { ...prev };
              delete next[jobId];
              return next;
            });
          }, 5000);
        } else if (payload.status === 'failed') {
          toast.error(`Job ${jobId.slice(0, 8)} failed: ${payload.message || 'Unknown error'}`);
        }

        return updated;
      });
    };

    socket.on('ingest_progress', handler);
    socket.on('vectorize_progress', handler);
    return () => {
      socket.off('ingest_progress', handler);
      socket.off('vectorize_progress', handler);
    };
  }, [file, fetchDocuments]);

  const onSubmit = async (e) => {
    e.preventDefault();
    if (!file || !botId) {
      toast.warning('Please select both a bot and a file');
      return;
    }

    try {
      const { jobId, documentId } = await startIngestion(file, botId, computeMode);
      toast.info(`Ingestion started (job ${jobId.slice(0, 8)})`);
      setActiveJobs((prev) => ({
        ...prev,
        [jobId]: {
          jobId,
          status: 'queued',
          currentStage: 'extract',
          stageProgress: {},
          computeMode,
          filename: file.name,
          createdAt: new Date().toISOString(),
        },
      }));
      const pollStatus = async () => {
        try {
          const status = await getIngestionStatus(jobId);
          setActiveJobs((prev) => ({
            ...prev,
            [jobId]: { ...prev[jobId], ...status },
          }));
        } catch {}
      };
      const interval = setInterval(pollStatus, 2000);
      setTimeout(() => clearInterval(interval), 300000);
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to start ingestion');
    }
  };

  const handleRetry = async (jobId) => {
    try {
      await retryIngestion(jobId);
      toast.info(`Retrying job ${jobId.slice(0, 8)}`);
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to retry');
    }
  };

  const handleCancel = async (jobId) => {
    const job = activeJobs[jobId];
    const ok = await confirmCancelJob(job?.filename);
    if (!ok) return;
    try {
      await cancelIngestion(jobId);
      toast.info(`Canceling job ${jobId.slice(0, 8)}`);
      setActiveJobs((prev) => {
        const next = { ...prev };
        next[jobId] = { ...next[jobId], status: 'canceled' };
        return next;
      });
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to cancel');
    }
  };

  const handleDelete = async (doc) => {
    const ok = await confirmDeleteDocument(doc.name);
    if (!ok) return;
    setDeletingId(doc.id);
    try {
      await deleteDocument(doc.id);
      fetchDocuments();
      toast.success(`Deleted ${doc.name}`);
    } catch (err) {
      toast.error(err.response?.data?.error || 'Failed to delete document');
    } finally {
      setDeletingId(null);
    }
  };

  const activeJobsList = Object.values(activeJobs).filter((j) => j.status !== 'completed' && j.status !== 'canceled');

  return (
    <div className="page upload-page">
      <section className="panel">
        <p className="pill">Ingestion Studio</p>
        <h2>Upload and process documents</h2>
        <p className="muted">Select compute mode, upload a file, and watch the pipeline process it in real-time.</p>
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
            <label className="label">Compute mode</label>
            <div className="compute-mode-selector">
              {Object.entries(COMPUTE_MODES).map(([key, mode]) => (
                <label key={key} className={`compute-mode-option ${computeMode === key ? 'active' : ''}`}>
                  <input
                    type="radio"
                    name="computeMode"
                    value={key}
                    checked={computeMode === key}
                    onChange={(e) => setComputeMode(e.target.value)}
                  />
                  <div>
                    <strong>{mode.label}</strong>
                    <small>{mode.description}</small>
                    <small className="time">{mode.time}</small>
                    <div className="produces">
                      <small>Produces: {mode.produces.join(', ')}</small>
                    </div>
                  </div>
                </label>
              ))}
            </div>
          </div>

          <div className="field">
            <label className="label">Upload PDF, Markdown, text, CSV, or JSON</label>
            <input className="input" type="file" onChange={(e) => setFile(e.target.files?.[0])} />
            {file && <p className="muted">Selected: {file.name}</p>}
          </div>

          <button className="btn" type="submit" disabled={!file || !botId}>
            Start ingestion
          </button>
        </form>
        <div className="status-column">
          {activeJobsList.length > 0 && (
            <div className="panel">
              <h3>Active jobs</h3>
              {activeJobsList.map((job) => (
                <IngestionJobCard
                  key={job.jobId}
                  job={job}
                  onRetry={handleRetry}
                  onCancel={handleCancel}
                />
              ))}
            </div>
          )}
          <div className="panel">
            <h3>Documents</h3>
            {docsLoading ? (
              <p className="muted">Loading...</p>
            ) : (
              <DocumentList
                documents={documents}
                onDelete={handleDelete}
                deletingId={deletingId}
                onViewInsights={(doc) => setInsightsDoc(doc)}
                onReprocess={(doc) => setReprocessDoc(doc)}
              />
            )}
          </div>
        </div>
      </div>
      <DocumentInsightsModal
        document={insightsDoc}
        isOpen={!!insightsDoc}
        onClose={() => setInsightsDoc(null)}
      />
      <ReprocessModal
        document={reprocessDoc}
        isOpen={!!reprocessDoc}
        onClose={() => setReprocessDoc(null)}
        onReprocessStarted={(result) => {
          if (result?.jobId) {
            setActiveJobs((prev) => ({
              ...prev,
              [result.jobId]: {
                jobId: result.jobId,
                status: 'queued',
                currentStage: 'extract',
                stageProgress: {},
                computeMode: result.computeMode,
                filename: reprocessDoc?.name || 'Reprocessing...',
                createdAt: new Date().toISOString(),
              },
            }));
            const pollStatus = async () => {
              try {
                const status = await getIngestionStatus(result.jobId);
                setActiveJobs((prev) => ({
                  ...prev,
                  [result.jobId]: { ...prev[result.jobId], ...status },
                }));
              } catch {}
            };
            const interval = setInterval(pollStatus, 2000);
            setTimeout(() => clearInterval(interval), 300000);
          }
          fetchDocuments();
        }}
      />
    </div>
  );
}

export default UploadPage;
