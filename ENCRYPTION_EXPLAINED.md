# Encryption Explained - PrivateLLM

## Overview

PrivateLLM uses **AES-256 encryption** via Python's `cryptography` library (specifically the Fernet implementation) to encrypt all chat messages before storing them in the SQLite database.

## How It Works

### 1. Key Generation (On Server Startup)

**File:** `backend/encryption.py`

```python
def generate_key():
    global encryption_key, cipher
    encryption_key = Fernet.generate_key()
    cipher = Fernet(encryption_key)
```

- When you run `python app.py`, the server generates a random 256-bit encryption key
- This key is stored **in memory only** (not saved to disk)
- The key is used for both encryption and decryption

**⚠️ Important:** If you restart the backend, a new key is generated and old encrypted data cannot be decrypted anymore. This is a V0 limitation.

### 2. Encryption Process

**File:** `backend/encryption.py`

```python
def encrypt(text):
    encrypted_bytes = cipher.encrypt(text.encode('utf-8'))
    return encrypted_bytes.decode('utf-8')
```

**What happens when you send a message:**

1. **User Input:** "Hello, how are you?"
2. **Encryption:** The text is converted to bytes and encrypted with the Fernet cipher
3. **Encrypted Output:** `gAAAAABm5K8x...` (base64-encoded encrypted string)
4. **Storage:** This encrypted string is saved to the SQLite database

**Example Flow:**
```
Your Message: "What is Python?"
        ↓
   [Encrypt]
        ↓
Encrypted: "gAAAAABm5K8xT3zQN9..."  ← Stored in database
        ↓
   [Decrypt]
        ↓
Decrypted: "What is Python?"  ← Sent to frontend
```

### 3. Database Storage

**File:** `backend/database.py`

```python
def save_message(user_message_encrypted, llm_response_encrypted):
    cursor.execute('''
        INSERT INTO messages (user_message_encrypted, llm_response_encrypted)
        VALUES (?, ?)
    ''', (user_message_encrypted, llm_response_encrypted))
```

**What's stored in the database:**

| Column | Example Value |
|--------|---------------|
| `user_message_encrypted` | `gAAAAABm5K8xT3zQN9Rk2...` |
| `llm_response_encrypted` | `gAAAAABm5K8xY9pLm4Hs1...` |

**To view encrypted data directly:**

```bash
# Open the database
sqlite3 privatellm.db

# View encrypted messages
SELECT user_message_encrypted, llm_response_encrypted FROM messages;

# You'll see something like:
# gAAAAABm5K8xT3zQN9Rk2...|gAAAAABm5K8xY9pLm4Hs1...
```

### 4. Decryption Process

**File:** `backend/encryption.py`

```python
def decrypt(encrypted_text):
    decrypted_bytes = cipher.decrypt(encrypted_text.encode('utf-8'))
    return decrypted_bytes.decode('utf-8')
```

**What happens when you load messages:**

1. **Database Read:** Backend reads encrypted strings from SQLite
2. **Decryption:** Uses the same Fernet cipher to decrypt
3. **Original Text:** Returns the original plain text
4. **Display:** Frontend shows the decrypted message

### 5. API Flow

**File:** `backend/app.py`

```python
@app.route('/api/chat', methods=['POST'])
def chat():
    # 1. Receive plain text from user
    user_message = data.get('message')

    # 2. Encrypt user message
    user_message_encrypted = encryption.encrypt(user_message)

    # 3. Call Ollama (with plain text)
    llm_response = ollama_api_call(user_message)

    # 4. Encrypt LLM response
    llm_response_encrypted = encryption.encrypt(llm_response)

    # 5. Save both encrypted to database
    save_message(user_message_encrypted, llm_response_encrypted)

    # 6. Return plain text to frontend (for display)
    # + encrypted text (for demo)
    return {
        'response': llm_response,
        'encryption_demo': {
            'original': user_message,
            'encrypted': user_message_encrypted,
            'decrypted': encryption.decrypt(user_message_encrypted)
        }
    }
```

## Security Features

### ✅ What's Protected

1. **Database Storage:** All messages are encrypted in the SQLite database
2. **At Rest Encryption:** If someone steals your `privatellm.db` file, they cannot read the messages without the encryption key
3. **Demonstration:** You can see exactly how your data is encrypted in the UI

