import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'react-toastify';
import { createBot } from '../api/ragService';
import './BotSetupPage.css';

const defaultTopics = ['Product guides', 'Policies', 'FAQ', 'Code', 'How-to'];

const templates = [
  {
    name: 'Support guide',
    description: 'Warm tone, concise answers, cites every paragraph.',
    preset: {
      tone: 'friendly',
      personality: 'balanced',
      responseLength: 'short',
      temperature: 0.3,
      top_p: 0.85,
      systemPrompt: 'Answer as a customer support specialist. Provide numbered steps and cite the document chunk each time.',
    },
  },
  {
    name: 'Product coach',
    description: 'Motivational style with slightly longer answers.',
    preset: {
      tone: 'coach',
      personality: 'playful',
      responseLength: 'medium',
      temperature: 0.45,
      top_p: 0.9,
      systemPrompt: 'Coach the reader through the process, referencing the context verbatim before giving guidance.',
    },
  },
  {
    name: 'Policy guardian',
    description: 'Strict tone, refuses to answer outside docs.',
    preset: {
      tone: 'formal',
      personality: 'strict',
      responseLength: 'short',
      temperature: 0.2,
      top_p: 0.8,
      systemPrompt: 'Only answer when policy text provides exact wording. If unsure, say you cannot find that policy.',
    },
  },
];

function BotSetupPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    botName: 'Nova',
    tone: 'friendly',
    personality: 'balanced',
    responseLength: 'medium',
    temperature: 0.4,
    top_p: 0.9,
    systemPrompt: 'Stay grounded in the provided documents and cite sources.',
    rules: '',
    allowedTopics: [],
    forbiddenTopics: [],
  });
  const [status, setStatus] = useState('');

  const toggleTopic = (topic, key) => {
    setForm((f) => {
      const exists = f[key].includes(topic);
      return { ...f, [key]: exists ? f[key].filter((t) => t !== topic) : [...f[key], topic] };
    });
  };

  const applyTemplate = (preset) => {
    setForm((f) => ({ ...f, ...preset }));
    toast.info(`Loaded "${preset.systemPrompt.slice(0, 30)}..." template`);
  };

  const buildSystemPromptPreview = () => {
    let preview = form.systemPrompt || 'Stay grounded in the provided documents and cite sources.';
    if (form.tone) {
      preview = `Tone: ${form.tone}.\n${preview}`;
    }
    if (form.rules) {
      preview = `${preview}\n\nRules: ${form.rules}`;
    }
    if (form.forbiddenTopics.length > 0) {
      preview = `${preview}\n\nDo not answer questions about: ${form.forbiddenTopics.join(', ')}.`;
    }
    if (form.allowedTopics.length > 0) {
      preview = `${preview}\n\nFocus on: ${form.allowedTopics.join(', ')}.`;
    }
    return preview;
  };

  const getRetrievalPolicy = () => {
    return 'Hierarchical retrieval (section-aware) when available, otherwise basic.';
  };

  const validate = () => {
    if (!form.botName || form.botName.trim().length === 0) {
      toast.warning('Bot name is required');
      return false;
    }
    if (form.botName.length > 100) {
      toast.warning('Bot name must be 100 characters or less');
      return false;
    }
    return true;
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    if (!validate()) return;
    try {
      const bot = await createBot(form);
      toast.success(`Bot "${form.botName}" created successfully`);
      navigate('/dashboard');
    } catch (err) {
      const errorMsg = err.response?.data?.error || 'Failed to create bot';
      toast.error(errorMsg);
    }
  };

  return (
    <div className="page bot-setup-page">
      <section className="panel intro">
        <div>
          <p className="pill">Bot setup</p>
          <h2>Pick a template or start from scratch</h2>
          <p className="muted">Non-technical teammates can use the patterns below and tweak tone sliders to make the bot theirs.</p>
        </div>
        <div className="templates">
          {templates.map((tpl) => (
            <button key={tpl.name} type="button" className="template-card" onClick={() => applyTemplate(tpl.preset)}>
              <strong>{tpl.name}</strong>
              <span>{tpl.description}</span>
            </button>
          ))}
        </div>
      </section>

      <form className="panel bot-setup-form" onSubmit={onSubmit}>
        <div className="form-grid">
          <div>
            <label className="label">Bot name</label>
            <input className="input" value={form.botName} onChange={(e) => setForm({ ...form, botName: e.target.value })} />
          </div>
          <div>
            <label className="label">Tone</label>
            <select className="input" value={form.tone} onChange={(e) => setForm({ ...form, tone: e.target.value })}>
              <option value="friendly">Friendly</option>
              <option value="formal">Formal</option>
              <option value="strict">Strict</option>
              <option value="coach">Coach</option>
            </select>
          </div>
          <div>
            <label className="label">Personality</label>
            <select className="input" value={form.personality} onChange={(e) => setForm({ ...form, personality: e.target.value })}>
              <option value="balanced">Balanced</option>
              <option value="playful">Playful</option>
              <option value="direct">Direct</option>
              <option value="coach">Coach</option>
            </select>
          </div>
          <div>
            <label className="label">Response length</label>
            <select className="input" value={form.responseLength} onChange={(e) => setForm({ ...form, responseLength: e.target.value })}>
              <option value="short">Short</option>
              <option value="medium">Medium</option>
              <option value="long">Long</option>
            </select>
          </div>
        </div>

        <label className="label">System prompt / rules</label>
        <textarea
          className="input"
          rows={3}
          value={form.systemPrompt}
          onChange={(e) => setForm({ ...form, systemPrompt: e.target.value })}
        />

        <div className="form-grid sliders">
          <div>
            <label className="label">Temperature {form.temperature}</label>
            <input
              type="range"
              min="0"
              max="1"
              step="0.05"
              value={form.temperature}
              onChange={(e) => setForm({ ...form, temperature: parseFloat(e.target.value) })}
            />
          </div>
          <div>
            <label className="label">Top-p {form.top_p}</label>
            <input
              type="range"
              min="0"
              max="1"
              step="0.05"
              value={form.top_p}
              onChange={(e) => setForm({ ...form, top_p: parseFloat(e.target.value) })}
            />
          </div>
        </div>

        <label className="label">Additional rules (optional)</label>
        <textarea
          className="input"
          rows={2}
          placeholder="E.g., Always cite sources, refuse to answer outside scope..."
          value={form.rules}
          onChange={(e) => setForm({ ...form, rules: e.target.value })}
        />

        <div className="topics-grid">
          <div>
            <p className="label">Allowed topics</p>
            <div className="topic-grid">
              {defaultTopics.map((topic) => (
                <label key={topic} className="checkbox">
                  <input
                    type="checkbox"
                    checked={form.allowedTopics.includes(topic)}
                    onChange={() => toggleTopic(topic, 'allowedTopics')}
                  />
                  <span>{topic}</span>
                </label>
              ))}
            </div>
          </div>
          <div>
            <p className="label">Forbidden topics</p>
            <div className="topic-grid">
              {['Pricing', 'Legal', 'Roadmap'].map((topic) => (
                <label key={topic} className="checkbox">
                  <input
                    type="checkbox"
                    checked={form.forbiddenTopics.includes(topic)}
                    onChange={() => toggleTopic(topic, 'forbiddenTopics')}
                  />
                  <span>{topic}</span>
                </label>
              ))}
            </div>
          </div>
        </div>

        <div className="bot-preview panel">
          <p className="pill">Bot Environment Preview</p>
          <div className="preview-section">
            <label className="label">System prompt (read-only)</label>
            <textarea className="input preview-text" rows={6} readOnly value={buildSystemPromptPreview()} />
          </div>
          <div className="preview-section">
            <label className="label">Retrieval policy</label>
            <p className="muted">{getRetrievalPolicy()}</p>
          </div>
        </div>

        <button className="btn" type="submit">
          Save bot profile
        </button>
      </form>
    </div>
  );
}

export default BotSetupPage;
