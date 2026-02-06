import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import ChatWindow from '../components/ChatWindow';
import BotSettingsPanel from '../components/BotSettingsPanel';
import PersonalityModal from '../components/PersonalityModal';
import { getBot, listDocuments, listBots, streamQuery, updateBot, getBotChat, saveBotChat } from '../../api/ragService';
import { confirmClearConversation } from '../../utils/swal';
import '../css/ChatPage.css';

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
  const [helper, setHelper] = useState('Select a bot to start chatting.');

  useEffect(() => {
    listBots().then(setBotList).catch(() => setBotList([]));
  }, []);

  useEffect(() => {
    if (!botId) {
      setBot({});
      setDocuments([]);
      setMessages([]);
      return;
    }
    getBot(botId)
      .then(setBot)
      .catch(() => {
        setBot({});
        setHelper('Could not load bot details. Ensure the database service is running.');
      });
    listDocuments(botId)
      .then(setDocuments)
      .catch(() => setDocuments([]));
    getBotChat(botId)
      .then((data) => setMessages(Array.isArray(data) ? data : (data?.messages || [])))
      .catch(() => setMessages([]));
    setHelper('');
  }, [botId]);

  const sendMessage = async (text) => {
    if (!botId) {
      setHelper('Choose a bot before sending a question.');
      return;
    }
    if (!text) return;
    const userMsg = { role: 'user', text };
    const assistantMsg = { role: 'assistant', text: '', sources: [] };
    setMessages((prev) => [...prev, userMsg, assistantMsg]);
    setInput('');
    setIsTyping(true);

    try {
      await streamQuery(
        {
          query: text,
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
              updated[aiIndex] = { ...updated[aiIndex], sources: evt.sources || [] };
            }
            if (evt.type === 'token') {
              updated[aiIndex] = { ...updated[aiIndex], text: (updated[aiIndex].text || '') + evt.text };
            }
            if (evt.type === 'done') {
              setIsTyping(false);
              if (botId) saveBotChat(botId, updated).catch(() => {});
            }
            return updated;
          });
        }
      );
    } catch (err) {
      setMessages((prev) => {
        const next = [...prev, { role: 'assistant', text: 'Error fetching response.' }];
        if (botId) saveBotChat(botId, next).catch(() => {});
        return next;
      });
    } finally {
      setIsTyping(false);
    }
  };

  const regenerate = () => {
    const lastUser = [...messages].reverse().find((m) => m.role === 'user');
    if (lastUser) sendMessage(lastUser.text);
  };


  const applyPersonality = async (payload) => {
    const updated = await updateBot(botId, payload);
    setBot(updated);
    setShowPersonality(false);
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
          </div>
          {helper && <p className="muted">{helper}</p>}
        </div>
        <div className="picker-actions">
          <button
            className="btn ghost"
            onClick={async () => {
              const ok = await confirmClearConversation();
              if (!ok) return;
              setMessages([]);
              if (botId) saveBotChat(botId, []).catch(() => {});
            }}
            disabled={!messages.length}
          >
            Clear conversation
          </button>
          <button className="btn ghost" onClick={() => regenerate()} disabled={!messages.length}>
            Regenerate last answer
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
          <ChatWindow
            messages={messages}
            isTyping={isTyping}
            onRegenerate={regenerate}
          />
          <div className="input-row panel">
            <input
              className="input"
              placeholder="Ask something grounded in your docs..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && sendMessage(input)}
            />
            <button className="btn" onClick={() => sendMessage(input)}>Send</button>
          </div>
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

