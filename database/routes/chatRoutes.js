const express = require('express');
const BotChat = require('../models/BotChat');
const Bot = require('../models/Bot');
const { authenticate } = require('./authRoutes');

const router = express.Router();
router.use(authenticate);

// GET chat for a bot
router.get('/bots/:botId/chat', async (req, res) => {
  try {
    const { botId } = req.params;
    const userId = req.user._id.toString();
    const bot = await Bot.findOne({ _id: botId, userId });
    if (!bot) return res.status(404).json({ error: 'Bot not found' });
    const chat = await BotChat.findOne({ botId, userId });
    res.json(chat ? chat.messages : []);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// PUT chat for a bot (replace messages)
router.put('/bots/:botId/chat', async (req, res) => {
  try {
    const { botId } = req.params;
    const { messages } = req.body;
    const userId = req.user._id.toString();
    const bot = await Bot.findOne({ _id: botId, userId });
    if (!bot) return res.status(404).json({ error: 'Bot not found' });
    const chat = await BotChat.findOneAndUpdate(
      { botId, userId },
      { messages: Array.isArray(messages) ? messages : [] },
      { new: true, upsert: true }
    );
    res.json(chat.messages);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

module.exports = router;
