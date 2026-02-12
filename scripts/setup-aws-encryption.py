#!/usr/bin/env python3
"""
AWS Credentials Encryption Key Setup Script

This script generates a secure encryption key for AWS credentials storage
and provides instructions for setting it up in your environment.
"""

from cryptography.fernet import Fernet
import os

def generate_encryption_key():
    """Generate a new Fernet encryption key"""
    return Fernet.generate_key()

def main():
    print("🔐 AWS Credentials Encryption Key Setup")
    print("=" * 50)
    
    # Generate a new encryption key
    key = generate_encryption_key()
    key_string = key.decode()
    
    print(f"✅ Generated encryption key: {key_string}")
    print()
    
    print("📝 Environment Setup Instructions:")
    print("-" * 35)
    print()
    print("1. Add this to your backend/.env file:")
    print(f"   AWS_CREDENTIALS_ENCRYPTION_KEY={key_string}")
    print()
    print("2. For production deployment, set this as an environment variable:")
    print(f"   export AWS_CREDENTIALS_ENCRYPTION_KEY='{key_string}'")
    print()
    print("3. For Docker deployment, add to your docker-compose.yml:")
    print("   environment:")
    print(f"     - AWS_CREDENTIALS_ENCRYPTION_KEY={key_string}")
    print()
    
    print("⚠️  SECURITY WARNINGS:")
    print("-" * 20)
    print("• Store this key securely - it encrypts your AWS credentials")
    print("• Never commit this key to version control")
    print("• Use a secrets management system in production")
    print("• If you lose this key, you'll need to re-enter all AWS credentials")
    print()
    
    # Optionally write to .env file
    env_file = "backend/.env"
    if os.path.exists(env_file):
        response = input("📁 Would you like to automatically add this to backend/.env? (y/N): ")
        if response.lower() in ['y', 'yes']:
            try:
                # Read existing .env content
                with open(env_file, 'r') as f:
                    content = f.read()
                
                # Check if key already exists
                if 'AWS_CREDENTIALS_ENCRYPTION_KEY' in content:
                    print("⚠️  AWS_CREDENTIALS_ENCRYPTION_KEY already exists in .env file")
                    overwrite = input("   Overwrite existing key? (y/N): ")
                    if overwrite.lower() not in ['y', 'yes']:
                        print("❌ Skipping .env file update")
                        return
                    
                    # Replace existing key
                    lines = content.split('\n')
                    for i, line in enumerate(lines):
                        if line.startswith('AWS_CREDENTIALS_ENCRYPTION_KEY'):
                            lines[i] = f'AWS_CREDENTIALS_ENCRYPTION_KEY={key_string}'
                            break
                    content = '\n'.join(lines)
                else:
                    # Add new key
                    if not content.endswith('\n'):
                        content += '\n'
                    content += f'AWS_CREDENTIALS_ENCRYPTION_KEY={key_string}\n'
                
                # Write back to file
                with open(env_file, 'w') as f:
                    f.write(content)
                
                print(f"✅ Added encryption key to {env_file}")
                
            except Exception as e:
                print(f"❌ Error updating .env file: {e}")
                print(f"   Please manually add: AWS_CREDENTIALS_ENCRYPTION_KEY={key_string}")
    else:
        print(f"📁 {env_file} not found - please create it and add the encryption key")

if __name__ == "__main__":
    main()