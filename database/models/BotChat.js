const mongoose = require('mongoose');

const MessageSchema = new mongoose.Schema(
  {
    role: { type: String, required: true, enum: ['user', 'assistant'] },
    text: { type: String, required: true, default: '' },
    sources: { type: Array, default: [] },
  },
  { _id: false }
);

const BotChatSchema = new mongoose.Schema(
  {
    botId: { type: mongoose.Schema.Types.ObjectId, ref: 'Bot', required: true },
    userId: { type: String, required: true },
    messages: [MessageSchema],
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
  }
);

BotChatSchema.index({ botId: 1, userId: 1 }, { unique: true });

module.exports = mongoose.model('BotChat', BotChatSchema);
