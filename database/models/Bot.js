const mongoose = require('mongoose');

const BotSchema = new mongoose.Schema(
  {
    botName: { type: String, required: true },
    scope: { type: String, default: '' },  // User-defined: what this bot does (e.g. "Sales data for Clipper and Scissors salon")
    userId: { type: String, default: 'demo-user' },
    tone: { type: String, default: 'neutral' },
    personality: { type: String, default: 'balanced' },
    allowedTopics: [{ type: String }],
    forbiddenTopics: [{ type: String }],
    responseLength: { type: String, default: 'medium' },
    temperature: { type: Number, default: 0.4 },
    top_p: { type: Number, default: 0.95 },
    systemPrompt: { type: String, default: '' },
    documents: [{ type: String }],
    faissIndexPath: { type: String, default: '' },
    rules: { type: String, default: '' },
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

module.exports = mongoose.model('Bot', BotSchema);
