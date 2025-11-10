from flask import Flask, request, jsonify
from dotenv import load_dotenv
import os
from database import (
    init_database,
    verify_device_token,
    update_device_activity,
    get_device
)

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Initialize database on startup
init_database()


def get_auth_token():
    """Extract auth token from Authorization header"""
    auth_header = request.headers.get('Authorization')

    if not auth_header:
        return None

    # Support both "Bearer <token>" and plain token
    return auth_header.replace('Bearer ', '').strip()


@app.route('/alive', methods=['GET'])
def alive():
    """Health check endpoint with device authentication

    Query parameters:
        id: Device UUID

    Headers:
        Authorization: Device auth token (Bearer token or plain)
    """
    # Get device ID from query parameter
    device_id = request.args.get('id')
    if not device_id:
        return jsonify({'error': 'Missing device id parameter'}), 400

    # Get auth token from header
    auth_token = get_auth_token()
    if not auth_token:
        return jsonify({'error': 'Missing Authorization header'}), 401

    # Check if device exists
    device = get_device(device_id)
    if not device:
        return jsonify({'error': 'Device not found'}), 404

    # Verify token
    if not verify_device_token(device_id, auth_token):
        return jsonify({'error': 'Invalid authentication token'}), 401

    # Update last activity timestamp
    update_device_activity(device_id)

    return jsonify({
        'status': 'alive',
        'device_id': device_id,
        'device_name': device['name']
    }), 200


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
