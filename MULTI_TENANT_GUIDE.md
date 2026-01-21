# Multi-Tenant & Customer-Controlled Encryption Guide

## Overview

PrivateLLM now supports **multi-tenant architecture** with **customer-controlled encryption keys (CMEK)**. This allows multiple customers to use the same PrivateLLM instance while maintaining complete data isolation and optional control over their encryption keys.

## Key Features

1. **Data Isolation**: Each customer's data is completely isolated - messages, audit logs, and database entries are filtered by `customer_id`
2. **Customer-Controlled Encryption Keys**: Customers can provide their own encryption keys or have the server generate them
3. **Per-Customer Encryption**: Each customer's data is encrypted with their own unique key
4. **Environment Variable Configuration**: Customer keys can be pre-configured via environment variables
5. **API-Based Registration**: New customers can be registered dynamically via API

## How It Works

### Database Schema

The multi-tenant architecture adds a `customer_id` field to all tables:

```sql
CREATE TABLE customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id TEXT UNIQUE NOT NULL,
    customer_name TEXT NOT NULL,
    encryption_key_provided BOOLEAN DEFAULT FALSE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id TEXT NOT NULL,
    user_message_encrypted TEXT NOT NULL,
    llm_response_encrypted TEXT NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id TEXT NOT NULL,
    action TEXT NOT NULL,
    details TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);
```

### Encryption Key Management

Each customer has their own Fernet encryption key. Keys can be:
- **Customer-provided**: Customer supplies their own base64-encoded Fernet key
- **Server-generated**: Server automatically generates a key for the customer

**Important**: Keys are stored **in-memory** and will be lost on server restart. For production use, implement persistent key storage.

## Usage

### Option 1: Frontend UI (Simplest)

1. Start the application (backend + frontend)
2. Open http://localhost:5173
3. In the "Customer ID" input field at the top, enter your customer ID (e.g., `acme-corp`)
4. Start chatting - your data is automatically isolated

**Note**: If the customer doesn't exist, it will be auto-created with a server-generated encryption key.

### Option 2: Environment Variables (Recommended for B2B)

**Step 1**: Generate encryption keys for each customer

```bash
# Generate a Fernet key
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# Output example: gAAAAABh5K8xT3zQN9Rk2...
```

**Step 2**: Create a `.env` file in the `backend/` directory

```bash
# backend/.env
CUSTOMER_ACME_CORP_KEY=gAAAAABh5K8xT3zQN9Rk2...
CUSTOMER_WIDGETS_INC_KEY=gAAAAABm3L9yU4aRP0Sl3...
```

**Step 3**: Start the backend

```bash
cd backend
source venv/bin/activate
python app.py
```

The backend will automatically:
- Load the encryption keys from environment variables
- Create customer records in the database
- Map the keys to customer IDs (CUSTOMER_ACME_CORP_KEY → acme-corp)

### Option 3: API Registration

Register a new customer via API:

**With customer-provided key:**

```bash
# Generate a key first
KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")

# Register customer with their own key
curl -X POST http://localhost:5001/api/customers \
  -H "Content-Type: application/json" \
  -d "{
    \"customer_id\": \"acme-corp\",
    \"customer_name\": \"Acme Corporation\",
    \"encryption_key\": \"$KEY\"
  }"

# Response:
{
  "customer_id": "acme-corp",
  "customer_name": "Acme Corporation"
}
```

**With server-generated key:**

```bash
curl -X POST http://localhost:5001/api/customers \
  -H "Content-Type": application/json" \
  -d '{
    "customer_id": "widgets-inc",
    "customer_name": "Widgets Inc"
  }'

# Response includes the generated key:
{
  "customer_id": "widgets-inc",
  "customer_name": "Widgets Inc",
  "encryption_key": "gAAAAABm3L9yU4aRP0Sl3...",
  "warning": "Store this key securely. You will need it if you restart the server."
}
```

**Important**: Save the returned encryption key! You'll need to add it to your `.env` file for future server restarts.

