import React from 'react';
import './DocumentList.css';

function DocumentList({ documents, onDelete, deletingId, onViewInsights, onReprocess }) {
  if (!documents.length) {
    return <p className="muted">No documents uploaded yet.</p>;
  }

  const hasArtifact = (doc, key) => {
    return doc.meta?.[key] || doc.meta?.[`${key}Path`];
  };

  return (
    <div className="document-list">
      {documents.map((doc) => {
        const hasSummary = hasArtifact(doc, 'summaryPath') || hasArtifact(doc, 'docSummary');
        const hasTopics = hasArtifact(doc, 'topicsPath') || hasArtifact(doc, 'topics');
        const hasOutline = hasArtifact(doc, 'outlinePath') || hasArtifact(doc, 'outline');
        const computeMode = doc.meta?.computeMode || 'fast';
        const lastUpdated = doc.updatedAt ? new Date(doc.updatedAt).toLocaleDateString() : '';

        return (
          <div key={doc.id} className={`document-card status-${doc.status}`}>
            <div className="doc-main">
              <h4>{doc.name}</h4>
              <p className="muted">
                {doc.chunks || 0} chunks · {doc.status}
                {computeMode && ` · ${computeMode}`}
                {lastUpdated && ` · ${lastUpdated}`}
                {doc.error && ` · ${doc.error}`}
              </p>
              {(hasSummary || hasTopics || hasOutline) && (
                <div className="artifacts-badges">
                  {hasSummary && <span className="badge">Summary</span>}
                  {hasTopics && <span className="badge">Topics</span>}
                  {hasOutline && <span className="badge">Outline</span>}
                </div>
              )}
            </div>
            <div className="doc-actions">
              {hasSummary && onViewInsights && (
                <button className="btn ghost small" onClick={() => onViewInsights(doc)}>
                  Insights
                </button>
              )}
              {onReprocess && doc.status === 'ready' && (
                <button className="btn ghost small" onClick={() => onReprocess(doc)}>
                  Reprocess
                </button>
              )}
              <button
                className="btn ghost small danger"
                disabled={deletingId === doc.id}
                onClick={() => onDelete(doc)}
              >
                {deletingId === doc.id ? 'Deleting…' : 'Delete'}
              </button>
            </div>
          </div>
        );
      })}
    </div>
  );
}

export default DocumentList;

