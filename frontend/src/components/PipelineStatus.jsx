import React, { useMemo } from 'react';
import './PipelineStatus.css';

const STAGES = [
  { key: 'lm_studio_check', label: 'Check LM Studio' },
  { key: 'document', label: 'Register document' },
  { key: 'extract', label: 'Extract text' },
  { key: 'clean', label: 'Clean text' },
  { key: 'chunk', label: 'Chunk content' },
  { key: 'embed', label: 'Generate embeddings' },
  { key: 'index', label: 'Build FAISS index' },
  { key: 'summarize', label: 'Summarize' },
  { key: 'document_guide', label: 'Document guide' },
  { key: 'topics', label: 'Topics' },
  { key: 'finalize', label: 'Finalize' },
  { key: 'bot_ready', label: 'Bot ready' },
];

// Map backend stage names to frontend stage keys
const STAGE_MAP = {
  'lm_studio_check': 'lm_studio_check',
  'document': 'document',
  'extract': 'extract',
  'clean': 'clean',
  'chunk': 'chunk',
  'embed': 'embed',
  'index': 'index',
  'summarize': 'summarize',
  'document_guide': 'document_guide',
  'topics': 'topics',
  'finalize': 'finalize',
  'bot_ready': 'bot_ready',
};

// Legacy event status mapping for backward compatibility
const EVENT_MAP = {
  checking_dependencies: { stage: 'lm_studio_check', state: 'active' },
  dependencies_ok: { stage: 'lm_studio_check', state: 'done' },
  document_pending: { stage: 'document', state: 'done' },
  vectorizing_started: { stage: 'extract', state: 'active' },
  chunking: { stage: 'chunk', state: 'active' },
  embedding_progress: { stage: 'embed', state: 'active' },
  faiss_building: { stage: 'index', state: 'active' },
  bot_ready: { stage: 'bot_ready', state: 'done' },
};

function PipelineStatus({ events }) {
  const { stages, failure } = useMemo(() => {
    const stageState = STAGES.reduce((acc, stage) => {
      acc[stage.key] = { status: 'pending', meta: null };
      return acc;
    }, {});

    let failureMessage = null;

    events.forEach((evt) => {
      if (evt.status === 'failed') {
        failureMessage = evt.message || evt.payload?.message || 'Pipeline failed';
        return;
      }

      // New format: use currentStage from event
      let stageKey = null;
      let stageStatus = 'pending';
      
      if (evt.currentStage) {
        // New format: currentStage indicates which stage
        stageKey = STAGE_MAP[evt.currentStage] || evt.currentStage;
        // Check status - prioritize evt.status, fallback to payload.status
        const status = evt.status || evt.payload?.status || 'pending';
        if (status === 'completed' || status === 'done') {
          stageStatus = 'done';
        } else if (status === 'running' || status === 'active') {
          stageStatus = 'active';
        } else if (status === 'failed') {
          stageStatus = 'failed';
          failureMessage = evt.message || evt.payload?.message || `${evt.currentStage} failed`;
        }
        // If status is a legacy mapped status (like "chunking", "embedding_progress"), 
        // treat as active if we haven't set a status yet
        if (stageStatus === 'pending' && status !== 'pending' && !['completed', 'done', 'failed', 'running', 'active'].includes(status)) {
          stageStatus = 'active';
        }
      } else {
        // Legacy format: use EVENT_MAP
        const config = EVENT_MAP[evt.status];
        if (config) {
          stageKey = config.stage;
          stageStatus = config.state;
        }
      }

      if (stageKey && stageState[stageKey]) {
        const stage = stageState[stageKey];
        stage.status = stageStatus;
        
        // Update metadata
        if (evt.currentStage === 'embed' && evt.stageProgress?.embed) {
          stage.meta = evt.stageProgress.embed;
        } else if (evt.message) {
          stage.meta = { message: evt.message };
        } else if (evt.payload?.message) {
          stage.meta = { message: evt.payload.message };
        }
      }
    });

    return { stages: stageState, failure: failureMessage };
  }, [events]);

  return (
    <div className="pipeline-status panel">
      <div className="pipeline-header">
        <p className="pill">Backend pipeline</p>
        {failure ? (
          <span className="status-badge bad">{failure}</span>
        ) : (
          <span className="status-badge good">Connected</span>
        )}
      </div>
      <div className="pipeline-steps">
        {STAGES.map((stage) => {
          const info = stages[stage.key];
          const metaText = (() => {
            if (stage.key === 'embed' && info.meta) {
              if (info.meta.total) {
                return `${info.meta.current || 0}/${info.meta.total} chunks`;
              }
              if (info.meta.message) {
                return info.meta.message;
              }
            }
            if (info.meta?.message) {
              return info.meta.message;
            }
            return null;
          })();

          return (
            <div key={stage.key} className={`pipeline-step ${info.status}`}>
              <div className="indicator" aria-hidden="true" />
              <div>
                <p>{stage.label}</p>
                {metaText && <small>{metaText}</small>}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default PipelineStatus;