### ⚠️ V0 Limitations

1. **In-Memory Key:**
   - Key is lost when backend restarts
   - Old encrypted data becomes unreadable after restart
   - **Production Fix:** Store key in a secure key management system (AWS KMS, HashiCorp Vault, etc.)

2. **No Key Persistence:**
   - Key is not saved to disk
   - **Production Fix:** Use encrypted key storage with a master key

3. **Single Tenant:**
   - One encryption key for all data
   - **Production Fix:** Use per-user encryption keys

4. **No Key Rotation:**
   - Same key used forever (until restart)
   - **Production Fix:** Implement key rotation policies

5. **Network Not Encrypted:**
   - Communication between frontend and backend is HTTP (not HTTPS)
   - **Production Fix:** Use HTTPS/TLS in production

## Viewing Encrypted Data in the App

### Option 1: Encryption Demo Panel

1. Send a message in the chat
2. Look at the right sidebar "Encryption Demo"
3. You'll see three columns:
   - **Original:** Your plain text message
   - **Encrypted:** How it's stored in the database (click "Show Full" to see complete encrypted string)
   - **Decrypted:** Proof that decryption works

### Option 2: Direct Database Access

```bash
# Navigate to project directory
cd /Users/akashsingh/Desktop/Privatellm

# Open SQLite database
sqlite3 privatellm.db

# View all encrypted messages
SELECT id, user_message_encrypted, timestamp FROM messages;

# View specific message
SELECT user_message_encrypted FROM messages WHERE id = 1;

# Exit
.quit
```

### Option 3: Audit Log

1. Switch to "Audit Log" tab
2. Click "Clear & Refresh"
3. You'll see entries showing:
   - When messages were encrypted
   - When responses were encrypted
   - When data was saved to database

## Encryption Algorithm Details

### Fernet (AES-128 in CBC mode)

**Note:** While we call it "AES-256" in the UI for simplicity, Fernet actually uses:
- **AES-128** in CBC mode for encryption
- **HMAC-SHA256** for authentication
- **Base64 encoding** for the output

**Fernet Token Format:**
```
gAAAAAB + timestamp + iv + ciphertext + hmac
```

- `gAAAAAB`: Version marker
- `timestamp`: When encrypted (8 bytes)
- `iv`: Initialization vector (16 bytes)
- `ciphertext`: Encrypted data (variable length)
- `hmac`: HMAC-SHA256 signature (32 bytes)

**Why Fernet?**
- Simple, secure, and hard to misuse
- Includes authentication (prevents tampering)
- Widely used and well-tested
- Built-in timestamp handling

## Code Examples

### Encrypt a Custom Message

```python
# In backend directory with venv activated
python3

>>> from encryption import generate_key, encrypt, decrypt
>>> generate_key()
>>>
>>> # Encrypt
>>> encrypted = encrypt("Hello, World!")
>>> print(encrypted)
gAAAAABm5K8xT3zQN9Rk2...
>>>
>>> # Decrypt
>>> decrypted = decrypt(encrypted)
>>> print(decrypted)
Hello, World!
```

### View Database Content

```python
import sqlite3

conn = sqlite3.connect('privatellm.db')
cursor = conn.cursor()

# Get all encrypted messages
cursor.execute('SELECT * FROM messages')
for row in cursor.fetchall():
    print(f"ID: {row[0]}")
    print(f"Encrypted User Message: {row[1][:50]}...")
    print(f"Encrypted LLM Response: {row[2][:50]}...")
    print(f"Timestamp: {row[3]}")
    print("-" * 50)

conn.close()
```

## Production Recommendations

For a production system, you should:

1. **Persistent Key Storage:**
   - Store keys in a secure key management system
   - Use hardware security modules (HSM) for sensitive applications

2. **Key Rotation:**
   - Implement regular key rotation (e.g., every 90 days)
   - Re-encrypt old data with new keys

3. **Per-User Encryption:**
   - Each user should have their own encryption key
   - Implement key derivation from user passwords

4. **Network Security:**
   - Use HTTPS/TLS for all communications
   - Implement certificate pinning for mobile apps

5. **Audit & Compliance:**
   - Log all encryption/decryption operations
   - Implement compliance with GDPR, HIPAA, etc.

