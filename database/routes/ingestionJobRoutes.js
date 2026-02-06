const express = require('express');
const IngestionJob = require('../models/IngestionJob');
const Bot = require('../models/Bot');
const { authenticate } = require('./authRoutes');

const router = express.Router();

// Ingestion job routes require JWT authentication
router.use(authenticate);

// Middleware to verify bot ownership
const verifyBotOwnership = async (req, res, next) => {
  try {
    const botId = req.body.botId || req.params.botId;
    if (!botId) {
      // For GET /ingestion-jobs/:jobId, check ownership via job
      if (req.params.jobId) {
        const job = await IngestionJob.findOne({ jobId: req.params.jobId });
        if (!job) {
          return res.status(404).json({ error: 'Job not found' });
        }
        const bot = await Bot.findOne({ _id: job.botId, userId: req.user._id.toString() });
        if (!bot) {
          return res.status(403).json({ error: 'Access denied' });
        }
        return next();
      }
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

router.post('/ingestion-jobs', verifyBotOwnership, async (req, res) => {
  try {
    const job = await IngestionJob.create(req.body || {});
    res.status(201).json(job);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

router.get('/ingestion-jobs/:jobId', verifyBotOwnership, async (req, res) => {
  try {
    const job = await IngestionJob.findOne({ jobId: req.params.jobId });
    if (!job) return res.status(404).json({ error: 'Job not found' });
    res.json(job);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

router.get('/ingestion-jobs/bot/:botId', verifyBotOwnership, async (req, res) => {
  try {
    const jobs = await IngestionJob.find({ botId: req.params.botId }).sort({ createdAt: -1 });
    res.json(jobs);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

router.put('/ingestion-jobs/:jobId', verifyBotOwnership, async (req, res) => {
  try {
    const updated = await IngestionJob.findOneAndUpdate(
      { jobId: req.params.jobId },
      req.body || {},
      { new: true }
    );
    if (!updated) return res.status(404).json({ error: 'Job not found' });
    res.json(updated);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

router.delete('/ingestion-jobs/:jobId', verifyBotOwnership, async (req, res) => {
  try {
    const deleted = await IngestionJob.findOneAndDelete({ jobId: req.params.jobId });
    if (!deleted) return res.status(404).json({ error: 'Job not found' });
    res.json({ ok: true });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

module.exports = router;
