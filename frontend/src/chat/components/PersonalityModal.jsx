import React, { useEffect, useState } from 'react';
import '../css/PersonalityModal.css';

function PersonalityModal({ open, bot, onClose, onSave }) {
  const [personality, setPersonality] = useState(bot.personality || 'balanced');
  const [tone, setTone] = useState(bot.tone || 'friendly');
  const [rules, setRules] = useState(bot.rules || '');
  const [scope, setScope] = useState(bot.scope || '');
  const [systemPrompt, setSystemPrompt] = useState(bot.systemPrompt || '');

  useEffect(() => {
    if (!open) return;
    setPersonality(bot.personality || 'balanced');
    setTone(bot.tone || 'friendly');
    setRules(bot.rules || '');
    setScope(bot.scope || '');
    setSystemPrompt(bot.systemPrompt || '');
  }, [bot, open]);

  if (!open) return null;

  return (
    <div className="modal-backdrop">
      <div className="modal panel">
        <h3>Edit bot behavior</h3>
        <label className="label">Scope / purpose</label>
        <input className="input" value={scope} onChange={(e) => setScope(e.target.value)} placeholder="What this bot does (e.g. Sales data for salon)" />

        <label className="label">Tone</label>
        <input className="input" value={tone} onChange={(e) => setTone(e.target.value)} />

        <label className="label">Personality</label>
        <select className="input" value={personality} onChange={(e) => setPersonality(e.target.value)}>
          <option value="balanced">Balanced</option>
          <option value="teacher">Teacher</option>
          <option value="strict">Strict</option>
          <option value="playful">Playful</option>
        </select>

        <label className="label">System prompt (how to answer)</label>
        <textarea className="input" rows={3} value={systemPrompt} onChange={(e) => setSystemPrompt(e.target.value)} placeholder="Stay grounded in documents. Cite sources." />

        <label className="label">Additional rules</label>
        <textarea className="input" rows={2} value={rules} onChange={(e) => setRules(e.target.value)} placeholder="Optional: refuse off-topic, etc." />

        <div className="actions">
          <button className="btn ghost" onClick={onClose}>Cancel</button>
          <button className="btn" onClick={() => onSave({ tone, personality, rules, scope, systemPrompt })}>Save</button>
        </div>
      </div>
    </div>
  );
}

export default PersonalityModal;

