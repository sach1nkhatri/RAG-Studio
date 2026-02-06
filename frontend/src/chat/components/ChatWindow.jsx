import React from 'react';
import ReactMarkdown from 'react-markdown';
import '../css/ChatWindow.css';

/** Strip <think>...</think> tags (model thinking) from displayed text */
function stripThinkTags(text) {
  if (!text || typeof text !== 'string') return text;
  return text
    .replace(/<think>[\s\S]*?<\/think>/gi, '')
    .replace(/<think>[\s\S]*/gi, '')
    .trim();
}

const GptLoader = () => (
  <div className="gpt-loader">
    <div className="gpt-loader-bar"></div>
    <span className="gpt-loader-text">Thinking...</span>
  </div>
);

function ChatWindow({ messages, isTyping, onRegenerate }) {
  return (
    <div className="chat-window panel">
      <div className="chat-header">
        <div>
          <p className="pill">Chat</p>
          <h3>Context-grounded assistant</h3>
        </div>
        <div className="chat-actions">
          <button className="btn ghost" onClick={onRegenerate}>Regenerate</button>
        </div>
      </div>
      <div className="chat-body">
        {!messages.length && !isTyping && (
          <div className="empty-copy">
            <div className="empty-icon">💬</div>
            <p>Ask a question about your documents for grounded answers.</p>
          </div>
        )}
        {messages.map((msg, idx) => {
          const isLast = idx === messages.length - 1;
          const isLastAssistant = msg.role === 'assistant' && isLast;
          const showLoader = isLastAssistant && isTyping && !(msg.text || '').trim();
          const showGeneratingCursor = isLastAssistant && isTyping && (msg.text || '').trim();
          return (
            <div key={idx} className={`message-row message-row--${msg.role}`}>
              {msg.role === 'assistant' && (
                <div className="msg-avatar msg-avatar--ai">🤖</div>
              )}
              <div className={`bubble bubble--${msg.role} ${showLoader ? 'typing' : ''}`}>
                {msg.role === 'user' ? (
                  <p className="msg-text">{msg.text}</p>
                ) : showLoader ? (
                  <GptLoader />
                ) : (
                  <div className="msg-content">
                    <ReactMarkdown
                      components={{
                        code({ node, inline, className, children, ...props }) {
                          const match = /language-(\w+)/.exec(className || '');
                          return !inline && match ? (
                            <pre className="code-block" data-language={match[1]}>
                              <code className={`language-${match[1]}`} {...props}>
                                {String(children).replace(/\n$/, '')}
                              </code>
                            </pre>
                          ) : (
                            <code className={className} {...props}>
                              {children}
                            </code>
                          );
                        },
                      }}
                    >
                      {stripThinkTags(msg.text || '')}
                    </ReactMarkdown>
                    {showGeneratingCursor && <span className="generating-cursor">▌</span>}
                  </div>
                )}
              </div>
              {msg.role === 'user' && (
                <div className="msg-avatar msg-avatar--user">🧑</div>
              )}
            </div>
          );
        })}
        {isTyping && messages.length > 0 && messages[messages.length - 1].role === 'user' && (
          <div className="message-row message-row--assistant">
            <div className="msg-avatar msg-avatar--ai">🤖</div>
            <div className="bubble bubble--assistant typing">
              <GptLoader />
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default ChatWindow;
