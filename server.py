from flask import Flask, request, jsonify
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Get token from environment
AUTH_TOKEN = os.getenv('AUTH_TOKEN')

if not AUTH_TOKEN:
    raise ValueError("AUTH_TOKEN not set in environment variables")


def check_auth():
    """Check if the Authorization header contains the correct token"""
    auth_header = request.headers.get('Authorization')
    
    if not auth_header:
        return False
    
    # Support both "Bearer <token>" and plain token
    token = auth_header.replace('Bearer ', '').strip()
    return token == AUTH_TOKEN


@app.route('/alive', methods=['GET'])
def alive():
    """Health check endpoint with token authentication"""
    if not check_auth():
        return jsonify({'error': 'Unauthorized'}), 401
    
    return jsonify({'status': 'alive'}), 200


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
