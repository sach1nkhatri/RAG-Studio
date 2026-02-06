import { backendClient, dbClient } from './client';

export const uploadDocument = async (file, botId, onUploadProgress) => {
  const form = new FormData();
  form.append('file', file);
  form.append('botId', botId);
  form.append('jobId', `${botId}-${Date.now()}`);

  const resp = await backendClient.post('/vectorize', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress,
  });
  return resp.data;
};

export const startIngestion = async (file, botId, computeMode = 'fast') => {
  const form = new FormData();
  form.append('file', file);
  form.append('botId', botId);
  form.append('computeMode', computeMode);
  const resp = await backendClient.post('/ingest/start', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return resp.data;
};

export const getIngestionStatus = async (jobId) => {
  const resp = await backendClient.get(`/ingest/status/${jobId}`);
  return resp.data;
};

export const retryIngestion = async (jobId) => {
  const resp = await backendClient.post(`/ingest/retry/${jobId}`);
  return resp.data;
};

export const cancelIngestion = async (jobId) => {
  const resp = await backendClient.post(`/ingest/cancel/${jobId}`);
  return resp.data;
};

export const createBot = async (payload) => {
  const resp = await dbClient.post('/bots', payload);
  return resp.data;
};

export const updateBot = async (id, payload) => {
  const resp = await dbClient.put(`/bots/${id}`, payload);
  return resp.data;
};

export const getBot = async (id) => {
  const resp = await dbClient.get(`/bots/${id}`);
  return resp.data;
};

export const listBots = async () => {
  const resp = await dbClient.get('/bots');
  return resp.data;
};

export const deleteBot = async (id) => {
  const resp = await dbClient.delete(`/bots/${id}`);
  return resp.data;
};

export const listDocuments = async (botId) => {
  const resp = await dbClient.get(`/documents/bot/${botId}`);
  return resp.data;
};

export const updateDocument = async (id, payload) => {
  const resp = await dbClient.put(`/documents/${id}`, payload);
  return resp.data;
};

export const deleteDocument = async (id) => {
  const resp = await dbClient.delete(`/documents/${id}`);
  return resp.data;
};

export const streamQuery = async (body, onEvent) => {
  const headers = { 'Content-Type': 'application/json' };
  const token = localStorage.getItem('token');
  if (token) headers['Authorization'] = `Bearer ${token}`;

  const resp = await fetch((import.meta.env.VITE_BACKEND_URL || 'http://localhost:5001') + '/query', {
    method: 'POST',
    headers,
    body: JSON.stringify(body),
  });
  if (!resp.ok || !resp.body) {
    throw new Error('Query failed');
  }
  const reader = resp.body.getReader();
  const decoder = new TextDecoder('utf-8');
  let buffer = '';

  const pump = async () => {
    const { done, value } = await reader.read();
    if (done) return;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split('\n\n');
    buffer = parts.pop() || '';
    for (const part of parts) {
      if (part.startsWith('data:')) {
        const jsonStr = part.replace(/^data:\s*/, '');
        if (jsonStr === '[DONE]') continue;
        try {
          const evt = JSON.parse(jsonStr);
          onEvent(evt);
        } catch {
          // ignore malformed chunk
        }
      }
    }
    return pump();
  };

  await pump();
};

export const getBackendHealth = async (deep = false) => {
  const url = deep ? '/health?deep=true' : '/health';
  const resp = await backendClient.get(url);
  return resp.data;
};

export const getDbHealth = async () => {
  const resp = await dbClient.get('/health');
  return resp.data;
};

export const getBotChat = async (botId) => {
  const resp = await dbClient.get(`/bots/${botId}/chat`);
  return resp.data;
};

export const saveBotChat = async (botId, messages) => {
  const resp = await dbClient.put(`/bots/${botId}/chat`, { messages });
  return resp.data;
};

export const deleteAccount = async () => {
  const resp = await dbClient.delete('/auth/me');
  return resp.data;
};

export const getDocumentArtifacts = async (documentId) => {
  const resp = await backendClient.get(`/documents/${documentId}/artifacts`);
  return resp.data;
};

export const reprocessDocument = async (documentId, computeMode) => {
  const resp = await backendClient.post(`/documents/${documentId}/reprocess`, {
    computeMode,
  });
  return resp.data;
};