## API Changes

All API endpoints now support `customer_id` via:
- **Query parameter**: `?customer_id=acme-corp`
- **Header**: `X-Customer-ID: acme-corp`
- **Request body**: `{"customer_id": "acme-corp", ...}`

### Endpoints

#### POST /api/customers
Register a new customer.

**Request:**
```json
{
  "customer_id": "acme-corp",
  "customer_name": "Acme Corporation",
  "encryption_key": "optional-base64-encoded-fernet-key"
}
```

**Response (server-generated key):**
```json
{
  "customer_id": "acme-corp",
  "customer_name": "Acme Corporation",
  "encryption_key": "gAAAAABh5K8xT3zQN9Rk2...",
  "warning": "Store this key securely..."
}
```

#### POST /api/chat
Send a message (with customer isolation).

**Request:**
```json
{
  "customer_id": "acme-corp",
  "message": "Hello, how are you?"
}
```

Or use header:
```bash
curl -X POST http://localhost:5001/api/chat \
  -H "Content-Type: application/json" \
  -H "X-Customer-ID: acme-corp" \
  -d '{"message": "Hello"}'
```

#### GET /api/messages?customer_id=acme-corp
Get all messages for a specific customer.

#### GET /api/audit?customer_id=acme-corp
Get audit logs for a specific customer.

#### GET /api/database?customer_id=acme-corp
View encrypted database entries for a specific customer.

## Security Considerations

### Data Isolation

✅ **Guaranteed:**
- Each customer's data is filtered by `customer_id` in all database queries
- Customers cannot access each other's data through the API
- Each customer uses their own encryption key

⚠️ **Important:**
- V0 implementation uses simple `customer_id` without authentication
- For production, add proper authentication (API keys, JWT tokens, OAuth)

### Encryption Key Security

✅ **Customer-Controlled Keys:**
- Customers can generate their own keys offline
- Keys are never logged or exposed in responses (only when server-generated)
- Each customer's data can only be decrypted with their specific key

⚠️ **V0 Limitations:**
- Keys are stored **in-memory** and lost on restart
- For production:
  - Store encrypted keys in database with master key encryption
  - Use hardware security modules (HSM) for key storage
  - Implement key rotation policies

### Cross-Tenant Protection

The multi-tenant architecture prevents:
- Customer A from reading Customer B's messages
- Customer A from decrypting Customer B's data (different encryption keys)
- Accidental data mixing through query filtering

## Testing Multi-Tenancy

### Test 1: Data Isolation via Frontend

1. Open http://localhost:5173
2. Set customer ID to `customer-1`
3. Send message: "Hello from customer 1"
4. Change customer ID to `customer-2`
5. **Verify**: Message list is empty (data isolation working)
6. Send message: "Hello from customer 2"
7. Switch back to `customer-1`
8. **Verify**: Only "Hello from customer 1" is visible

### Test 2: Different Encryption Keys

```bash
# Register customer 1 with key
curl -X POST http://localhost:5001/api/customers \
  -H "Content-Type: application/json" \
  -d '{"customer_id": "test-1"}'

# Note the returned encryption key
# Save it as KEY1

# Register customer 2 with different key
curl -X POST http://localhost:5001/api/customers \
  -H "Content-Type: application/json" \
  -d '{"customer_id": "test-2"}'

# Note the returned encryption key (KEY2)
# Verify KEY1 != KEY2

# Send message as customer 1
curl -X POST http://localhost:5001/api/chat \
  -H "Content-Type: application/json" \
  -H "X-Customer-ID: test-1" \
  -d '{"message": "Secret message from test-1"}'

# View encrypted data in database
sqlite3 privatellm.db "SELECT user_message_encrypted FROM messages WHERE customer_id='test-1';"

# Try to decrypt with customer-2's key (should fail)
```

### Test 3: Environment Variable Key Loading

