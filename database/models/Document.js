const mongoose = require('mongoose');

const DocumentSchema = new mongoose.Schema(
  {
    botId: { type: mongoose.Schema.Types.ObjectId, ref: 'Bot', required: true },
    name: { type: String, required: true },
    indexPath: { type: String, default: '' },
    chunks: { type: Number, default: 0 },
    status: { type: String, default: 'processing' },
    error: { type: String, default: '' },
    meta: { type: Object, default: {} },
  },
  {
    timestamps: true,
    toJSON: {
      virtuals: true,
      versionKey: false,
      transform: (_doc, ret) => {
        if (ret.botId && typeof ret.botId === 'object') {
          ret.botId = ret.botId.toString();
        }
        ret.id = ret._id.toString();
        delete ret._id;
        return ret;
      },
    },
    toObject: {
      virtuals: true,
      versionKey: false,
      transform: (_doc, ret) => {
        if (ret.botId && typeof ret.botId === 'object') {
          ret.botId = ret.botId.toString();
        }
        ret.id = ret._id.toString();
        delete ret._id;
        return ret;
      },
    },
  }
);

module.exports = mongoose.model('Document', DocumentSchema);
