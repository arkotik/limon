#!/usr/bin/env python3
"""
Example device script that pings the server periodically
"""

import requests
import time
import sys

# Configuration
SERVER_URL = "http://localhost:5000"
DEVICE_ID = "your-device-id-here"
AUTH_TOKEN = "your-auth-token-here"
PING_INTERVAL = 30  # seconds


def ping_server():
    """Send alive ping to server"""
    try:
        response = requests.get(
            f"{SERVER_URL}/alive",
            params={"id": DEVICE_ID},
            headers={"Authorization": AUTH_TOKEN},
            timeout=5
        )

        if response.status_code == 200:
            data = response.json()
            print(f"✓ Ping successful - Device: {data.get('device_name')}")
            return True
        else:
            print(f"✗ Ping failed - Status: {response.status_code}, Error: {response.json().get('error')}")
            return False

    except requests.exceptions.RequestException as e:
        print(f"✗ Connection error: {e}")
        return False


def main():
    """Main loop"""
    if DEVICE_ID == "your-device-id-here" or AUTH_TOKEN == "your-auth-token-here":
        print("Error: Please configure DEVICE_ID and AUTH_TOKEN in this script")
        sys.exit(1)

    print(f"Starting device monitor (ping every {PING_INTERVAL}s)")
    print(f"Device ID: {DEVICE_ID}")
    print(f"Server: {SERVER_URL}")
    print("-" * 60)

    while True:
        ping_server()
        time.sleep(PING_INTERVAL)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nDevice monitor stopped")
        sys.exit(0)
