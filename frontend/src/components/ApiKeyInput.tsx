/**
 * API Key Input Component
 *
 * Handles API key input and storage in localStorage.
 */

import { useState, useEffect } from 'react';

const API_KEY_STORAGE = 'ai-doc-assistant-api-key';

interface ApiKeyInputProps {
  onApiKeySet: (apiKey: string) => void;
}

export default function ApiKeyInput({ onApiKeySet }: ApiKeyInputProps) {
  const [apiKey, setApiKey] = useState('');
  const [isEditing, setIsEditing] = useState(false);

  useEffect(() => {
    const stored = localStorage.getItem(API_KEY_STORAGE);
    if (stored) {
      setApiKey(stored);
      onApiKeySet(stored);
    } else {
      setIsEditing(true);
    }
  }, [onApiKeySet]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (apiKey.trim()) {
      localStorage.setItem(API_KEY_STORAGE, apiKey.trim());
      onApiKeySet(apiKey.trim());
      setIsEditing(false);
    }
  };

  const handleClear = () => {
    localStorage.removeItem(API_KEY_STORAGE);
    setApiKey('');
    setIsEditing(true);
    onApiKeySet('');
  };

  if (!isEditing && apiKey) {
    return (
      <div className="api-key-display">
        <span className="api-key-badge">
          API Key: ••••••••{apiKey.slice(-4)}
        </span>
        <button
          type="button"
          className="api-key-change-btn"
          onClick={() => setIsEditing(true)}
        >
          Change
        </button>
        <button
          type="button"
          className="api-key-change-btn api-key-clear-btn"
          onClick={handleClear}
        >
          Clear
        </button>
      </div>
    );
  }

  return (
    <form className="api-key-form" onSubmit={handleSubmit}>
      <input
        type="password"
        value={apiKey}
        onChange={(e) => setApiKey(e.target.value)}
        placeholder="Enter your API key"
        className="api-key-input"
      />
      <button type="submit" className="api-key-submit" disabled={!apiKey.trim()}>
        Set API Key
      </button>
    </form>
  );
}

export function clearApiKey(): void {
  localStorage.removeItem(API_KEY_STORAGE);
}

export function getApiKey(): string | null {
  return localStorage.getItem(API_KEY_STORAGE);
}
