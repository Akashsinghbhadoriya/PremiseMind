# PrivateLLM - V0

A simple local LLM application with chat interface, encryption demo, and audit logging. Runs entirely on your laptop using Ollama.

## Features

- **Chat Interface**: Simple chat with Llama 3.2 3B model
- **Encryption Demo**: Visual display showing AES-256 encryption of messages
- **Audit Log**: Track all actions (messages sent, Ollama calls, data storage)
- **Database View**: See encrypted data as stored in SQLite
- **Multi-Tenant Support**: Isolate data per customer with separate encryption keys
- **Customer-Controlled Encryption**: Customers can provide their own encryption keys (CMEK)
- **Local First**: Runs on localhost or customer infrastructure, no cloud dependencies

## Tech Stack

- **Frontend**: React + Vite
- **Backend**: Python Flask
- **Database**: SQLite
- **LLM**: Ollama (Llama 3.1 8B)
- **Encryption**: AES-256 using Python cryptography

## Prerequisites

Before you begin, make sure you have:

1. **Ollama** installed ([https://ollama.ai](https://ollama.ai))
2. **Python 3.9+** (`python3 --version`)
3. **Node.js 18+** (`node --version`)

## Installation

### 1. Install Ollama and Download Model

```bash
# Download and install Ollama from https://ollama.ai
# Then pull the Llama 3.1 8B model
ollama pull llama3.1:8b
```

### 2. Setup Backend

```bash
cd /Users/akashsingh/Desktop/Privatellm/backend

# Create Python virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Setup Frontend

```bash
cd /Users/akashsingh/Desktop/Privatellm/frontend

# Install dependencies
npm install
```

## Running the Application

You need to run 3 things in separate terminals:

### Terminal 1: Start Ollama

```bash
ollama run llama3.1:8b
```

Keep this running. You should see "Send a message (/? for help)".

### Terminal 2: Start Backend

```bash
cd /Users/akashsingh/Desktop/Privatellm/backend
source venv/bin/activate
python app.py
```

You should see:
```
Initializing PrivateLLM Backend...
Encryption key generated (in-memory for V0)
Database initialized successfully
Backend ready on http://127.0.0.1:5000
```

### Terminal 3: Start Frontend

```bash
cd /Users/akashsingh/Desktop/Privatellm/frontend
npm run dev
```

You should see:
```
VITE v5.x.x  ready in xxx ms
➜  Local:   http://localhost:5173/
```

### Access the Application

Open your browser and go to: **http://localhost:5173**

## Multi-Tenant Mode

PrivateLLM supports multi-tenant architecture with customer-isolated data and encryption keys.

### Quick Start (Frontend)

1. Open the application at http://localhost:5173
2. Enter a customer ID in the "Customer ID" input field (e.g., `acme-corp`)
3. Start chatting - your data is automatically isolated per customer

### Customer-Controlled Encryption Keys

Customers can provide their own encryption keys:

**Option 1: Environment Variables (Recommended)**

```bash
# Generate a key
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

# Create backend/.env file
cat > backend/.env << EOF
CUSTOMER_ACME_CORP_KEY=<your-generated-key>
CUSTOMER_WIDGETS_INC_KEY=<another-generated-key>
EOF

# Restart backend to load keys
```

**Option 2: API Registration**

```bash
# Register customer with API
curl -X POST http://localhost:5001/api/customers \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "acme-corp",
    "customer_name": "Acme Corporation",
    "encryption_key": "<optional-customer-provided-key>"
  }'
```

### Multi-Tenant Features

- **Data Isolation**: Each customer's messages and logs are completely isolated
- **Per-Customer Encryption**: Each customer has their own encryption key
- **Customer Selection UI**: Simple dropdown to switch between customers
- **API Support**: All endpoints support `customer_id` parameter or `X-Customer-ID` header

For detailed multi-tenant documentation, see [MULTI_TENANT_GUIDE.md](MULTI_TENANT_GUIDE.md).

## Using the Application

### 1. Chat Interface

- Type a message in the input box
- Click "Send" or press Enter
- Wait 2-5 seconds for the LLM response
- Messages are automatically saved and encrypted

### 2. Encryption Demo (Sidebar)

After sending a message, you'll see:
- **Original**: Your message in plain text
- **Encrypted (Stored)**: How it's stored in the database (encrypted)
- **Decrypted**: Proof it can be decrypted back

### 3. Audit Log Tab

Click "Audit Log" tab to see:
- All actions with timestamps
- Message encryption events
- Ollama API calls
- Database operations

## Verification

### Test Chat Works

1. Send "Hello" in the chat
2. You should get a response from Llama 3.1
3. Refresh the page - messages should persist

### Test Encryption

1. Send a message
2. Check the encryption demo shows 3 different values
3. Open the database file:
   ```bash
   sqlite3 /Users/akashsingh/Desktop/Privatellm/privatellm.db
   SELECT user_message_encrypted FROM messages;
   .quit
   ```
4. You should see encrypted text (not plain messages)

### Test Audit Log

1. Switch to "Audit Log" tab
2. Should see entries like:
   - message_encrypted
   - ollama_api_call
   - response_encrypted
   - message_saved

### Test Ollama Integration

1. Stop Ollama (Ctrl+C in Terminal 1)
2. Try sending a message
3. Should see error: "Ollama not available"
4. Restart Ollama
5. Try again - should work

## Project Structure

```
Privatellm/
├── backend/
│   ├── app.py              # Flask server with API endpoints
│   ├── database.py         # SQLite operations
│   ├── encryption.py       # AES-256 encryption
│   └── requirements.txt    # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── ChatInterface.jsx
│   │   │   ├── EncryptionDemo.jsx
│   │   │   └── AuditLog.jsx
│   │   ├── App.jsx
│   │   ├── index.jsx
│   │   └── styles.css
│   ├── public/
│   │   └── index.html
│   ├── package.json
│   └── vite.config.js
├── privatellm.db          # SQLite database (auto-created)
└── README.md
```

## API Endpoints

- `POST /api/customers` - Register a new customer (with optional encryption key)
- `POST /api/chat` - Send message to LLM
- `GET /api/messages` - Get all chat messages (filtered by customer_id)
- `GET /api/audit` - Get audit logs (filtered by customer_id)
- `GET /api/database` - View encrypted database entries (filtered by customer_id)
- `POST /api/encrypt-demo` - Test encryption

All endpoints support `customer_id` via query parameter, request header (`X-Customer-ID`), or request body.

## Database Schema

### customers table
- `id`: Auto-increment primary key
- `customer_id`: Unique customer identifier
- `customer_name`: Customer display name
- `encryption_key_provided`: Whether customer provided their own key
- `created_at`: When customer was registered

### messages table
- `id`: Auto-increment primary key
- `customer_id`: Customer who owns this message
- `user_message_encrypted`: Encrypted user message
- `llm_response_encrypted`: Encrypted LLM response
- `timestamp`: When message was sent

### audit_log table
- `id`: Auto-increment primary key
- `customer_id`: Customer who performed this action
- `action`: Action type (e.g., "message_encrypted")
- `details`: Additional information
- `timestamp`: When action occurred

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "Ollama not available" | Run `ollama run llama3.1:8b` |
| Port 5000 already in use | Change port in `backend/app.py` |
| Frontend can't reach backend | Check `vite.config.js` proxy settings |
| Database locked | Close any SQLite browser tools |
| Slow responses | Normal for local LLM (2-5 seconds) |
| Encryption key changes | Expected - key regenerates on restart |

## Important Notes

### V0 Limitations

This is a V0 (bare minimum) version:

- **Encryption key is in-memory**: Regenerates on server restart. Old encrypted data cannot be decrypted after restart.
- **No user authentication**: Single user on localhost only
- **No production features**: No HTTPS, rate limiting, or security hardening
- **SQLite file database**: Not suitable for multi-user scenarios
- **No error recovery**: Minimal error handling

### What This Demonstrates

- Local LLM integration with Ollama
- End-to-end encryption of chat data
- Audit logging of all operations
- React + Flask full-stack architecture
- SQLite for simple data persistence

## Stopping the Application

1. **Frontend**: Press `Ctrl+C` in Terminal 3
2. **Backend**: Press `Ctrl+C` in Terminal 2
3. **Ollama**: Press `Ctrl+C` in Terminal 1

## Next Steps for Production

If you want to make this production-ready:

- [ ] Persistent encryption key storage
- [ ] User authentication
- [ ] HTTPS/TLS
- [ ] Database migrations
- [ ] Error recovery and validation
- [ ] WebSocket for streaming responses
- [ ] Docker containerization
- [ ] Multi-user support
- [ ] Cloud deployment
- [ ] Automated tests

## License

This is a demo project for educational purposes.
