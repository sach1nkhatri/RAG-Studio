const express = require('express');
const Bot = require('../models/Bot');
const { authenticate } = require('./authRoutes');

const router = express.Router();

// All bot routes require authentication
router.use(authenticate);

router.post('/bots', async (req, res) => {
  try {
    const botData = { ...req.body, userId: req.user._id.toString() };
    const bot = await Bot.create(botData);
    res.status(201).json(bot);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

router.get('/bots/:id', async (req, res) => {
  try {
    const bot = await Bot.findOne({ _id: req.params.id, userId: req.user._id.toString() });
    if (!bot) return res.status(404).json({ error: 'Bot not found' });
    res.json(bot);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

router.get('/bots', async (req, res) => {
  try {
    const bots = await Bot.find({ userId: req.user._id.toString() }).sort({ createdAt: -1 });
    res.json(bots);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

router.put('/bots/:id', async (req, res) => {
  try {
    const bot = await Bot.findOne({ _id: req.params.id, userId: req.user._id.toString() });
    if (!bot) return res.status(404).json({ error: 'Bot not found' });
    const updated = await Bot.findByIdAndUpdate(req.params.id, req.body || {}, { new: true });
    res.json(updated);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

router.delete('/bots/:id', async (req, res) => {
  try {
    const bot = await Bot.findOne({ _id: req.params.id, userId: req.user._id.toString() });
    if (!bot) return res.status(404).json({ error: 'Bot not found' });
    await Bot.findByIdAndDelete(req.params.id);
    res.json({ message: 'Bot deleted successfully' });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

module.exports = router;
