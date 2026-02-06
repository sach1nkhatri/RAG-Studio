import React from 'react';
import '../css/BotSettingsPanel.css';

function BotSettingsPanel({ bot, onEditPersonality }) {
  return (
    <div className="bot-settings panel">
      <div className="bot-header">
        <div>
          <p className="pill">Bot Profile</p>
          <h3>{bot.botName || 'Unnamed Bot'}</h3>
          {bot.scope && <p className="scope-text">{bot.scope}</p>}
          <p className="muted">Tone: {bot.tone} · Personality: {bot.personality}</p>
        </div>
        <button className="btn ghost" onClick={onEditPersonality}>Edit personality</button>
      </div>
      <div className="settings-grid">
        <div>
          <p className="label">Allowed topics</p>
          <div className="chip-row">
            {bot.allowedTopics?.length ? bot.allowedTopics.map((t) => (
              <span key={t} className="chip">{t}</span>
            )) : <span className="muted">None</span>}
          </div>
        </div>
        <div>
          <p className="label">Forbidden topics</p>
          <div className="chip-row">
            {bot.forbiddenTopics?.length ? bot.forbiddenTopics.map((t) => (
              <span key={t} className="chip danger">{t}</span>
            )) : <span className="muted">None</span>}
          </div>
        </div>
        <div className="grid-2">
          <div>
            <p className="label">Response length</p>
            <div className="chip">{bot.responseLength}</div>
          </div>
          <div>
            <p className="label">Temperature</p>
            <div className="chip">{bot.temperature}</div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default BotSettingsPanel;

