#!/bin/bash

# Script to view PrivateLLM database contents
# Usage: ./view_database.sh

DB_PATH="privatellm.db"

echo "========================================="
echo "   PrivateLLM Database Viewer"
echo "========================================="
echo ""

# Check if database exists
if [ ! -f "$DB_PATH" ]; then
    echo "❌ Database not found: $DB_PATH"
    echo "Make sure the backend has been run at least once."
    exit 1
fi

echo "✅ Database found: $DB_PATH"
echo ""

# Show tables
echo "📋 Tables in database:"
sqlite3 $DB_PATH ".tables"
echo ""

# Show messages count
echo "📊 Statistics:"
MSG_COUNT=$(sqlite3 $DB_PATH "SELECT COUNT(*) FROM messages;")
AUDIT_COUNT=$(sqlite3 $DB_PATH "SELECT COUNT(*) FROM audit_log;")
echo "  - Total messages: $MSG_COUNT"
echo "  - Total audit logs: $AUDIT_COUNT"
echo ""

# Show encrypted messages
echo "🔒 Encrypted Messages (showing first 3):"
echo "----------------------------------------"
sqlite3 -header -column $DB_PATH "SELECT
    id,
    substr(user_message_encrypted, 1, 50) || '...' as encrypted_user_msg,
    substr(llm_response_encrypted, 1, 50) || '...' as encrypted_llm_response,
    timestamp
FROM messages
ORDER BY timestamp DESC
LIMIT 3;"
echo ""

# Show recent audit logs
echo "📝 Recent Audit Logs (last 10):"
echo "----------------------------------------"
sqlite3 -header -column $DB_PATH "SELECT
    id,
    action,
    substr(details, 1, 40) as details,
    timestamp
FROM audit_log
ORDER BY timestamp DESC
LIMIT 10;"
echo ""

# Show database schema
echo "🗂️  Database Schema:"
echo "----------------------------------------"
sqlite3 $DB_PATH ".schema"
echo ""

echo "========================================="
echo "💡 Tips:"
echo "  - All user messages and LLM responses are encrypted"
echo "  - To see full encrypted text, use: sqlite3 privatellm.db"
echo "  - To decrypt, the backend must be running with the same key"
echo "========================================="
