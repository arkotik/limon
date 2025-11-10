#!/usr/bin/env python3
"""
CLI interface for device management
Usage:
    python cli.py init                          # Initialize database
    python cli.py create <name>                 # Create new device
    python cli.py list                          # List all devices
    python cli.py get <device_id>               # Get device details
    python cli.py update <device_id> <new_name> # Update device name
    python cli.py regenerate <device_id>        # Regenerate device token
    python cli.py delete <device_id>            # Delete device
"""

import sys
from database import (
    init_database,
    create_device,
    get_device,
    get_all_devices,
    update_device_name,
    regenerate_device_token,
    delete_device
)
from datetime import datetime


def format_device(device):
    """Format device information for display"""
    last_activity = device['last_activity']
    if last_activity:
        last_activity = datetime.fromisoformat(last_activity).strftime('%Y-%m-%d %H:%M:%S')
    else:
        last_activity = 'Never'

    return f"""
Device ID:      {device['id']}
Name:           {device['name']}
Last Activity:  {last_activity}
Created:        {datetime.fromisoformat(device['created_at']).strftime('%Y-%m-%d %H:%M:%S')}
"""


def cmd_init():
    """Initialize the database"""
    init_database()
    print("Database initialized successfully!")


def cmd_create(name):
    """Create a new device"""
    device_id, auth_token = create_device(name)
    print(f"\nDevice created successfully!")
    print(f"Device ID:   {device_id}")
    print(f"Auth Token:  {auth_token}")
    print(f"\nWARNING: Save the auth token now! It won't be shown again.")


def cmd_list():
    """List all devices"""
    devices = get_all_devices()
    if not devices:
        print("No devices found.")
        return

    print(f"\nTotal devices: {len(devices)}\n")
    print("-" * 80)
    for device in devices:
        print(format_device(device))
        print("-" * 80)


def cmd_get(device_id):
    """Get device details"""
    device = get_device(device_id)
    if not device:
        print(f"Error: Device '{device_id}' not found.")
        sys.exit(1)

    print(format_device(device))


def cmd_update(device_id, new_name):
    """Update device name"""
    if update_device_name(device_id, new_name):
        print(f"Device '{device_id}' renamed to '{new_name}'")
    else:
        print(f"Error: Device '{device_id}' not found.")
        sys.exit(1)


def cmd_regenerate(device_id):
    """Regenerate device token"""
    new_token = regenerate_device_token(device_id)
    if new_token:
        print(f"\nToken regenerated successfully!")
        print(f"Device ID:   {device_id}")
        print(f"New Token:   {new_token}")
        print(f"\nWARNING: Save the new token now! It won't be shown again.")
    else:
        print(f"Error: Device '{device_id}' not found.")
        sys.exit(1)


def cmd_delete(device_id):
    """Delete a device"""
    device = get_device(device_id)
    if not device:
        print(f"Error: Device '{device_id}' not found.")
        sys.exit(1)

    confirm = input(f"Are you sure you want to delete device '{device['name']}' ({device_id})? [y/N]: ")
    if confirm.lower() != 'y':
        print("Deletion cancelled.")
        return

    if delete_device(device_id):
        print(f"Device '{device_id}' deleted successfully.")
    else:
        print(f"Error: Failed to delete device.")
        sys.exit(1)


def print_usage():
    """Print usage information"""
    print(__doc__)


def main():
    if len(sys.argv) < 2:
        print_usage()
        sys.exit(1)

    command = sys.argv[1]

    try:
        if command == 'init':
            cmd_init()
        elif command == 'create':
            if len(sys.argv) < 3:
                print("Error: Missing device name")
                print("Usage: python cli.py create <name>")
                sys.exit(1)
            cmd_create(sys.argv[2])
        elif command == 'list':
            cmd_list()
        elif command == 'get':
            if len(sys.argv) < 3:
                print("Error: Missing device ID")
                print("Usage: python cli.py get <device_id>")
                sys.exit(1)
            cmd_get(sys.argv[2])
        elif command == 'update':
            if len(sys.argv) < 4:
                print("Error: Missing device ID or new name")
                print("Usage: python cli.py update <device_id> <new_name>")
                sys.exit(1)
            cmd_update(sys.argv[2], sys.argv[3])
        elif command == 'regenerate':
            if len(sys.argv) < 3:
                print("Error: Missing device ID")
                print("Usage: python cli.py regenerate <device_id>")
                sys.exit(1)
            cmd_regenerate(sys.argv[2])
        elif command == 'delete':
            if len(sys.argv) < 3:
                print("Error: Missing device ID")
                print("Usage: python cli.py delete <device_id>")
                sys.exit(1)
            cmd_delete(sys.argv[2])
        else:
            print(f"Error: Unknown command '{command}'")
            print_usage()
            sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
