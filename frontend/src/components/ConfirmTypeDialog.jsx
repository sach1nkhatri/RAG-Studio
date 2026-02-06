import React, { useState, useEffect } from 'react';
import './ConfirmDialog.css';

const CONFIRM_WORD = 'CONFIRM';

function ConfirmTypeDialog({
  open,
  title,
  message,
  confirmWord = CONFIRM_WORD,
  confirmText = 'Delete',
  cancelText = 'Cancel',
  onConfirm,
  onCancel,
  variant = 'danger',
  disabled = false,
}) {
  const [typed, setTyped] = useState('');

  useEffect(() => {
    if (open) {
      setTyped('');
    }
  }, [open]);

  if (!open) return null;

  const isMatch = typed.trim().toUpperCase() === confirmWord.toUpperCase();
  const canConfirm = isMatch && !disabled;
  const handleConfirm = () => {
    if (canConfirm) {
      onConfirm();
    }
  };

  return (
    <div className="confirm-backdrop" onClick={onCancel}>
      <div className="confirm-dialog" onClick={(e) => e.stopPropagation()}>
        <h3>{title}</h3>
        <p>{message}</p>
        <div className="confirm-type-block">
          <label htmlFor="confirm-type-input">
            Type <strong>{confirmWord}</strong> to confirm
          </label>
          <input
            id="confirm-type-input"
            type="text"
            className="confirm-type-input"
            value={typed}
            onChange={(e) => setTyped(e.target.value)}
            placeholder={confirmWord}
            autoComplete="off"
            autoFocus
            aria-label={`Type ${confirmWord} to confirm`}
          />
        </div>
        <div className="confirm-actions">
          <button className="btn ghost" onClick={onCancel}>
            {cancelText}
          </button>
          <button
            className={`btn ${variant === 'danger' ? 'danger' : ''}`}
            onClick={handleConfirm}
            disabled={!canConfirm}
          >
            {confirmText}
          </button>
        </div>
      </div>
    </div>
  );
}

export default ConfirmTypeDialog;
