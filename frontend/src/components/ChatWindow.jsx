import React, { useEffect, useRef, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import './ChatWindow.css';

// Syntax highlighting - will work after npm install react-syntax-highlighter
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';

const TypingDots = () => (
  <div className="typing-dots">
    <span></span>
    <span></span>
    <span></span>
  </div>
);

function ChatWindow({ messages, isTyping, onRegenerate, onSave }) {
  const chatBodyRef = useRef(null);
  const [copiedId, setCopiedId] = useState(null);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    if (chatBodyRef.current) {
      chatBodyRef.current.scrollTo({
        top: chatBodyRef.current.scrollHeight,
        behavior: 'smooth',
      });
    }
  }, [messages, isTyping]);

  const copyToClipboard = async (text, messageId) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(messageId);
      setTimeout(() => setCopiedId(null), 2000);
    } catch (err) {
      console.error('Failed to copy:', err);
    }
  };

  const formatTime = (timestamp) => {
    if (!timestamp) return '';
    const date = new Date(timestamp);
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  return (
    <div className="chat-window panel premium-chat">
      <div className="chat-header">
        <div>
          <p className="pill">💬 Premium Chat</p>
          <h3>Context-grounded assistant</h3>
        </div>
        <div className="chat-actions">
          <button className="btn ghost" onClick={onRegenerate} disabled={!messages.length || isTyping}>
            <span>🔄</span> Regenerate
          </button>
          <button className="btn ghost" onClick={onSave} disabled={!messages.length}>
            <span>💾</span> Save
          </button>
        </div>
      </div>
      <div className="chat-body" ref={chatBodyRef}>
        {!messages.length && !isTyping && (
          <div className="empty-copy">
            <div className="empty-icon">✨</div>
            <h4>Start a conversation</h4>
            <p>Ask a question about your uploaded documents to see grounded answers here.</p>
            <div className="empty-suggestions">
              <p className="suggestion-label">Try asking:</p>
              <ul>
                <li>"What are the main topics covered in the documents?"</li>
                <li>"Summarize the key points"</li>
                <li>"Explain the most important concepts"</li>
              </ul>
            </div>
          </div>
        )}
        {messages.map((msg, idx) => {
          const messageId = `msg-${idx}`;
          const isUser = msg.role === 'user';
          return (
            <div key={idx} className={`message ${msg.role} message-animate`}>
              <div className={`avatar ${isUser ? 'avatar-user' : 'avatar-assistant'}`}>
                {isUser ? '👤' : '🤖'}
              </div>
              <div className={`bubble ${isUser ? 'bubble-user' : 'bubble-assistant'}`}>
                <div className="message-header">
                  <span className="message-role">{isUser ? 'You' : 'Assistant'}</span>
                  {msg.timestamp && <span className="message-time">{formatTime(msg.timestamp)}</span>}
                  <button
                    className="copy-btn"
                    onClick={() => copyToClipboard(msg.text, messageId)}
                    title="Copy message"
                  >
                    {copiedId === messageId ? '✓' : '📋'}
                  </button>
                </div>
                <div className="message-content">
                  <ReactMarkdown
                    components={{
                      code({ node, inline, className, children, ...props }) {
                        const match = /language-(\w+)/.exec(className || '');
                        if (!inline && match && SyntaxHighlighter && vscDarkPlus) {
                          return (
                            <SyntaxHighlighter
                              style={vscDarkPlus}
                              language={match[1]}
                              PreTag="div"
                              {...props}
                            >
                              {String(children).replace(/\n$/, '')}
                            </SyntaxHighlighter>
                          );
                        }
                        return (
                          <code className={className} {...props}>
                            {children}
                          </code>
                        );
                      },
                    }}
                  >
                    {msg.text}
                  </ReactMarkdown>
                </div>
                {msg.sources?.length > 0 && (
                  <div className="sources">
                    <div className="sources-header">
                      <span className="sources-icon">📚</span>
                      <span className="sources-count">{msg.sources.length} source{msg.sources.length > 1 ? 's' : ''}</span>
                    </div>
                    <div className="sources-list">
                      {msg.sources.map((s, i) => (
                        <div key={i} className="source-chip" title={s.snippet || s.text || `Chunk ${s.chunk_id}`}>
                          {s.sectionTitle && <span className="source-section">{s.sectionTitle}</span>}
                          <span className="source-id">Chunk #{s.chunk_id}</span>
                          {s.score !== undefined && (
                            <span className="source-score" title="Relevance score">
                              {s.score.toFixed(2)}
                            </span>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          );
        })}
        {isTyping && (
          <div className="message assistant message-animate">
            <div className="avatar avatar-assistant">🤖</div>
            <div className="bubble bubble-assistant typing">
              <div className="message-header">
                <span className="message-role">Assistant</span>
                <span className="typing-indicator">typing...</span>
              </div>
              <TypingDots />
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default ChatWindow;
