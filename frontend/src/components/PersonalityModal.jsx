import React, { useEffect, useState } from 'react';
import { toast } from 'react-toastify';
import './PersonalityModal.css';

function PersonalityModal({ open, bot, onClose, onSave }) {
  const [personality, setPersonality] = useState(bot.personality || 'balanced');
  const [tone, setTone] = useState(bot.tone || 'friendly');
  const [rules, setRules] = useState(bot.rules || '');

  useEffect(() => {
    if (!open) return;
    setPersonality(bot.personality || 'balanced');
    setTone(bot.tone || 'friendly');
    setRules(bot.rules || '');
  }, [bot, open]);

  if (!open) return null;

  return (
    <div className="modal-backdrop">
      <div className="modal panel">
        <h3>Edit bot personality</h3>
        <label className="label">Tone</label>
        <input className="input" value={tone} onChange={(e) => setTone(e.target.value)} />

        <label className="label">Personality</label>
        <select className="input" value={personality} onChange={(e) => setPersonality(e.target.value)}>
          <option value="balanced">Balanced</option>
          <option value="teacher">Teacher</option>
          <option value="strict">Strict</option>
          <option value="playful">Playful</option>
        </select>

        <label className="label">Rules / system prompt</label>
        <textarea
          className="input"
          rows={4}
          value={rules}
          onChange={(e) => setRules(e.target.value)}
          placeholder="Stay within provided documents. Add citations."
        />

        <div className="actions">
          <button className="btn ghost" onClick={onClose}>Cancel</button>
          <button className="btn" onClick={() => {
            onSave({ tone, personality, rules });
            toast.success('Bot personality updated');
          }}>Save</button>
        </div>
      </div>
    </div>
  );
}

export default PersonalityModal;
