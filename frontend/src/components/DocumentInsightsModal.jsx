import React, { useState, useEffect } from 'react';
import { getDocumentArtifacts } from '../api/ragService';
import { toast } from 'react-toastify';
import './DocumentInsightsModal.css';

function DocumentInsightsModal({ document, isOpen, onClose }) {
  const [loading, setLoading] = useState(false);
  const [artifacts, setArtifacts] = useState(null);
  const [activeTab, setActiveTab] = useState('summary');

  useEffect(() => {
    if (isOpen && document?.id) {
      setLoading(true);
      getDocumentArtifacts(document.id)
        .then((data) => {
          setArtifacts(data.artifacts || {});
          setActiveTab('summary');
        })
        .catch((err) => {
          toast.error('Failed to load document insights');
          console.error(err);
        })
        .finally(() => setLoading(false));
    } else {
      setArtifacts(null);
    }
  }, [isOpen, document?.id]);

  if (!isOpen) return null;

  const hasSummary = artifacts?.docSummary;
  const hasSections = artifacts?.sectionSummaries?.length > 0;
  const hasKeypoints = artifacts?.keypoints?.length > 0;
  const hasTopics = artifacts?.topics;
  const hasOutline = artifacts?.outline;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content insights-modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>Document Insights: {document?.name || 'Unknown'}</h2>
          <button className="btn ghost small" onClick={onClose}>
            ✕
          </button>
        </div>
        <div className="modal-body">
          {loading ? (
            <div className="loading">Loading insights...</div>
          ) : !artifacts ? (
            <div className="empty-state">
              <p>No insights available for this document.</p>
              <p className="muted">Reprocess with Balanced or Deep mode to generate insights.</p>
            </div>
          ) : (
            <>
              <div className="insights-tabs">
                {hasSummary && (
                  <button
                    className={`tab ${activeTab === 'summary' ? 'active' : ''}`}
                    onClick={() => setActiveTab('summary')}
                  >
                    Summary
                  </button>
                )}
                {hasSections && (
                  <button
                    className={`tab ${activeTab === 'sections' ? 'active' : ''}`}
                    onClick={() => setActiveTab('sections')}
                  >
                    Sections
                  </button>
                )}
                {hasKeypoints && (
                  <button
                    className={`tab ${activeTab === 'keypoints' ? 'active' : ''}`}
                    onClick={() => setActiveTab('keypoints')}
                  >
                    Key Points
                  </button>
                )}
                {hasTopics && (
                  <button
                    className={`tab ${activeTab === 'topics' ? 'active' : ''}`}
                    onClick={() => setActiveTab('topics')}
                  >
                    Topics
                  </button>
                )}
                {hasOutline && (
                  <button
                    className={`tab ${activeTab === 'outline' ? 'active' : ''}`}
                    onClick={() => setActiveTab('outline')}
                  >
                    Outline
                  </button>
                )}
              </div>
              <div className="insights-content">
                {activeTab === 'summary' && hasSummary && (
                  <div className="insight-section">
                    <h3>Document Summary</h3>
                    <div className="summary-text">{artifacts.docSummary}</div>
                  </div>
                )}
                {activeTab === 'sections' && hasSections && (
                  <div className="insight-section">
                    <h3>Section Summaries</h3>
                    <div className="sections-list">
                      {artifacts.sectionSummaries.map((sec, i) => (
                        <div key={i} className="section-item">
                          <h4>{sec.title || `Section ${i + 1}`}</h4>
                          <p>{sec.summary}</p>
                          {sec.chunks && (
                            <span className="muted">Chunks {sec.startChunk}-{sec.endChunk}</span>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
                {activeTab === 'keypoints' && hasKeypoints && (
                  <div className="insight-section">
                    <h3>Key Points</h3>
                    <ul className="keypoints-list">
                      {artifacts.keypoints.map((kp, i) => (
                        <li key={i}>
                          <strong>{kp.point || kp}</strong>
                          {kp.chunks && <span className="muted"> (Chunks: {kp.chunks.join(', ')})</span>}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
                {activeTab === 'topics' && hasTopics && (
                  <div className="insight-section">
                    <h3>Topics & Keywords</h3>
                    {artifacts.topics.keywords && (
                      <div className="topics-group">
                        <h4>Keywords</h4>
                        <div className="tags">
                          {artifacts.topics.keywords.map((kw, i) => (
                            <span key={i} className="tag">
                              {kw}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                    {artifacts.topics.entities && (
                      <div className="topics-group">
                        <h4>Entities</h4>
                        <div className="tags">
                          {artifacts.topics.entities.map((ent, i) => (
                            <span key={i} className="tag">
                              {ent}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                    {artifacts.topics.clusters && (
                      <div className="topics-group">
                        <h4>Topic Clusters</h4>
                        {artifacts.topics.clusters.map((cluster, i) => (
                          <div key={i} className="cluster-item">
                            <strong>Cluster {i + 1}:</strong> {cluster.topics?.join(', ') || cluster}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
                {activeTab === 'outline' && hasOutline && (
                  <div className="insight-section">
                    <h3>Document Outline</h3>
                    <div className="outline-tree">
                      {Array.isArray(artifacts.outline) ? (
                        <ul>
                          {artifacts.outline.map((item, i) => (
                            <li key={i}>
                              {typeof item === 'string' ? item : item.title || item.text}
                              {item.children && (
                                <ul>
                                  {item.children.map((child, j) => (
                                    <li key={j}>
                                      {typeof child === 'string' ? child : child.title || child.text}
                                    </li>
                                  ))}
                                </ul>
                              )}
                            </li>
                          ))}
                        </ul>
                      ) : (
                        <pre>{JSON.stringify(artifacts.outline, null, 2)}</pre>
                      )}
                    </div>
                  </div>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

export default DocumentInsightsModal;
