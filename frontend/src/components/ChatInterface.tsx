/**
 * Chat Interface Component
 *
 * Handles user questions and displays AI responses with citations.
 */

import { useState } from 'react';
import { queryDocument } from '../services/api';
import type { AnswerResponse, RetrievedChunk } from '../types';

interface ChatInterfaceProps {
  documentId: string;
}

interface ChatMessage {
  question: string;
  answer: AnswerResponse;
  timestamp: Date;
}

export default function ChatInterface({ documentId: _documentId }: ChatInterfaceProps) {
  // Note: documentId would be used for multi-document support
  void _documentId;
  const [question, setQuestion] = useState('');
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();

    if (!question.trim()) {
      setError('Please enter a question');
      return;
    }

    setIsLoading(true);
    setError(null);

    try {
      const response = await queryDocument({
        question: question.trim(),
        top_k: 5,
      });

      setMessages((prev) => [
        ...prev,
        {
          question: question.trim(),
          answer: response,
          timestamp: new Date(),
        },
      ]);

      setQuestion('');
    } catch (err: unknown) {
      const errorMessage =
        err instanceof Error ? err.message : 'Failed to get answer';
      setError(errorMessage);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="chat-interface">
      <h2>Ask Questions</h2>

      {/* Question Form */}
      <form className="question-form" onSubmit={handleSubmit}>
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask a question about the document..."
          disabled={isLoading}
        />
        <button type="submit" disabled={isLoading || !question.trim()}>
          {isLoading ? 'Thinking...' : 'Ask'}
        </button>
      </form>

      {/* Error Display */}
      {error && <div className="error-message">{error}</div>}

      {/* Loading State */}
      {isLoading && <div className="loading-message">Analyzing document...</div>}

      {/* Chat History */}
      <div className="chat-history">
        {messages.map((msg, index) => (
          <ChatMessage key={index} message={msg} />
        ))}
      </div>
    </div>
  );
}

function ChatMessage({ message }: { message: ChatMessage }) {
  return (
    <div className="chat-message">
      {/* Question */}
      <div className="message-question">
        <strong>Q:</strong> {message.question}
      </div>

      {/* Answer */}
      <div className="message-answer">
        <strong>A:</strong> {message.answer.answer}
      </div>

      {/* Citations */}
      {message.answer.citations.length > 0 && (
        <div className="message-citations">
          <strong>Sources:</strong>
          <ul>
            {message.answer.citations.map((citation, idx) => (
              <li key={idx}>
                [Page {citation.page_number}]: {citation.text_preview}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Retrieved Chunks (expandable) */}
      {message.answer.sources.length > 0 && (
        <details className="source-chunks">
          <summary>View Retrieved Context</summary>
          {message.answer.sources.map((chunk, idx) => (
            <ChunkCard key={idx} chunk={chunk} />
          ))}
        </details>
      )}
    </div>
  );
}

function ChunkCard({ chunk }: { chunk: RetrievedChunk }) {
  return (
    <div className="chunk-card">
      <div className="chunk-header">
        <span className="chunk-page">Page {chunk.page_number}</span>
        <span className="chunk-score">
          Relevance: {(chunk.similarity_score * 100).toFixed(0)}%
        </span>
      </div>
      <p className="chunk-text">{chunk.text}</p>
    </div>
  );
}
