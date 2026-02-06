import React from 'react';
import { Link } from 'react-router-dom';
import './LandingPage.css';

function LandingPage() {
  return (
    <div className="landing-page">
      <nav className="landing-nav">
        <div className="nav-brand">RAG Studio</div>
        <div className="nav-actions">
          <Link to="/login" className="btn ghost">Sign in</Link>
          <Link to="/register" className="btn">Get started</Link>
        </div>
      </nav>

      <main className="landing-hero">
        <div className="hero-content">
          <h1>Build intelligent assistants from your documents</h1>
          <p className="hero-subtitle">
            Transform your knowledge base into a conversational AI that answers questions
            with citations, grounded in your own content.
          </p>
          <div className="hero-cta">
            <Link to="/register" className="btn large">Start building</Link>
            <Link to="/login" className="btn ghost large">Sign in</Link>
          </div>
        </div>

        <div className="hero-features">
          <div className="feature-card">
            <div className="feature-icon">DOC</div>
            <h3>Document upload</h3>
            <p>Upload PDFs, Markdown, or text files and watch them get vectorized in real-time</p>
          </div>
          <div className="feature-card">
            <div className="feature-icon">BOT</div>
            <h3>Custom bots</h3>
            <p>Create assistants with custom personalities, tones, and response styles</p>
          </div>
          <div className="feature-card">
            <div className="feature-icon">CHAT</div>
            <h3>Grounded answers</h3>
            <p>Get responses with citations, ensuring accuracy and traceability</p>
          </div>
        </div>
      </main>
    </div>
  );
}

export default LandingPage;

