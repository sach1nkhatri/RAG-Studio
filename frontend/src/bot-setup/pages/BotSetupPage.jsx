import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'react-toastify';
import { createBot } from '../../api/ragService';
import '../css/BotSetupPage.css';

const defaultTopics = [
  { id: 'Sales', label: 'Sales & transactions' },
  { id: 'Product guides', label: 'Product guides' },
  { id: 'Policies', label: 'Policies' },
  { id: 'FAQ', label: 'FAQs' },
  { id: 'Code', label: 'Code & technical' },
  { id: 'How-to', label: 'How-to guides' },
];

const forbiddenOptions = [
  { id: 'Pricing', label: 'Pricing & discounts' },
  { id: 'Legal', label: 'Legal advice' },
  { id: 'Roadmap', label: 'Future plans' },
];

const templates = [
  {
    id: 'support',
    icon: '💬',
    name: 'Helpful assistant',
    tagline: 'Answers questions clearly and kindly',
    description: 'Great for customer support. Warm, concise answers with sources.',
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
    id: 'coach',
    icon: '🎯',
    name: 'Friendly coach',
    tagline: 'Guides users step by step',
    description: 'Explains things clearly and motivates. Good for onboarding.',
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
    id: 'strict',
    icon: '📋',
    name: 'Policy expert',
    tagline: 'Sticks strictly to the documents',
    description: 'Only answers from official text. Refuses to guess.',
    preset: {
      tone: 'formal',
      personality: 'strict',
      responseLength: 'short',
      temperature: 0.2,
      top_p: 0.8,
      systemPrompt: 'Only answer when policy text provides exact wording. If unsure, say you cannot find that policy.',
    },
  },
  {
    id: 'sales',
    icon: '💰',
    name: 'Sales assistant',
    tagline: 'Answers from your sales data',
    description: 'Ideal for transaction and sales questions. Cites sources.',
    preset: {
      tone: 'friendly',
      personality: 'direct',
      responseLength: 'medium',
      temperature: 0.3,
      top_p: 0.9,
      scope: 'You help with sales data, transactions, and related questions from the uploaded documents.',
      systemPrompt: 'Answer from the provided sales/transaction context. Cite chunk IDs for each fact.',
    },
  },
];

const TONE_OPTIONS = [
  { value: 'friendly', label: 'Friendly', hint: 'Warm and approachable' },
  { value: 'formal', label: 'Formal', hint: 'Professional and precise' },
  { value: 'strict', label: 'Strict', hint: 'Only facts from documents' },
  { value: 'coach', label: 'Coach', hint: 'Encouraging and helpful' },
];

const LENGTH_OPTIONS = [
  { value: 'short', label: 'Brief', hint: 'Quick answers' },
  { value: 'medium', label: 'Balanced', hint: 'A few paragraphs' },
  { value: 'long', label: 'Detailed', hint: 'Thorough explanations' },
];

