import { useState } from 'react';

function EncryptionDemo({ encryptionData }) {
  const [showFullEncrypted, setShowFullEncrypted] = useState(false);

  if (!encryptionData) {
    return (
      <div className="encryption-demo">
        <h3>🔒 Encryption Demo</h3>
        <p className="info-text">Send a message to see encryption in action</p>

        <div className="encryption-info">
          <h4>How Encryption Works:</h4>
          <ul>
            <li><strong>Algorithm:</strong> AES-256 (Fernet)</li>
            <li><strong>Key:</strong> Generated on server start (in-memory)</li>
            <li><strong>Process:</strong> Your message → Encrypted → Stored in SQLite</li>
            <li><strong>Security:</strong> Database contains only encrypted data</li>
          </ul>
        </div>
      </div>
    );
  }

  return (
    <div className="encryption-demo">
      <h3>🔒 Encryption Demo</h3>
      <div className="encryption-status">
        <span className="status-badge">✓ Data Encrypted with AES-256</span>
      </div>

      <div className="encryption-columns">
        <div className="encryption-column">
          <div className="column-header">Original Message</div>
          <div className="column-content">{encryptionData.original}</div>
        </div>

        <div className="encryption-column encrypted">
          <div className="column-header">
            Encrypted (How it's stored in DB)
            <button
              className="toggle-button"
              onClick={() => setShowFullEncrypted(!showFullEncrypted)}
            >
              {showFullEncrypted ? 'Show Less' : 'Show Full'}
            </button>
          </div>
          <div className="column-content encrypted-text">
            {showFullEncrypted
              ? encryptionData.encrypted
              : encryptionData.encrypted.substring(0, 50) + '...'}
          </div>
        </div>

        <div className="encryption-column">
          <div className="column-header">Decrypted (Proof it works)</div>
          <div className="column-content">{encryptionData.decrypted}</div>
        </div>
      </div>

      <div className="encryption-info">
        <p><strong>🔐 Backend Storage:</strong> All messages are encrypted before being stored in the SQLite database. The encrypted text above is exactly what's stored in the database.</p>
        <p><strong>🔑 Key Management:</strong> The encryption key is generated when the server starts and kept in memory. If you restart the backend, old encrypted data cannot be decrypted (this is a V0 limitation).</p>
      </div>
    </div>
  );
}

export default EncryptionDemo;
