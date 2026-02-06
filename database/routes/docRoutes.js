const express = require('express');
const Document = require('../models/Document');
const Bot = require('../models/Bot');
const { authenticate } = require('./authRoutes');

const router = express.Router();

// Document routes require JWT authentication and verify bot ownership
router.use(authenticate);

// Middleware to verify bot ownership
const verifyBotOwnership = async (req, res, next) => {
  try {
    const botId = req.body.botId || req.params.botId;
    if (!botId) {
      return res.status(400).json({ error: 'Missing botId' });
    }
    const bot = await Bot.findOne({ _id: botId, userId: req.user._id.toString() });
    if (!bot) {
      return res.status(403).json({ error: 'Bot not found or access denied' });
    }
    req.bot = bot;
    next();
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
};

router.post('/documents', verifyBotOwnership, async (req, res) => {
  try {
    const doc = await Document.create(req.body || {});
    res.status(201).json(doc);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// GET documents by botId - must come before /documents/:id to avoid route conflict
router.get('/documents/bot/:botId', verifyBotOwnership, async (req, res) => {
  try {
    const docs = await Document.find({ botId: req.params.botId }).sort({ createdAt: -1 });
    res.json(docs);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// GET single document by ID (for backend to verify document exists)
router.get('/documents/:id', async (req, res) => {
  try {
    const doc = await Document.findById(req.params.id);
    if (!doc) return res.status(404).json({ error: 'Document not found' });
    
    // Verify bot ownership via JWT
    const bot = await Bot.findOne({ _id: doc.botId, userId: req.user._id.toString() });
    if (!bot) {
      return res.status(403).json({ error: 'Access denied' });
    }
    
    res.json(doc);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

router.put('/documents/:id', async (req, res) => {
  try {
    const doc = await Document.findById(req.params.id);
    if (!doc) return res.status(404).json({ error: 'Document not found' });
    
    // Verify bot ownership
    const bot = await Bot.findOne({ _id: doc.botId, userId: req.user._id.toString() });
    if (!bot) {
      return res.status(403).json({ error: 'Access denied' });
    }
    
    const updated = await Document.findByIdAndUpdate(req.params.id, req.body || {}, { new: true });
    res.json(updated);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

router.delete('/documents/:id', async (req, res) => {
  try {
    const doc = await Document.findById(req.params.id);
    if (!doc) return res.status(404).json({ error: 'Document not found' });
    
    // Verify bot ownership
    const bot = await Bot.findOne({ _id: doc.botId, userId: req.user._id.toString() });
    if (!bot) {
      return res.status(403).json({ error: 'Access denied' });
    }
    
    const deleted = await Document.findByIdAndDelete(req.params.id);
    res.json({ ok: true });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

module.exports = router;
