import React, { useState } from 'react';
import { reprocessDocument } from '../api/ragService';
import { toast } from 'react-toastify';
import './ReprocessModal.css';

const COMPUTE_MODES = [
  {
    value: 'fast',
    label: 'Fast',
    description: 'Quick processing with basic summary only',
    time: '~1-2 min',
    outputs: ['Index', 'Summary'],
  },
  {
    value: 'balanced',
    label: 'Balanced',
    description: 'Moderate processing with section summaries and topics',
    time: '~3-5 min',
    outputs: ['Index', 'Summary', 'Section Summaries', 'Topics'],
  },
  {
    value: 'deep',
    label: 'Deep',
    description: 'Comprehensive processing with all insights',
    time: '~5-10 min',
    outputs: ['Index', 'Summary', 'Section Summaries', 'Key Points', 'Topics', 'Outline'],
  },
];

function ReprocessModal({ document, isOpen, onClose, onReprocessStarted }) {
  const [selectedMode, setSelectedMode] = useState('balanced');
  const [processing, setProcessing] = useState(false);

  const currentMode = document?.meta?.computeMode || 'fast';
  const availableModes = COMPUTE_MODES.filter((m) => m.value !== currentMode);

  if (!isOpen) return null;

  const handleReprocess = async () => {
    if (!document?.id) {
      toast.error('Invalid document');
      return;
    }

    setProcessing(true);
    try {
      const result = await reprocessDocument(document.id, selectedMode);
      toast.success(`Reprocessing started with ${selectedMode} mode`);
      if (onReprocessStarted) {
        onReprocessStarted(result);
      }
      onClose();
    } catch (err) {
      const errorMsg = err.response?.data?.error || err.message || 'Failed to start reprocessing';
      toast.error(errorMsg);
      console.error('Reprocess error:', err);
    } finally {
      setProcessing(false);
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content reprocess-modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>Reprocess Document</h2>
          <button className="btn ghost small" onClick={onClose} disabled={processing}>
            ✕
          </button>
        </div>
        <div className="modal-body">
          <p className="reprocess-info">
            Reprocess <strong>{document?.name}</strong> with a different compute mode to generate additional insights.
          </p>
          <p className="muted">Current mode: <strong>{currentMode}</strong></p>
          
          {availableModes.length === 0 ? (
            <div className="empty-state">
              <p>All compute modes have been processed for this document.</p>
            </div>
          ) : (
            <>
              <div className="compute-modes">
                {availableModes.map((mode) => (
                  <div
                    key={mode.value}
                    className={`mode-card ${selectedMode === mode.value ? 'selected' : ''}`}
                    onClick={() => setSelectedMode(mode.value)}
                  >
                    <div className="mode-header">
                      <input
                        type="radio"
                        name="computeMode"
                        value={mode.value}
                        checked={selectedMode === mode.value}
                        onChange={() => setSelectedMode(mode.value)}
                      />
                      <label>
                        <strong>{mode.label}</strong>
                        <span className="time-estimate">{mode.time}</span>
                      </label>
                    </div>
                    <p className="mode-description">{mode.description}</p>
                    <div className="mode-outputs">
                      <span className="outputs-label">Outputs:</span>
                      <div className="outputs-list">
                        {mode.outputs.map((out, i) => (
                          <span key={i} className="output-badge">
                            {out}
                          </span>
                        ))}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
              <div className="modal-actions">
                <button className="btn ghost" onClick={onClose} disabled={processing}>
                  Cancel
                </button>
                <button
                  className="btn primary"
                  onClick={handleReprocess}
                  disabled={processing || !selectedMode}
                >
                  {processing ? 'Starting...' : 'Start Reprocessing'}
                </button>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

export default ReprocessModal;
