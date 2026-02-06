import React, { useEffect, useState, useRef, useCallback } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { toast } from 'react-toastify';
import ChatWindow from '../components/ChatWindow';
import BotSettingsPanel from '../components/BotSettingsPanel';
import PersonalityModal from '../components/PersonalityModal';
import { getBot, listDocuments, listBots, streamQuery, updateBot } from '../api/ragService';
import './ChatPage.css';

function ChatPage() {
  const { botId } = useParams();
  const navigate = useNavigate();
  const [bot, setBot] = useState({});
  const [documents, setDocuments] = useState([]);
  const [botList, setBotList] = useState([]);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [showPersonality, setShowPersonality] = useState(false);
  const [theme, setTheme] = useState('light');
  const [helper, setHelper] = useState('Select a bot to start chatting.');
  const [currentSources, setCurrentSources] = useState([]);
  const [retrievalMeta, setRetrievalMeta] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const inputRef = useRef(null);
  const abortControllerRef = useRef(null);

  useEffect(() => {
    document.body.setAttribute('data-theme', theme === 'dark' ? 'dark' : 'light');
  }, [theme]);

  useEffect(() => {
    listBots().then(setBotList).catch(() => setBotList([]));
  }, []);

  // Load messages from localStorage on mount
  useEffect(() => {
    const savedMessages = localStorage.getItem(`chat_messages_${botId}`);
    if (savedMessages) {
      try {
        setMessages(JSON.parse(savedMessages));
      } catch (e) {
        console.error('Failed to load saved messages:', e);
      }
    }
  }, [botId]);

  // Save messages to localStorage whenever they change
  useEffect(() => {
    if (messages.length > 0 && botId) {
      localStorage.setItem(`chat_messages_${botId}`, JSON.stringify(messages));
    }
  }, [messages, botId]);

  useEffect(() => {
    if (!botId) {
      setBot({});
      setDocuments([]);
      return;
    }
    setIsLoading(true);
    setError(null);
    Promise.all([
      getBot(botId).catch((err) => {
        console.error('Failed to load bot:', err);
        setHelper('Could not load bot details. Ensure the database service is running.');
        return {};
      }),
      listDocuments(botId).catch((err) => {
        console.error('Failed to load documents:', err);
        return [];
      }),
    ])
      .then(([botData, docs]) => {
        setBot(botData);
        setDocuments(docs);
        setHelper('');
      })
      .finally(() => {
        setIsLoading(false);
      });
  }, [botId]);

  // Keyboard shortcuts
  useEffect(() => {
    const handleKeyDown = (e) => {
      // Cmd/Ctrl + K to focus input
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        inputRef.current?.focus();
      }
      // Escape to clear input
      if (e.key === 'Escape' && document.activeElement === inputRef.current) {
        setInput('');
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  const sendMessage = useCallback(async (text) => {
    if (!botId) {
      setHelper('Choose a bot before sending a question.');
      toast.warning('Please select a bot first');
      return;
    }
    if (!text?.trim()) {
      toast.info('Please enter a question');
      return;
    }
    
    const trimmedText = text.trim();
    const userMsg = { 
      role: 'user', 
      text: trimmedText,
      timestamp: new Date().toISOString(),
    };
    const assistantMsg = { 
      role: 'assistant', 
      text: '', 
      sources: [],
      timestamp: new Date().toISOString(),
    };
    
    setMessages((prev) => [...prev, userMsg, assistantMsg]);
    setInput('');
    setIsTyping(true);
    setCurrentSources([]);
    setRetrievalMeta(null);
    setError(null);

    // Create abort controller for cancellation
    abortControllerRef.current = new AbortController();

    try {
      await streamQuery(
        {
          query: trimmedText,
          botId,
          systemPrompt: bot.systemPrompt,
          temperature: bot.temperature,
          top_p: bot.top_p,
        },
        (evt) => {
          setMessages((prev) => {
            const updated = [...prev];
            const aiIndex = updated.findIndex((m, i) => i === updated.length - 1);
            if (aiIndex === -1) return updated;
            
            if (evt.type === 'meta') {
              const sources = evt.sources || [];
              updated[aiIndex] = { 
                ...updated[aiIndex], 
                sources,
                timestamp: new Date().toISOString(),
              };
              setCurrentSources(sources);
              setRetrievalMeta({
                retrievalMode: evt.retrievalMode || 'basic',
                sectionsUsed: evt.sectionsUsed || [],
                chunksUsed: evt.chunksUsed || 0,
                confidence: evt.confidence || 'medium',
              });
              
              if (evt.confidence === 'low') {
                toast.warning('Low confidence response. Consider uploading more documents or rephrasing your question.');
              } else if (evt.confidence === 'high') {
                toast.success('High confidence response based on your documents');
              }
            }
            
            if (evt.type === 'token') {
              updated[aiIndex] = { 
                ...updated[aiIndex], 
                text: (updated[aiIndex].text || '') + evt.text 
              };
            }
            
            if (evt.type === 'done') {
              updated[aiIndex] = {
                ...updated[aiIndex],
                timestamp: new Date().toISOString(),
              };
              setIsTyping(false);
            }
            
            return updated;
          });
        }
      );
    } catch (err) {
      setIsTyping(false);
      const errorMessage = err.message || 'Unknown error';
      setError(errorMessage);
      
      // Remove the empty assistant message and add error message
      setMessages((prev) => {
        const updated = [...prev];
        if (updated.length > 0 && updated[updated.length - 1].role === 'assistant' && !updated[updated.length - 1].text) {
          updated.pop();
        }
        updated.push({
          role: 'assistant',
          text: `❌ **Error**: ${errorMessage}\n\nPlease check:\n- Backend service is running\n- LM Studio is running with chat model loaded\n- Documents are processed and indexed`,
          timestamp: new Date().toISOString(),
        });
        return updated;
      });
      
      toast.error(`Query failed: ${errorMessage}`);
    } finally {
      setIsTyping(false);
      abortControllerRef.current = null;
    }
  }, [botId, bot.systemPrompt, bot.temperature, bot.top_p]);

  const regenerate = useCallback(() => {
    const lastUser = [...messages].reverse().find((m) => m.role === 'user');
    if (lastUser) {
      // Remove the last assistant message if it exists
      setMessages((prev) => {
        const updated = [...prev];
        if (updated.length > 0 && updated[updated.length - 1].role === 'assistant') {
          updated.pop();
        }
        return updated;
      });
      sendMessage(lastUser.text);
    } else {
      toast.info('No previous message to regenerate');
    }
  }, [messages, sendMessage]);

  const cancelRequest = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      setIsTyping(false);
      toast.info('Request cancelled');
    }
  }, []);

  const saveConversation = useCallback(() => {
    if (!messages.length) {
      toast.info('No conversation to save');
      return;
    }
    const conversationData = {
      botId,
      botName: bot.botName || 'Unknown',
      timestamp: new Date().toISOString(),
      messages,
    };
    const blob = new Blob([JSON.stringify(conversationData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `conversation-${bot.botName || botId}-${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);
    toast.success('Conversation saved');
  }, [messages, botId, bot.botName]);

  const clearConversation = useCallback(async () => {
    const { confirmClearConversation } = await import('../utils/swal');
    const ok = await confirmClearConversation();
    if (!ok) return;
    setMessages([]);
    localStorage.removeItem(`chat_messages_${botId}`);
    toast.success('Conversation cleared');
  }, [botId]);

  const applyPersonality = async (payload) => {
    try {
      const updated = await updateBot(botId, payload);
      setBot(updated);
      setShowPersonality(false);
    } catch (err) {
      toast.error('Failed to update bot personality');
    }
  };

  const changeBot = (nextId) => {
    if (!nextId) return;
    navigate(`/chat/${nextId}`);
  };

  return (
    <div className="page chat-page">
      <div className="chat-picker panel">
        <div>
          <p className="label">Active bot</p>
          <div className="picker-row">
            <select className="input" value={botId || ''} onChange={(e) => changeBot(e.target.value)}>
              <option value="">Choose a bot...</option>
              {botList.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.botName}
                </option>
              ))}
            </select>
            <button className="btn ghost" onClick={() => setTheme(theme === 'light' ? 'dark' : 'light')}>
              {theme === 'light' ? 'Dark' : 'Light'} mode
            </button>
          </div>
          {helper && <p className="muted">{helper}</p>}
        </div>
        <div className="picker-actions">
          <button className="btn ghost" onClick={clearConversation} disabled={!messages.length || isTyping}>
            🗑️ Clear
          </button>
          <button className="btn ghost" onClick={regenerate} disabled={!messages.length || isTyping}>
            🔄 Regenerate
          </button>
          <button className="btn ghost" onClick={saveConversation} disabled={!messages.length}>
            💾 Save
          </button>
        </div>
      </div>
      <div className="chat-layout">
        <aside className="panel side">
          <div className="side-top">
            <div>
              <p className="pill">Documents</p>
              <h3>Attached sources</h3>
            </div>
          </div>
          <div className="doc-list">
            {documents.map((doc) => (
              <div key={doc.id} className={`doc-card status-${doc.status}`}>
                <h4>{doc.name}</h4>
                <p className="muted">
                  {doc.chunks} chunks · {doc.status}
                  {doc.error && ` · ${doc.error}`}
                </p>
              </div>
            ))}
            {!documents.length && <p className="muted">No documents attached yet.</p>}
          </div>
          <BotSettingsPanel bot={bot} onEditPersonality={() => setShowPersonality(true)} />
        </aside>

        <section className="chat-section">
          {isLoading ? (
            <div className="loading-panel panel">
              <div className="loading-spinner"></div>
              <p>Loading bot and documents...</p>
            </div>
          ) : (
            <ChatWindow
              messages={messages}
              isTyping={isTyping}
              onRegenerate={regenerate}
              onSave={saveConversation}
            />
          )}
          {retrievalMeta && retrievalMeta.confidence === 'low' && currentSources.length === 0 && (
            <div className="no-evidence-banner panel">
              <p>⚠️ No evidence found. The bot cannot answer this question from the uploaded documents.</p>
              <p className="muted">Try: uploading more documents, reprocessing with deeper analysis, or rephrasing your question.</p>
            </div>
          )}
          {currentSources.length > 0 && (
            <div className="sources-panel panel">
              <h4>Sources ({currentSources.length})</h4>
              {retrievalMeta && (
                <p className="muted">
                  {retrievalMeta.retrievalMode === 'hierarchical' && retrievalMeta.sectionsUsed.length > 0 && (
                    <>Sections: {retrievalMeta.sectionsUsed.slice(0, 3).join(', ')} · </>
                  )}
                  Confidence: {retrievalMeta.confidence}
                </p>
              )}
              <div className="sources-list">
                {currentSources.map((src, idx) => (
                  <div key={idx} className="source-item">
                    {src.sectionTitle && <span className="source-section">{src.sectionTitle}</span>}
                    <p className="source-snippet">{src.snippet}</p>
                    <small className="muted">Chunk {src.chunk_id} · Score: {src.score?.toFixed(2) || 'N/A'}</small>
                  </div>
                ))}
              </div>
            </div>
          )}
          <div className="input-row panel premium-input">
            <div className="input-wrapper">
              <input
                ref={inputRef}
                className="input premium-input-field"
                placeholder="Ask something grounded in your docs... (Press Enter to send, Esc to clear)"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    sendMessage(input);
                  }
                }}
                disabled={isTyping || isLoading}
              />
              {isTyping && (
                <button className="cancel-btn" onClick={cancelRequest} title="Cancel request">
                  ✕
                </button>
              )}
            </div>
            <button 
              className="btn send-btn" 
              onClick={() => sendMessage(input)}
              disabled={!input.trim() || isTyping || isLoading}
            >
              {isTyping ? '⏳' : '➤'}
            </button>
          </div>
          {error && (
            <div className="error-banner panel">
              <p>⚠️ {error}</p>
            </div>
          )}
        </section>
      </div>
      <PersonalityModal
        open={showPersonality}
        bot={bot}
        onClose={() => setShowPersonality(false)}
        onSave={applyPersonality}
      />
    </div>
  );
}

export default ChatPage;
