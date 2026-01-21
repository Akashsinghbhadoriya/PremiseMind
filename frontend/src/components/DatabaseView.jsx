import { useState, useEffect } from 'react';

function DatabaseView({ customerId }) {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [expandedRows, setExpandedRows] = useState(new Set());

  useEffect(() => {
    fetchData();
  }, [customerId]);

  const fetchData = async () => {
    setLoading(true);
    try {
      const response = await fetch(`/api/database?customer_id=${customerId}`);
      const result = await response.json();
      setData(result);
    } catch (err) {
      console.error('Error fetching database:', err);
    } finally {
      setLoading(false);
    }
  };

  const toggleRow = (id) => {
    const newExpanded = new Set(expandedRows);
    if (newExpanded.has(id)) {
      newExpanded.delete(id);
    } else {
      newExpanded.add(id);
    }
    setExpandedRows(newExpanded);
  };

  const formatTimestamp = (timestamp) => {
    const date = new Date(timestamp);
    return date.toLocaleString();
  };

  return (
    <div className="database-view">
      <div className="database-header">
        <div>
          <h3>💾 Database Storage View</h3>
          <p className="database-subtitle">Raw encrypted data as stored in SQLite</p>
        </div>
        <button onClick={fetchData} disabled={loading}>
          {loading ? 'Refreshing...' : 'Refresh'}
        </button>
      </div>

      <div className="database-table-wrapper">
        {data.length === 0 ? (
          <div className="empty-state">
            <p>No messages in database yet</p>
          </div>
        ) : (
          <table className="database-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>User Message (Encrypted)</th>
                <th>LLM Response (Encrypted)</th>
                <th>Timestamp</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {data.map((row) => (
                <tr key={row.id}>
                  <td className="db-id">{row.id}</td>
                  <td className="db-encrypted">
                    <div className="encrypted-preview">
                      {expandedRows.has(row.id)
                        ? row.user_message_encrypted
                        : row.user_message_encrypted.substring(0, 40) + '...'}
                    </div>
                  </td>
                  <td className="db-encrypted">
                    <div className="encrypted-preview">
                      {expandedRows.has(row.id)
                        ? row.llm_response_encrypted
                        : row.llm_response_encrypted.substring(0, 40) + '...'}
                    </div>
                  </td>
                  <td className="db-timestamp">{formatTimestamp(row.timestamp)}</td>
                  <td>
                    <button
                      className="expand-button"
                      onClick={() => toggleRow(row.id)}
                    >
                      {expandedRows.has(row.id) ? 'Collapse' : 'Expand'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="database-info">
        <p><strong>🔒 What you're seeing:</strong> This is the actual encrypted data stored in the privatellm.db SQLite database. All messages are encrypted with AES-256 before storage.</p>
        <p><strong>💡 Note:</strong> Without the encryption key (stored in memory), this data cannot be decrypted. Click "Expand" to see the full encrypted strings.</p>
      </div>
    </div>
  );
}

export default DatabaseView;
