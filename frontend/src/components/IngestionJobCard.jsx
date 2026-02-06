import React from 'react';
import './IngestionJobCard.css';

const STAGE_ICONS = {
  extract: '📄',
  clean: '🧹',
  chunk: '✂️',
  embed: '🔢',
  index: '🗂️',
  summarize: '📝',
  document_guide: '📋',
  topics: '🏷️',
  finalize: '✅',
};

const STAGE_LABELS = {
  extract: 'Extract',
  clean: 'Clean',
  chunk: 'Chunk',
  embed: 'Embed',
  index: 'Index',
  summarize: 'Summarize',
  document_guide: 'Document guide',
  topics: 'Topics',
  finalize: 'Finalize',
};

function IngestionJobCard({ job, onRetry, onCancel }) {
  if (!job) return null;

  const { status, currentStage, stageProgress = {}, computeMode, filename, createdAt } = job;
  const stages = ['extract', 'clean', 'chunk', 'embed', 'index', 'summarize', 'document_guide', 'topics', 'finalize'];
  const stageEntries = Object.entries(stageProgress || {});
  const completedStages = stageEntries.filter(([_, s]) => s?.status === 'completed').length;
  const totalStages = stages.length;
  const percent = Math.round((completedStages / totalStages) * 100);

  const getStageStatus = (stageName) => {
    const prog = stageProgress[stageName];
    if (!prog) return 'pending';
    if (prog.status === 'completed') return 'completed';
    if (prog.status === 'failed') return 'failed';
    if (currentStage === stageName && status === 'running') return 'active';
    return 'pending';
  };

  const formatTime = (dateStr) => {
    if (!dateStr) return '';
    const d = new Date(dateStr);
    return d.toLocaleTimeString();
  };

  return (
    <div className={`ingestion-job-card ${status}`}>
      <div className="job-header">
        <div>
          <h4>{filename || 'Processing...'}</h4>
          <p className="muted">
            {computeMode} mode · {status} · {formatTime(createdAt)}
          </p>
        </div>
        <div className="job-actions">
          {status === 'failed' && (
            <button className="btn ghost small" onClick={() => onRetry(job.jobId)}>
              Retry
            </button>
          )}
          {(status === 'running' || status === 'queued') && (
            <button className="btn ghost small danger" onClick={() => onCancel(job.jobId)}>
              Cancel
            </button>
          )}
        </div>
      </div>
      <div className="progress-bar">
        <div className="progress-fill" style={{ width: `${percent}%` }} />
      </div>
      <div className="stages-list">
        {stages.map((stage) => {
          const stageStatus = getStageStatus(stage);
          return (
            <div key={stage} className={`stage-item ${stageStatus}`}>
              <span className="stage-icon">{STAGE_ICONS[stage] || '○'}</span>
              <div>
                <p>{STAGE_LABELS[stage] || stage}</p>
                {stageProgress[stage]?.error && (
                  <small className="error">{stageProgress[stage].error}</small>
                )}
                {stageStatus === 'active' && stageProgress[stage]?.message && (
                  <small>{stageProgress[stage].message}</small>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default IngestionJobCard;
