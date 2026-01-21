from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
from datetime import datetime
import os
from dotenv import load_dotenv
import database
import encryption

app = Flask(__name__)
CORS(app)

# Load environment variables
load_dotenv()

OLLAMA_URL = 'http://localhost:11434/api/generate'
OLLAMA_MODEL = 'llama3.2:3b'

def init_customer_keys():
    """Load customer-provided encryption keys from environment variables"""
    for key, value in os.environ.items():
        if key.startswith('CUSTOMER_') and key.endswith('_KEY'):
            # Extract customer_id from env var name
            # CUSTOMER_ACME_CORP_KEY -> acme-corp
            customer_id = key[9:-4].lower().replace('_', '-')

            try:
                encryption.load_customer_key(customer_id, value)
                database.create_customer(customer_id, customer_id, encryption_key_provided=True)
                print(f"Loaded customer-provided key for: {customer_id}")
            except Exception as e:
                print(f"Error loading key for {customer_id}: {e}")

@app.route('/api/customers', methods=['POST'])
def create_customer():
    """Register a new customer (optionally with their own encryption key)"""
    try:
        data = request.json
        customer_id = data.get('customer_id')
        customer_name = data.get('customer_name', customer_id)
        provided_key = data.get('encryption_key')  # Optional

        if not customer_id:
            return jsonify({'error': 'customer_id is required'}), 400

        # Check if customer already exists
        existing = database.get_customer(customer_id)
        if existing:
            return jsonify({'error': f'Customer {customer_id} already exists'}), 409

        # Load or generate encryption key
        key = encryption.load_customer_key(customer_id, provided_key)

        # Create customer record
        database.create_customer(customer_id, customer_name, encryption_key_provided=bool(provided_key))

        # Add audit log
        database.add_audit_log(customer_id, 'customer_created',
                             f'Customer {customer_id} registered')

        # Return key only if generated (not if customer-provided)
        response = {'customer_id': customer_id, 'customer_name': customer_name}
        if not provided_key:
            response['encryption_key'] = key.decode('utf-8') if isinstance(key, bytes) else key
            response['warning'] = 'Store this key securely. You will need it if you restart the server.'

        return jsonify(response), 201

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/chat', methods=['POST'])
def chat():
    try:
        data = request.json
        customer_id = data.get('customer_id') or request.headers.get('X-Customer-ID') or 'demo-customer'
        user_message = data.get('message', '')

        if not user_message:
            return jsonify({'error': 'Message is required'}), 400

        # Ensure customer exists
        customer = database.get_customer(customer_id)
        if not customer:
            # Auto-create customer if it doesn't exist
            encryption.load_customer_key(customer_id)
            database.create_customer(customer_id, customer_id, encryption_key_provided=False)

        # Encrypt user message with customer's key
        user_message_encrypted = encryption.encrypt(customer_id, user_message)
        database.add_audit_log(customer_id, 'message_encrypted', 'User message encrypted')

        # Call Ollama API
        try:
            ollama_response = requests.post(OLLAMA_URL, json={
                'model': OLLAMA_MODEL,
                'prompt': user_message,
                'stream': False
            }, timeout=60)

            if ollama_response.status_code != 200:
                raise Exception(f"Ollama API error: {ollama_response.status_code}")

            llm_response = ollama_response.json().get('response', '')
            database.add_audit_log(customer_id, 'ollama_api_call', f'Model: {OLLAMA_MODEL}')

        except requests.exceptions.ConnectionError:
            return jsonify({'error': 'Ollama not available. Please start Ollama with: ollama run llama3.2:3b'}), 503
        except Exception as e:
            return jsonify({'error': f'Ollama error: {str(e)}'}), 500

        # Encrypt LLM response with customer's key
        llm_response_encrypted = encryption.encrypt(customer_id, llm_response)
        database.add_audit_log(customer_id, 'response_encrypted', 'LLM response encrypted')

        # Save to database with customer_id
        message_id = database.save_message(customer_id, user_message_encrypted, llm_response_encrypted)
        database.add_audit_log(customer_id, 'message_saved', f'Message ID: {message_id}')

        # Return response with encryption demo
        return jsonify({
            'response': llm_response,
            'encryption_demo': {
                'original': user_message,
                'encrypted': user_message_encrypted,
                'decrypted': encryption.decrypt(customer_id, user_message_encrypted)
            },
            'timestamp': datetime.now().isoformat()
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/messages', methods=['GET'])
def get_messages():
    try:
        customer_id = request.args.get('customer_id') or request.headers.get('X-Customer-ID') or 'demo-customer'
        messages = database.get_all_messages(customer_id)

        # Decrypt messages for display
        decrypted_messages = []
        for msg in messages:
            decrypted_messages.append({
                'id': msg['id'],
                'user_message': encryption.decrypt(customer_id, msg['user_message_encrypted']),
                'llm_response': encryption.decrypt(customer_id, msg['llm_response_encrypted']),
                'timestamp': msg['timestamp']
            })

        return jsonify(decrypted_messages)

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/audit', methods=['GET'])
def get_audit():
    try:
        customer_id = request.args.get('customer_id') or request.headers.get('X-Customer-ID') or 'demo-customer'
        logs = database.get_audit_logs(customer_id)
        return jsonify(logs)

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/database', methods=['GET'])
def get_database():
    try:
        customer_id = request.args.get('customer_id') or request.headers.get('X-Customer-ID') or 'demo-customer'
        messages = database.get_all_messages(customer_id)
        return jsonify(messages)

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/encrypt-demo', methods=['POST'])
def encrypt_demo():
    try:
        data = request.json
        customer_id = data.get('customer_id') or request.headers.get('X-Customer-ID') or 'demo-customer'
        text = data.get('text', '')

        if not text:
            return jsonify({'error': 'Text is required'}), 400

        encrypted = encryption.encrypt(customer_id, text)
        decrypted = encryption.decrypt(customer_id, encrypted)

        return jsonify({
            'original': text,
            'encrypted': encrypted,
            'decrypted': decrypted
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("Initializing PrivateLLM Backend (Multi-Tenant)...")

    # Initialize database
    database.init_db()

    # Initialize customer keys from environment variables
    init_customer_keys()

    # Generate encryption key for demo-customer
    encryption.load_customer_key('demo-customer')
    database.add_audit_log('demo-customer', 'server_started', 'Flask backend initialized')

    print("Backend ready on http://127.0.0.1:5001")
    print("Multi-tenant mode enabled")
    print("Default customer: demo-customer")
    app.run(host='127.0.0.1', port=5001, debug=True)