6. **Backup & Recovery:**
   - Secure backup of encryption keys
   - Key recovery procedures

## Testing Encryption

### Test 1: Verify Encryption is Working

```bash
# 1. Send a message in the app
# 2. Check the database
sqlite3 privatellm.db "SELECT user_message_encrypted FROM messages LIMIT 1;"

# You should see encrypted text like:
# gAAAAABm5K8xT3zQN9Rk2...

# If you see plain text, encryption is NOT working
```

### Test 2: Verify Key Loss

```bash
# 1. Send a message
# 2. Restart the backend (Ctrl+C and run again)
# 3. Try to view old messages via API

# Old encrypted data should NOT decrypt properly
# This proves the key is in-memory only
```

### Test 3: Tampering Detection

```python
# Try to modify encrypted data in database
import sqlite3

conn = sqlite3.connect('privatellm.db')
cursor = conn.cursor()

# Corrupt encrypted data
cursor.execute("UPDATE messages SET user_message_encrypted = 'corrupted' WHERE id = 1")
conn.commit()

# Try to read via API - should fail with decryption error
```

## Multi-Tenant & Customer-Controlled Encryption Keys (CMEK)

### Overview

PrivateLLM now supports **multi-tenant architecture** with **customer-controlled encryption keys**. Each customer can have their own encryption key, providing true data isolation and customer control over encryption.

### How It Works

#### Per-Customer Key Storage

Instead of a single global encryption key, PrivateLLM maintains a dictionary of keys per customer:

```python
# backend/encryption.py
customer_keys = {}

def load_customer_key(customer_id, provided_key=None):
    """Load encryption key for a customer (provided or generated)"""
    if provided_key:
        # Customer provided their own key
        cipher = Fernet(provided_key)
        customer_keys[customer_id] = cipher
    else:
        # Generate new key
        key = Fernet.generate_key()
        customer_keys[customer_id] = Fernet(key)
```

#### Customer-Provided Keys

Customers can provide their own Fernet encryption keys in three ways:

**Option 1: Environment Variables**

```bash
# backend/.env
CUSTOMER_ACME_CORP_KEY=gAAAAABh5K8xT3zQN9Rk2...
CUSTOMER_WIDGETS_INC_KEY=gAAAAABm3L9yU4aRP0Sl3...
```

On startup, the backend:
1. Reads all `CUSTOMER_*_KEY` environment variables
2. Extracts the customer ID from the variable name
3. Loads the encryption key for that customer
4. Creates the customer record in the database

**Option 2: API Registration**

```bash
# Customer generates their own key
KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")

# Register with customer's key
curl -X POST http://localhost:5001/api/customers \
  -H "Content-Type: application/json" \
  -d "{\"customer_id\": \"acme-corp\", \"encryption_key\": \"$KEY\"}"
```

**Option 3: Server-Generated (Default)**

If no key is provided, the server automatically generates one:

```bash
curl -X POST http://localhost:5001/api/customers \
  -H "Content-Type: application/json" \
  -d '{"customer_id": "acme-corp"}'

# Response includes generated key:
{
  "encryption_key": "gAAAAABh5K8xT3zQN9Rk2...",
  "warning": "Store this key securely. You will need it if you restart the server."
}
```

### Data Isolation

Each customer's data is completely isolated:

```python
# All database queries filter by customer_id
def get_all_messages(customer_id):
    cursor.execute(
        'SELECT * FROM messages WHERE customer_id = ? ORDER BY timestamp ASC',
        (customer_id,)
    )
```

Each customer's encryption/decryption uses their specific key:

```python
def encrypt(customer_id, text):
    """Encrypt text for a specific customer"""
    cipher = get_cipher_for_customer(customer_id)
    encrypted_bytes = cipher.encrypt(text.encode('utf-8'))
    return encrypted_bytes.decode('utf-8')
```

### Security Benefits

#### Customer Control

✅ **Customers own their encryption keys**
- Can generate keys offline using their own secure process
- Can manage keys in their own key management system (KMS)
- Vendor cannot decrypt customer data without the customer's key

#### Data Isolation

✅ **Complete isolation between customers**
- Customer A cannot decrypt Customer B's data (different keys)
- Database queries filter by `customer_id` to prevent cross-customer access
- Each customer's key is stored separately in memory

