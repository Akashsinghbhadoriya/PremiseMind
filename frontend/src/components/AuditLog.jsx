import { useState, useEffect } from 'react';

function AuditLog({ customerId }) {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(false);

  // Load logs when component mounts or customer changes
  useEffect(() => {
    fetchLogs();
  }, [customerId]);

  const fetchLogs = async () => {
    setLoading(true);
    try {
      const response = await fetch(`/api/audit?customer_id=${customerId}`);
      const data = await response.json();
      setLogs(data);
    } catch (err) {
      console.error('Error fetching audit logs:', err);
    } finally {
      setLoading(false);
    }
  };

  const clearAndRefresh = async () => {
    setLogs([]); // Clear logs first
    await fetchLogs(); // Then fetch new ones
  };

  const formatTimestamp = (timestamp) => {
    const date = new Date(timestamp);
    return date.toLocaleString();
  };

  return (
    <div className="audit-log">
      <div className="audit-header">
        <h3>📋 Audit Log</h3>
        <button onClick={clearAndRefresh} disabled={loading}>
          {loading ? 'Refreshing...' : 'Clear & Refresh'}
        </button>
      </div>

      <div className="audit-table-wrapper">
        {logs.length === 0 ? (
          <div className="empty-state">
            <p>No audit logs yet. Click "Clear & Refresh" to load logs.</p>
          </div>
        ) : (
          <table className="audit-table">
            <thead>
              <tr>
                <th>Timestamp</th>
                <th>Action</th>
                <th>Details</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((log) => (
                <tr key={log.id}>
                  <td className="timestamp">{formatTimestamp(log.timestamp)}</td>
                  <td className="action">{log.action}</td>
                  <td className="details">{log.details || '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

export default AuditLog;
