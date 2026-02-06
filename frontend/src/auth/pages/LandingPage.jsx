import React from 'react';
import { Link } from 'react-router-dom';
import '../css/LandingPage.css';

function LandingPage() {
  return (
    <div className="landing-page">
      <nav className="landing-nav">
        <div className="nav-brand">RAG Studio</div>
        <div className="nav-actions">
          <Link to="/login" className="btn-link">Sign in</Link>
          <Link to="/register" className="btn-primary">Get started</Link>
        </div>
      </nav>

      <main className="landing-hero">
        <div className="hero-content">
          <h1>Intelligent document assistants</h1>
          <p className="hero-subtitle">
            Transform your documents into conversational AI that answers questions
            with accurate citations from your content.
          </p>
          <div className="hero-cta">
            <Link to="/register" className="btn-primary large">Start building</Link>
            <Link to="/login" className="btn-secondary large">Sign in</Link>
          </div>
        </div>
      </main>
    </div>
  );
}

export default LandingPage;