```bash
# Create .env file
cat > backend/.env << EOF
CUSTOMER_ENV_TEST_KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
EOF

# Restart backend
cd backend
source venv/bin/activate
python app.py

# Check logs - should see:
# "Loaded customer-provided key for: env-test"

# Verify customer was created
curl http://localhost:5001/api/database?customer_id=env-test

# Send message
curl -X POST http://localhost:5001/api/chat \
  -H "Content-Type: application/json" \
  -H "X-Customer-ID: env-test" \
  -d '{"message": "Test from env-loaded customer"}'
```

## B2B Deployment Model

For B2B SaaS deployments:

### Architecture

```
Customer A (acme.com)          Customer B (widgets.com)
       |                              |
       |                              |
       v                              v
   [Ollama Instance A]          [Ollama Instance B]
   [PrivateLLM Backend]        [PrivateLLM Backend]
   [Customer A's Data]          [Customer B's Data]
   [Encrypted with Key A]       [Encrypted with Key B]
```

**Key Points:**
- Each customer gets their own deployment (isolated infrastructure)
- Customer controls their encryption key (CMEK)
- Ollama runs on customer's infrastructure (on-premise or private cloud)
- Data never leaves customer's environment
- Truly private - vendor cannot decrypt customer data

### Deployment Steps

**For each customer:**

1. **Provision Infrastructure**
   - Deploy Ollama on customer's infrastructure
   - Deploy PrivateLLM backend
   - Set up SQLite database

2. **Configure Customer Key**
   ```bash
   # Customer generates their own key
   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

   # Add to backend/.env
   CUSTOMER_<CUSTOMER_NAME>_KEY=<generated-key>
   ```

3. **Start Services**
   ```bash
   # Terminal 1: Ollama
   ollama run llama3.2:3b

   # Terminal 2: Backend
   cd backend
   source venv/bin/activate
   python app.py

   # Terminal 3: Frontend
   cd frontend
   npm run dev
   ```

4. **Customer Access**
   - Customer accesses their own instance: `https://acme-privatellm.yourcompany.com`
   - Customer uses their `customer_id` in the UI
   - All data encrypted with customer's key

## Troubleshooting

### "No encryption key found for customer"

**Problem**: Customer tries to send message but key doesn't exist.

**Solution**:
- Ensure customer was registered via API or environment variable
- Check backend logs for key loading messages
- Register customer manually via API

### Keys lost after restart

**Problem**: Cannot decrypt old messages after backend restart.

**Solution**:
- Add encryption keys to `.env` file before starting backend
- Format: `CUSTOMER_<ID>_KEY=<key>`
- For production, implement persistent key storage

### Customer can see other customer's data

**Problem**: Data isolation not working.

**Solution**:
- Verify you're passing correct `customer_id` in requests
- Check browser localStorage for saved `customer_id`
- Clear and refresh to reset customer selection

## Production Recommendations

For production deployments, enhance security:

1. **Persistent Key Storage**
   ```python
   # Store encrypted keys in database
   # Encrypt with master key from AWS KMS, HashiCorp Vault, etc.
   ```

2. **Authentication & Authorization**
   ```python
   # Add JWT tokens or API keys
   # Verify customer identity before data access
   ```

3. **Key Rotation**
   ```python
   # Implement periodic key rotation
   # Re-encrypt data with new keys
   ```

4. **Audit Logging**
   ```python
   # Log all key access
   # Monitor for suspicious activity
   ```

5. **HTTPS/TLS**
   ```
   # Use HTTPS for all communications
   # Implement certificate pinning
   ```

## Summary

Multi-tenant PrivateLLM provides:
- ✅ Complete data isolation per customer
- ✅ Customer-controlled encryption keys (CMEK)
- ✅ Per-customer key management
- ✅ Easy deployment via environment variables
- ✅ B2B-ready architecture
- ⚠️ V0 limitation: In-memory keys (lost on restart)

For questions or issues, check the main [README.md](README.md) or [ENCRYPTION_EXPLAINED.md](ENCRYPTION_EXPLAINED.md).
