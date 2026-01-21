import { useState } from 'react';
import ChatInterface from './components/ChatInterface';
import EncryptionDemo from './components/EncryptionDemo';
import AuditLog from './components/AuditLog';
import DatabaseView from './components/DatabaseView';
import './styles.css';

function App() {
  const [activeTab, setActiveTab] = useState('chat');
  const [encryptionData, setEncryptionData] = useState(null);
  const [customerId, setCustomerId] = useState(
    localStorage.getItem('customer_id') || 'demo-customer'
  );

  const handleEncryptionUpdate = (data) => {
    setEncryptionData(data);
  };

  const handleCustomerIdChange = (e) => {
    const newCustomerId = e.target.value;
    setCustomerId(newCustomerId);
    localStorage.setItem('customer_id', newCustomerId);
    // Clear encryption demo when switching customers
    setEncryptionData(null);
  };

  return (
    <div className="app">
      <header className="app-header">
        <h1>🔒 PrivateLLM</h1>
        <p>Local AI Chat with Encryption</p>
      </header>

      <div className="customer-selector">
        <label htmlFor="customer-id">Customer ID:</label>
        <input
          id="customer-id"
          type="text"
          value={customerId}
          onChange={handleCustomerIdChange}
          placeholder="Enter customer ID"
        />
        <span className="customer-info">
          Multi-tenant mode - Data is isolated per customer
        </span>
      </div>

      <nav className="tabs">
        <button
          className={activeTab === 'chat' ? 'tab active' : 'tab'}
          onClick={() => setActiveTab('chat')}
        >
          Chat
        </button>
        <button
          className={activeTab === 'database' ? 'tab active' : 'tab'}
          onClick={() => setActiveTab('database')}
        >
          Database
        </button>
        <button
          className={activeTab === 'audit' ? 'tab active' : 'tab'}
          onClick={() => setActiveTab('audit')}
        >
          Audit Log
        </button>
      </nav>

      <main className="main-content">
        <div className="chat-view" style={{ display: activeTab === 'chat' ? 'grid' : 'none' }}>
          <div className="chat-section">
            <ChatInterface onEncryptionUpdate={handleEncryptionUpdate} customerId={customerId} />
          </div>
          <div className="sidebar">
            <EncryptionDemo encryptionData={encryptionData} />
          </div>
        </div>
        <div style={{ display: activeTab === 'database' ? 'block' : 'none' }}>
          <DatabaseView customerId={customerId} />
        </div>
        <div style={{ display: activeTab === 'audit' ? 'block' : 'none' }}>
          <AuditLog customerId={customerId} />
        </div>
      </main>

      <footer className="app-footer">
        <p>Running locally on your laptop | Ollama (Llama 3.1 8B) | AES-256 Encrypted</p>
      </footer>
    </div>
  );
}

export default App;
