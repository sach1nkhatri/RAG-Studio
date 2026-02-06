import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { listBots } from '../../api/ragService';
import '../css/DashboardPage.css';

const steps = [
  {
    title: '1. Create a tone',
    body: 'Describe how the assistant should sound and add guardrails.',
    cta: 'Open builder',
    link: '/bot-setup',
  },
  {
    title: '2. Upload source docs',
    body: 'Drop PDFs, Markdown, or text files. Progress updates stream live.',
    cta: 'Upload now',
    link: '/upload',
  },
  {
    title: '3. Chat and refine',
    body: 'Ask real user questions, tweak personality, and save responses.',
    cta: 'Start chatting',
    link: '/chat',
  },
];

function DashboardPage() {
  const [bots, setBots] = useState([]);

  useEffect(() => {
    listBots().then(setBots).catch(() => setBots([]));
  }, []);

  return (
    <div className="page dashboard-page">
      <section className="panel hero">
        <div>
          <p className="pill">RAG control room</p>
          <h1>Guide your assistant end-to-end</h1>
          <p className="muted">
            One place to shape tone, add documents, and talk to your grounded bot. Everything stays editable.
          </p>
        </div>
        <div className="hero-actions">
          <Link to="/bot-setup" className="btn">
            Create bot
          </Link>
          <Link to="/upload" className="btn ghost">
            Upload docs
          </Link>
        </div>
      </section>

      <section className="cards-grid step-grid">
        {steps.map((step) => (
          <div key={step.title} className="panel step-card">
            <h3>{step.title}</h3>
            <p className="muted">{step.body}</p>
            <Link to={step.link} className="btn ghost">
              {step.cta}
            </Link>
          </div>
        ))}
      </section>

      <section className="panel bot-section">
        <div className="section-head">
          <div>
            <p className="pill">Saved bots</p>
            <h2>Your assistants</h2>
          </div>
          <span className="muted">{bots.length} total</span>
        </div>
        <div className="cards-grid bot-grid">
          {bots.map((bot) => (
            <div key={bot.id} className="bot-card">
              <div className="bot-card-head">
                <div>
                  <h3>{bot.botName}</h3>
                  <p className="muted">Tone: {bot.tone}</p>
                </div>
                <span className="pill">{bot.personality || 'Custom'}</span>
              </div>
              <p className="muted">
                {bot.systemPrompt?.slice(0, 120) || 'No system prompt set yet. Use the builder to add guardrails.'}
              </p>
              <div className="bot-card-actions">
                <Link to={`/chat/${bot.id}`} className="btn">
                  Chat
                </Link>
                <Link to="/upload" className="btn ghost">
                  Attach docs
                </Link>
              </div>
            </div>
          ))}
          {!bots.length && <p className="muted">No bots yet. Start by creating one above.</p>}
        </div>
      </section>
    </div>
  );
}

export default DashboardPage;
