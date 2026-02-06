import React, { useState } from 'react';
import { faqCategories } from '../../data/faqData';
import '../css/FaqPage.css';

function FaqPage() {
  const [openId, setOpenId] = useState(null);

  const toggle = (catId, itemIndex) => {
    const id = `${catId}-${itemIndex}`;
    setOpenId((prev) => (prev === id ? null : id));
  };

  return (
    <div className="page faq-page">
      <section className="faq-header">
        <h1>Help and FAQ</h1>
        <p className="muted">Frequently asked questions about RAG Studio</p>
      </section>

      <div className="faq-content">
        {faqCategories.map((category) => (
          <section key={category.id} className="faq-category">
            <h2>{category.title}</h2>
            <div className="faq-list">
              {category.items.map((item, idx) => {
                const id = `${category.id}-${idx}`;
                const isOpen = openId === id;
                return (
                  <div key={id} className={`faq-item ${isOpen ? 'open' : ''}`}>
                    <button
                      type="button"
                      className="faq-question"
                      onClick={() => toggle(category.id, idx)}
                    >
                      {item.q}
                      <span className="faq-icon">{isOpen ? '-' : '+'}</span>
                    </button>
                    {isOpen && <div className="faq-answer">{item.a}</div>}
                  </div>
                );
              })}
            </div>
          </section>
        ))}
      </div>
    </div>
  );
}

export default FaqPage;
