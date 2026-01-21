from cryptography.fernet import Fernet

# Per-customer encryption keys (in-memory dictionary for V0)
# Warning: These keys will be lost on server restart
customer_keys = {}

def generate_key_for_customer(customer_id):
    """Generate a new encryption key for a customer"""
    key = Fernet.generate_key()
    customer_keys[customer_id] = Fernet(key)
    print(f"Generated encryption key for customer: {customer_id}")
    return key

def load_customer_key(customer_id, provided_key=None):
    """Load encryption key for a customer (provided or generated)"""
    if provided_key:
        # Customer provided their own key
        try:
            # Handle both string and bytes
            if isinstance(provided_key, str):
                provided_key = provided_key.encode('utf-8')

            cipher = Fernet(provided_key)
            customer_keys[customer_id] = cipher
            print(f"Loaded customer-provided key for: {customer_id}")
            return provided_key
        except Exception as e:
            raise ValueError(f"Invalid encryption key format for {customer_id}: {e}")
    else:
        # Generate new key
        return generate_key_for_customer(customer_id)

def get_cipher_for_customer(customer_id):
    """Get cipher for a specific customer"""
    if customer_id not in customer_keys:
        raise Exception(f"No encryption key found for customer: {customer_id}")
    return customer_keys[customer_id]

def encrypt(customer_id, text):
    """Encrypt text for a specific customer"""
    cipher = get_cipher_for_customer(customer_id)
    encrypted_bytes = cipher.encrypt(text.encode('utf-8'))
    return encrypted_bytes.decode('utf-8')

def decrypt(customer_id, encrypted_text):
    """Decrypt text for a specific customer"""
    cipher = get_cipher_for_customer(customer_id)
    decrypted_bytes = cipher.decrypt(encrypted_text.encode('utf-8'))
    return decrypted_bytes.decode('utf-8')

# Backward compatibility: Keep old functions for migration
_legacy_key = None
_legacy_cipher = None

def generate_key():
    """Legacy function - generates key for 'legacy-customer'"""
    global _legacy_key, _legacy_cipher
    _legacy_key = Fernet.generate_key()
    _legacy_cipher = Fernet(_legacy_key)
    customer_keys['legacy-customer'] = _legacy_cipher
    print("Legacy encryption key generated (mapped to 'legacy-customer')")
    return _legacy_key
