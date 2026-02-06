const mongoose = require('mongoose');

const IngestionJobSchema = new mongoose.Schema(
  {
    jobId: { type: String, required: true, unique: true },
    botId: { type: String, required: true },
    documentId: { type: String, required: true },
    filename: { type: String, required: true },
    fileType: { type: String, default: '' },
    fileSize: { type: Number, default: 0 },
    computeMode: { type: String, enum: ['fast', 'balanced', 'deep'], default: 'fast' },
    status: {
      type: String,
      enum: ['queued', 'running', 'paused', 'failed', 'completed', 'canceled'],
      default: 'queued',
    },
    currentStage: {
      type: String,
      enum: ['extract', 'clean', 'chunk', 'embed', 'index', 'summarize', 'topics', 'finalize'],
      default: 'extract',
    },
    stageProgress: {
      type: mongoose.Schema.Types.Mixed,
      default: () => ({}),
    },
    artifacts: {
      indexPath: { type: String, default: '' },
      metaPath: { type: String, default: '' },
      summaryPath: { type: String, default: '' },
      topicsPath: { type: String, default: '' },
      outlinePath: { type: String, default: '' },
    },
    metrics: {
      chunks: { type: Number, default: 0 },
      tokensEstimated: { type: Number, default: 0 },
      embedCalls: { type: Number, default: 0 },
      durationMs: { type: Number, default: 0 },
    },
  },
  {
    timestamps: true,
    toJSON: {
      virtuals: true,
      versionKey: false,
      transform: (_doc, ret) => {
        ret.id = ret._id.toString();
        delete ret._id;
        return ret;
      },
    },
    toObject: {
      virtuals: true,
      versionKey: false,
      transform: (_doc, ret) => {
        ret.id = ret._id.toString();
        delete ret._id;
        return ret;
      },
    },
  }
);

module.exports = mongoose.model('IngestionJob', IngestionJobSchema);
