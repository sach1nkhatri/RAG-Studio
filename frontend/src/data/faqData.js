/**
 * FAQ data for the Help and FAQ page.
 * No emojis per design requirements.
 */

export const faqCategories = [
  {
    id: 'getting-started',
    title: 'Getting Started',
    items: [
      {
        q: 'What is RAG Studio?',
        a: 'RAG Studio is a document AI assistant that lets you upload documents, create bots, and ask questions grounded in your uploaded content. It uses retrieval-augmented generation to answer from your data only.',
      },
      {
        q: 'How do I create my first bot?',
        a: 'Go to Bot setup, click Create bot, give it a name and scope. Then go to Upload docs, select the bot, and upload PDF, Markdown, or text files. Once processing finishes, go to Chat and select the bot to start asking questions.',
      },
      {
        q: 'What file types are supported?',
        a: 'Supported formats are PDF, Markdown (.md), plain text (.txt), .rtf, .csv, and .json. Files must be under 25 MB. PDF and text files are extracted and chunked for embedding.',
      },
    ],
  },
  {
    id: 'upload',
    title: 'Upload and Ingestion',
    items: [
      {
        q: 'What happens when I upload a document?',
        a: 'The pipeline extracts text, cleans it, chunks it, generates embeddings via LM Studio, and builds a FAISS index. You can watch progress in real time. The bot learns from the chunks and can answer questions from that content.',
      },
      {
        q: 'What is compute mode (Fast, Balanced, Deep)?',
        a: 'Fast: quick processing, basic indexing. Balanced: section summaries and topics for better retrieval. Deep: full analysis including outline and more artefacts. Deep takes longer but can improve answer quality.',
      },
      {
        q: 'Can I delete a document?',
        a: 'Yes. In the Upload page, under Uploaded documents, use the delete action on a document. This removes it from the dashboard. Vector data may remain until the index is rebuilt; the document will no longer appear in the list.',
      },
      {
        q: 'What if ingestion fails?',
        a: 'Check that LM Studio is running and the embedding model is loaded. Ensure the database service is reachable. You can retry failed jobs from the job card. If it keeps failing, check the backend logs for details.',
      },
    ],
  },
  {
    id: 'chat',
    title: 'Chat and Queries',
    items: [
      {
        q: 'How does the chat work?',
        a: 'You select a bot, type a question, and the system retrieves relevant chunks from the index, builds a prompt with that context, and streams the answer from the LLM. Answers are grounded in your documents only.',
      },
      {
        q: 'Why does it say it cannot find relevant information?',
        a: 'The question may not match the uploaded content, or the documents may not cover that topic. Try rephrasing, uploading more documents, or using a deeper compute mode when reprocessing.',
      },
      {
        q: 'Is my chat history saved?',
        a: 'Yes. Chat messages are stored per bot and persist across sessions. You can clear a conversation manually; cleared chats are also saved.',
      },
      {
        q: 'What is Regenerate?',
        a: 'Regenerate resends your last question and fetches a new answer. Useful if the previous response was unsatisfactory or you want a different phrasing.',
      },
    ],
  },
  {
    id: 'technical',
    title: 'Technical',
    items: [
      {
        q: 'What is LM Studio?',
        a: 'LM Studio is a local LLM server. RAG Studio uses it for embeddings (to vectorise text) and for chat completion (to generate answers). You must run LM Studio with the required models loaded.',
      },
      {
        q: 'What is FAISS?',
        a: 'FAISS is a library for similarity search. RAG Studio uses it to find chunks that best match your question so only relevant context is sent to the LLM.',
      },
      {
        q: 'Where is my data stored?',
        a: 'Document metadata, bots, and users are stored in MongoDB. Extracted text, chunks, embeddings, and FAISS indexes are stored on disk in the backend data directory. Chat history is stored in MongoDB per bot.',
      },
      {
        q: 'Why is the health banner showing warnings?',
        a: 'The app checks that the database service and LM Studio are reachable. If either is down or LM Studio models are not loaded, a warning appears. Start the services and load the models to clear it.',
      },
    ],
  },
  {
    id: 'account',
    title: 'Account and Settings',
    items: [
      {
        q: 'How do I change my theme?',
        a: 'Go to Settings, under Appearance choose Light or Dark. The preference is saved to your account.',
      },
      {
        q: 'What does Delete all documents do?',
        a: 'It deletes all documents for all your bots. You must type CONFIRM to proceed. This action cannot be undone.',
      },
      {
        q: 'What does Delete account do?',
        a: 'It permanently deletes your account, all bots, and all documents. You must type CONFIRM. You will need to register again to use the app.',
      },
    ],
  },
];