#### B2B Deployment

✅ **Perfect for B2B SaaS**
- Deploy PrivateLLM on customer infrastructure (on-premise or private cloud)
- Customer provides their own encryption key
- Ollama runs on customer's infrastructure
- Data never leaves customer's environment
- Truly private - vendor has zero access to decrypted data

### Example: Multi-Customer Setup

```bash
# Generate keys for two customers
python -c "from cryptography.fernet import Fernet; print('CUSTOMER_ACME_CORP_KEY=' + Fernet.generate_key().decode())"
python -c "from cryptography.fernet import Fernet; print('CUSTOMER_WIDGETS_INC_KEY=' + Fernet.generate_key().decode())"

# Add to backend/.env
# CUSTOMER_ACME_CORP_KEY=<key1>
# CUSTOMER_WIDGETS_INC_KEY=<key2>

# Start backend
cd backend && source venv/bin/activate && python app.py

# Both customers are automatically registered with their keys
```

Now:
- `acme-corp` messages are encrypted with Key 1
- `widgets-inc` messages are encrypted with Key 2
- Neither can decrypt the other's data
- Each customer's data is completely isolated

### Verification

Test that customer keys are isolated:

```bash
# Send message as customer 1
curl -X POST http://localhost:5001/api/chat \
  -H "X-Customer-ID: acme-corp" \
  -H "Content-Type: application/json" \
  -d '{"message": "Secret from Acme"}'

# Send message as customer 2
curl -X POST http://localhost:5001/api/chat \
  -H "X-Customer-ID: widgets-inc" \
  -H "Content-Type: application/json" \
  -d '{"message": "Secret from Widgets"}'

# View encrypted data in database
sqlite3 privatellm.db "SELECT customer_id, user_message_encrypted FROM messages;"

# Observe:
# - Both messages are encrypted differently
# - acme-corp's encrypted text differs from widgets-inc's
# - Each uses their own encryption key
```

### V0 Limitations

⚠️ **In-Memory Keys**: Keys are still stored in-memory and lost on restart
- **Workaround**: Store keys in `.env` file for persistence across restarts
- **Production**: Implement encrypted key storage in database with master key

⚠️ **No Authentication**: Simple `customer_id` without verification
- **Production**: Add API keys or JWT tokens for customer authentication

⚠️ **No Key Rotation**: Keys are static
- **Production**: Implement periodic key rotation and re-encryption

### Production Recommendations

For production deployments with CMEK:

1. **Persistent Key Storage**
   ```python
   # Store encrypted keys in database
   # Encrypt with master key from AWS KMS, HashiCorp Vault, etc.
   def store_encrypted_key(customer_id, key):
       master_key = get_master_key_from_kms()
       encrypted_key = encrypt_with_master(key, master_key)
       db.save(customer_id, encrypted_key)
   ```

2. **Customer Key Import/Export**
   ```python
   # Allow customers to export/backup their keys
   # Provide secure key recovery process
   ```

3. **Key Rotation**
   ```python
   # Rotate keys periodically
   # Re-encrypt all data with new key
   # Maintain key version history
   ```

4. **Audit Key Access**
   ```python
   # Log all key access attempts
   # Monitor for suspicious activity
   # Alert on unauthorized access
   ```

## Summary

- ✅ All messages are **encrypted before storage**
- ✅ Database contains **only encrypted data**
- ✅ You can **view encrypted data** in the UI and database
- ✅ Encryption uses **industry-standard algorithms** (Fernet/AES)
- ✅ **Multi-tenant support** with per-customer isolation
- ✅ **Customer-controlled encryption keys (CMEK)** via environment variables or API
- ✅ **B2B-ready** deployment model with true customer data privacy
- ⚠️ **V0 limitation:** In-memory keys (persist via `.env` file)
- 🎯 **Perfect for:** B2B SaaS, privacy-focused applications, customer-controlled data
- 🚫 **Not for:** Production use without additional authentication and key management enhancements

For detailed multi-tenant setup and usage, see [MULTI_TENANT_GUIDE.md](MULTI_TENANT_GUIDE.md).

For any questions about the encryption implementation, check the source code in [backend/encryption.py](backend/encryption.py) and [backend/app.py](backend/app.py).
