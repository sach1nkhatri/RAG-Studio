try { require('dotenv').config(); } catch (_) { /* dotenv optional */ }
const express = require('express');
const cors = require('cors');
const morgan = require('morgan');
const mongoose = require('mongoose');

const botRoutes = require('./routes/botRoutes');
const docRoutes = require('./routes/docRoutes');
const chatRoutes = require('./routes/chatRoutes');
const ingestionJobRoutes = require('./routes/ingestionJobRoutes');
const { router: authRoutes } = require('./routes/authRoutes');

const app = express();
app.use(cors());
app.use(express.json({ limit: '10mb' }));
app.use(morgan('tiny'));

app.use('/auth', authRoutes);
// Health must be public (no auth, no service key) so frontend and backend can check DB availability
app.get('/health', (_req, res) => res.json({ status: 'ok' }));
app.use(botRoutes);
app.use(chatRoutes);
app.use(docRoutes);
app.use(ingestionJobRoutes);

const PORT = process.env.PORT || 4000;
// Use MONGO_URI to choose which MongoDB database to use. The DB name is the path after the host (e.g. /rag_studio).
// Example: mongodb://localhost:27017/rag_studio  → uses database "rag_studio". MongoDB creates it on first write.
const MONGO_URI = process.env.MONGO_URI || 'mongodb://localhost:27017/rag';

mongoose
  .connect(MONGO_URI)
  .then(() => {
    const dbName = mongoose.connection.db?.databaseName || 'unknown';
    console.log('Mongo connected to database:', dbName);
    app.listen(PORT, () => {
      console.log(`Database service listening on :${PORT}`);
    });
  })
  .catch((err) => {
    console.error('Mongo connection failed', err);
    process.exit(1);
  });
