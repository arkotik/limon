# Limon - Device Monitoring System

A comprehensive device monitoring system with SQLite database, CLI interface, Flask server, and Telegram bot integration.

## Features

- **SQLite Database**: Persistent storage for devices, users, and relationships
- **Secure Authentication**: Bcrypt-hashed tokens, shown only once upon creation/regeneration
- **CLI Interface**: Complete device management from command line
- **REST API**: Flask server with device authentication
- **Telegram Bot**: User-friendly interface for device management and notifications
- **Real-time Monitoring**: Automatic notifications when devices are inactive for >1 minute

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Configure environment variables in `.env`:
```bash
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
```

3. Initialize the database:
```bash
python cli.py init
```

## Components

### 1. Database (`database.py`)

SQLite database with three main tables:
- **source**: Devices with UUID, name, hashed auth token, and last activity timestamp
- **user**: Telegram users
- **device_user**: Many-to-many relationship between devices and users

### 2. CLI Interface (`cli.py`)

Manage devices from the command line:

```bash
# Initialize database
python cli.py init

# Create a new device
python cli.py create <device_name>

# List all devices
python cli.py list

# Get device details
python cli.py get <device_id>

# Update device name
python cli.py update <device_id> <new_name>

# Regenerate device token
python cli.py regenerate <device_id>

# Delete device
python cli.py delete <device_id>
```

**Note**: Device ID and auth token are generated automatically. Tokens are displayed only once!

### 3. Flask Server (`server.py`)

REST API endpoint for device health checks:

```bash
# Start the server
python server.py
```

**Endpoint**: `GET /alive?id=<device_id>`

**Headers**: `Authorization: <auth_token>` (or `Authorization: Bearer <auth_token>`)

**Response**:
- `200 OK`: Device authenticated successfully, last activity updated
- `400 Bad Request`: Missing device ID parameter
- `401 Unauthorized`: Missing or invalid auth token
- `404 Not Found`: Device not found

**Example**:
```bash
curl "http://localhost:5000/alive?id=your-device-id" \
  -H "Authorization: your-auth-token"
```

### 4. Telegram Bot (`bot.py`)

User-friendly interface for device management:

```bash
# Start the bot
python bot.py
```

**Features**:
- `/start` - Start the bot and see main menu
- **Add Device** - Create a new device with unique name
- **Manage Devices** - View all devices with status indicators:
  - 🟢 Active (last seen within 2 minutes)
  - 🔴 Inactive
  - ⚪ Never connected
- **Device Actions**:
  - Regenerate token (shown only once!)
  - Rename device
  - Delete device
- **Automatic Notifications**: Alerts sent when device is inactive for >1 minute

## Security Features

1. **Token Hashing**: Auth tokens are stored as bcrypt hashes in the database
2. **One-time Display**: Tokens are shown only once during creation/regeneration
3. **Per-device Authentication**: Each device has its own unique credentials
4. **Secure Headers**: Support for both Bearer and plain token formats

## Usage Flow

### Via CLI:

1. Create a device:
   ```bash
   python cli.py create MyServer
   ```
   Save the displayed device ID and auth token!

2. Configure your device to ping the server:
   ```bash
   curl "http://localhost:5000/alive?id=<device-id>" \
     -H "Authorization: <auth-token>"
   ```

### Via Telegram Bot:

1. Start a chat with your bot
2. Click "Add Device"
3. Enter device name
4. Save the displayed credentials
5. Configure your device to ping the server
6. Monitor devices and receive notifications via Telegram

## Database Schema

### source table
- `id` (TEXT, PRIMARY KEY): UUID v4
- `name` (TEXT): Device name
- `auth_token_hash` (TEXT): Bcrypt hash of auth token
- `last_activity` (TIMESTAMP): Last time device pinged the server
- `created_at` (TIMESTAMP): Creation timestamp

### user table
- `id` (INTEGER, PRIMARY KEY): Auto-increment ID
- `telegram_id` (INTEGER, UNIQUE): Telegram user ID
- `username` (TEXT): Telegram username
- `created_at` (TIMESTAMP): Creation timestamp

### device_user table
- `id` (INTEGER, PRIMARY KEY): Auto-increment ID
- `device_id` (TEXT, FOREIGN KEY): Device ID
- `user_id` (INTEGER, FOREIGN KEY): User ID
- `created_at` (TIMESTAMP): Creation timestamp

## Development

The project structure:
```
limon/
├── .env              # Environment variables
├── requirements.txt  # Python dependencies
├── database.py       # Database models and operations
├── cli.py           # Command-line interface
├── server.py        # Flask REST API
├── bot.py           # Telegram bot
├── limon.db         # SQLite database (created after init)
└── README.md        # This file
```

## Getting Your Telegram Bot Token

1. Open Telegram and search for [@BotFather](https://t.me/botfather)
2. Send `/newbot` command
3. Follow the instructions to create your bot
4. Copy the token and add it to `.env` file

## License

MIT
