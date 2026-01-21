import { useState, useEffect, useRef } from 'react';

function ChatInterface({ onEncryptionUpdate, customerId }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const messagesEndRef = useRef(null);

  // Clear messages when customer changes
  useEffect(() => {
    setMessages([]);
  }, [customerId]);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const sendMessage = async () => {
    if (!input.trim()) return;

    setLoading(true);
    setError('');

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Customer-ID': customerId,
        },
        body: JSON.stringify({ message: input }),
      });

      const data = await response.json();

      if (!response.ok) {
        setError(data.error || 'An error occurred');
        setLoading(false);
        return;
      }

      // Update encryption demo in parent
      if (onEncryptionUpdate) {
        onEncryptionUpdate(data.encryption_demo);
      }

      // Add messages to UI
      setMessages([...messages, {
        user_message: input,
        llm_response: data.response,
        timestamp: data.timestamp
      }]);

      setInput('');
    } catch (err) {
      setError('Failed to send message. Is the backend running?');
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div className="chat-interface">
      <div className="chat-messages">
        {messages.length === 0 && (
          <div className="empty-state">
            <p>No messages yet. Start a conversation!</p>
          </div>
        )}

        {messages.map((msg, index) => (
          <div key={index} className="message-pair">
            <div className="message user-message">
              <div className="message-label">You</div>
              <div className="message-content">{msg.user_message}</div>
            </div>
            <div className="message llm-message">
              <div className="message-label">LLM</div>
              <div className="message-content">{msg.llm_response}</div>
            </div>
          </div>
        ))}

        {loading && (
          <div className="message llm-message">
            <div className="message-label">LLM</div>
            <div className="message-content loading">Thinking...</div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {error && (
        <div className="error-message">
          {error}
        </div>
      )}

      <div className="chat-input">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="Type your message..."
          disabled={loading}
          rows="3"
        />
        <button onClick={sendMessage} disabled={loading || !input.trim()}>
          {loading ? 'Sending...' : 'Send'}
        </button>
      </div>
    </div>
  );
}

export default ChatInterface;