function BotSetupPage() {
  const navigate = useNavigate();
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [form, setForm] = useState({
    botName: '',
    scope: '',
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

  const toggleTopic = (topicId, key) => {
    setForm((f) => {
      const exists = f[key].includes(topicId);
      return { ...f, [key]: exists ? f[key].filter((t) => t !== topicId) : [...f[key], topicId] };
    });
  };

  const applyTemplate = (preset) => {
    setForm((f) => ({ ...f, ...preset }));
    toast.success('Template applied! Feel free to adjust the settings below.');
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    if (!form.botName.trim()) {
      toast.warning('Please give your bot a name');
      return;
    }
    try {
      await createBot({ ...form, botName: form.botName.trim() });
      toast.success(`"${form.botName}" is ready!`);
      navigate('/dashboard');
    } catch (err) {
      const msg = err.response?.data?.error || 'Something went wrong. Please try again.';
      toast.error(msg);
    }
  };

  return (
    <div className="bot-setup-page">
      <section className="setup-hero">
        <h1>Create your AI assistant</h1>
        <p>Give your bot a name, pick how it should behave, and you're done. No coding required.</p>
      </section>

      <section className="setup-section">
        <h2>1. Pick a starting point</h2>
        <p className="section-hint">Choose the style that fits best. You can tweak it in the next step.</p>
        <div className="template-cards">
          {templates.map((tpl) => (
            <button
              key={tpl.id}
              type="button"
              className="template-card"
              onClick={() => applyTemplate(tpl.preset)}
              aria-label={`Use ${tpl.name} template`}
            >
              <span className="template-icon">{tpl.icon}</span>
              <div className="template-content">
                <strong>{tpl.name}</strong>
                <span className="template-tagline">{tpl.tagline}</span>
                <span className="template-desc">{tpl.description}</span>
              </div>
            </button>
          ))}
        </div>
      </section>

      <form className="setup-form" onSubmit={onSubmit}>
        <h2>2. Basics</h2>
        <p className="section-hint">The essentials — name and what your bot helps with.</p>

        <div className="basics-row">
          <div className="form-group">
            <label htmlFor="botName">What should we call your bot?</label>
            <input
              id="botName"
              type="text"
              className="input"
              value={form.botName}
              onChange={(e) => setForm({ ...form, botName: e.target.value })}
              placeholder="e.g. Clipper & Scissors Helper"
              maxLength={80}
            />
          </div>
          <div className="form-group">
            <label htmlFor="scope">What does this bot help with?</label>
            <input
              id="scope"
              type="text"
              className="input"
              value={form.scope}
              onChange={(e) => setForm({ ...form, scope: e.target.value })}
              placeholder="e.g. Answers questions about our salon's sales and services"
            />
            <span className="field-hint">A short description helps the AI understand its role.</span>
          </div>
        </div>

        <h2>3. How it sounds</h2>
        <p className="section-hint">How should your bot talk to users?</p>

        <div className="sounds-row">
          <div className="form-group">
            <label>Tone</label>
            <div className="option-tiles">
              {TONE_OPTIONS.map((opt) => (
                <label key={opt.value} className={`option-tile ${form.tone === opt.value ? 'active' : ''}`}>
                  <input
                    type="radio"
                    name="tone"
                    value={opt.value}
                    checked={form.tone === opt.value}
                    onChange={(e) => setForm({ ...form, tone: e.target.value })}
                  />
                  <span className="tile-text">
                    <span className="tile-label">{opt.label}</span>
                    <span className="tile-hint">{opt.hint}</span>
                  </span>
                </label>
              ))}
            </div>
          </div>
          <div className="form-group">
            <label>Answer length</label>
            <div className="option-tiles compact">
              {LENGTH_OPTIONS.map((opt) => (
                <label key={opt.value} className={`option-tile ${form.responseLength === opt.value ? 'active' : ''}`}>
                  <input
                    type="radio"
                    name="responseLength"
                    value={opt.value}
                    checked={form.responseLength === opt.value}
                    onChange={(e) => setForm({ ...form, responseLength: e.target.value })}
                  />
                  <span className="tile-text">
                    <span className="tile-label">{opt.label}</span>
                    <span className="tile-hint">{opt.hint}</span>
                  </span>
                </label>
              ))}
            </div>
          </div>
        </div>

        <h2>4. Topics</h2>
        <p className="section-hint">What can users ask about? What should the bot avoid?</p>

        <div className="topics-section">
          <div className="form-group">
            <label>Allowed topics</label>
            <p className="field-hint">The bot will only answer questions about these.</p>
            <div className="topic-chips">
              {defaultTopics.map((t) => (
                <label key={t.id} className={`topic-chip ${form.allowedTopics.includes(t.id) ? 'selected' : ''}`}>
                  <input
                    type="checkbox"
                    checked={form.allowedTopics.includes(t.id)}
                    onChange={() => toggleTopic(t.id, 'allowedTopics')}
                  />
                  <span>{t.label}</span>
                </label>
              ))}
            </div>
            <p className="field-hint">Leave empty to allow all document-related questions.</p>
          </div>

          <div className="form-group">
            <label>What topics to avoid</label>
            <p className="field-hint">The bot will politely refuse questions about these.</p>
            <div className="topic-chips">
              {forbiddenOptions.map((t) => (
                <label key={t.id} className={`topic-chip ${form.forbiddenTopics.includes(t.id) ? 'selected' : ''}`}>
                  <input
                    type="checkbox"
                    checked={form.forbiddenTopics.includes(t.id)}
                    onChange={() => toggleTopic(t.id, 'forbiddenTopics')}
                  />
                  <span>{t.label}</span>
                </label>
              ))}
            </div>
          </div>
        </div>

        <button type="button" className="advanced-toggle" onClick={() => setShowAdvanced((s) => !s)}>
          {showAdvanced ? 'Hide' : 'Show'} advanced options
        </button>

        {showAdvanced && (
          <div className="advanced-section">
            <div className="form-group">
              <label htmlFor="personality">Personality</label>
              <select
                id="personality"
                className="input"
                value={form.personality}
                onChange={(e) => setForm({ ...form, personality: e.target.value })}
              >
                <option value="balanced">Balanced</option>
                <option value="playful">Playful</option>
                <option value="direct">Direct</option>
                <option value="coach">Coach</option>
              </select>
            </div>
            <div className="form-group">
              <label htmlFor="systemPrompt">Extra instructions (optional)</label>
              <textarea
                id="systemPrompt"
                className="input"
                rows={3}
                value={form.systemPrompt}
                onChange={(e) => setForm({ ...form, systemPrompt: e.target.value })}
                placeholder="e.g. Always cite your sources. If unsure, say so."
              />
            </div>
            <div className="form-group">
              <label htmlFor="rules">Additional rules</label>
              <textarea
                id="rules"
                className="input"
                rows={2}
                value={form.rules}
                onChange={(e) => setForm({ ...form, rules: e.target.value })}
                placeholder="Optional: e.g. Never give medical advice."
              />
            </div>
            <div className="slider-group">
              <div className="form-group">
                <label>Creativity vs precision</label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={form.temperature}
                  onChange={(e) => setForm({ ...form, temperature: parseFloat(e.target.value) })}
                />
                <span className="slider-hint">{form.temperature < 0.4 ? 'More precise' : form.temperature > 0.6 ? 'More creative' : 'Balanced'}</span>
              </div>
            </div>
          </div>
        )}

        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={!form.botName.trim()}>
            Create my bot
          </button>
          <button type="button" className="btn ghost" onClick={() => navigate('/dashboard')}>
            Cancel
          </button>
        </div>
      </form>
    </div>
  );
}

export default BotSetupPage;
