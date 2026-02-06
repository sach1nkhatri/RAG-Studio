import React from 'react';
import './ProgressPanel.css';

const statusLabels = {
  vectorizing_started: 'Vectorizing started',
  chunking: 'Chunking',
  embedding_progress: 'Embedding...',
  faiss_building: 'Building FAISS index',
  bot_ready: 'Bot ready!',
  failed: 'Failed',
  document_pending: 'Document record created',
};

function ProgressPanel({ events }) {
  const last = events[events.length - 1];
  const percent = (() => {
    if (!last) return 0;
    if (last.status === 'embedding_progress') {
      const { current = 0, total = 1 } = last.payload || {};
      return Math.round((current / total) * 100);
    }
    const order = [
      'vectorizing_started',
      'chunking',
      'embedding_progress',
      'faiss_building',
      'bot_ready',
    ];
    const idx = order.indexOf(last.status);
    return Math.max(10, Math.round(((idx + 1) / order.length) * 100));
  })();

  return (
    <div className="progress-panel">
      <div className="progress-header">
        <p className="pill">Processing pipeline</p>
      </div>
      <div className="bar">
        <div className="fill" style={{ width: `${percent}%` }} />
      </div>
      <div className="progress-feed">
        {events.map((evt, idx) => (
          <div key={idx} className="progress-item">
            <span className="dot" />
            <div>
              <p>{statusLabels[evt.status] || evt.status}</p>
              {evt.payload?.current && (
                <small className="muted">
                  {evt.payload.current}/{evt.payload.total}
                </small>
              )}
            </div>
          </div>
        ))}
        {!events.length && <p className="muted">Awaiting upload...</p>}
      </div>
    </div>
  );
}

export default ProgressPanel;
