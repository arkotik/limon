#!/usr/bin/env python3
"""
Telegram bot for device monitoring
"""

import os
import asyncio
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ConversationHandler,
    MessageHandler,
    filters,
    ContextTypes
)
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from dotenv import load_dotenv
from database import (
    init_database,
    create_user,
    get_user_by_telegram_id,
    create_device,
    get_devices_by_user,
    update_device_name,
    regenerate_device_token,
    delete_device,
    get_inactive_devices,
    get_users_for_device,
    get_device
)

# Load environment variables
load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
if not TELEGRAM_BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN not set in environment variables")

# Conversation states
ADD_DEVICE_NAME = 1
RENAME_DEVICE_NAME = 2

# Store temporary data
user_data_store = {}


def get_or_create_user(telegram_id, username=None):
    """Get existing user or create new one"""
    user = get_user_by_telegram_id(telegram_id)
    if user:
        return user['id']
    return create_user(telegram_id, username)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    user_id = get_or_create_user(
        update.effective_user.id,
        update.effective_user.username
    )

    keyboard = [
        [InlineKeyboardButton("Add Device", callback_data="add_device")],
        [InlineKeyboardButton("Manage Devices", callback_data="manage_devices")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        "Welcome to Limon Device Monitor!\n\n"
        "I'll help you monitor your devices and notify you when they go offline.\n\n"
        "Choose an action:",
        reply_markup=reply_markup
    )


async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show main menu"""
    keyboard = [
        [InlineKeyboardButton("Add Device", callback_data="add_device")],
        [InlineKeyboardButton("Manage Devices", callback_data="manage_devices")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    message = "Choose an action:"

    if update.callback_query:
        await update.callback_query.edit_message_text(message, reply_markup=reply_markup)
    else:
        await update.message.reply_text(message, reply_markup=reply_markup)


async def add_device_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start add device conversation"""
    query = update.callback_query
    await query.answer()

    await query.edit_message_text(
        "Please enter a unique name for your device:"
    )

    return ADD_DEVICE_NAME


async def add_device_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle device name input"""
    device_name = update.message.text.strip()
    user_id = get_or_create_user(
        update.effective_user.id,
        update.effective_user.username
    )

    # Check if user already has a device with this name
    devices = get_devices_by_user(user_id)
    for device in devices:
        if device['name'] == device_name:
            keyboard = [[InlineKeyboardButton("Back to Menu", callback_data="menu")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(
                f"You already have a device named '{device_name}'. Please choose a different name.",
                reply_markup=reply_markup
            )
            return ConversationHandler.END

    # Create device
    device_id, auth_token = create_device(device_name, user_id)

    keyboard = [[InlineKeyboardButton("Back to Menu", callback_data="menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"Device created successfully!\n\n"
        f"Device ID:\n`{device_id}`\n\n"
        f"Auth Token:\n`{auth_token}`\n\n"
        f"WARNING: Save these credentials now! The token won't be shown again.\n\n"
        f"Configure your device to send requests to:\n"
        f"`GET /alive?id={device_id}`\n"
        f"with header:\n"
        f"`Authorization: {auth_token}`",
        parse_mode='Markdown',
        reply_markup=reply_markup
    )

    return ConversationHandler.END


async def manage_devices(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show list of devices with management options"""
    query = update.callback_query
    await query.answer()

    user_id = get_or_create_user(
        update.effective_user.id,
        update.effective_user.username
    )

    devices = get_devices_by_user(user_id)

    if not devices:
        keyboard = [[InlineKeyboardButton("Add Device", callback_data="add_device")],
                   [InlineKeyboardButton("Back to Menu", callback_data="menu")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(
            "You don't have any devices yet.",
            reply_markup=reply_markup
        )
        return

    keyboard = []
    for device in devices:
        last_activity = device['last_activity']
        if last_activity:
            last_activity = datetime.fromisoformat(last_activity)
            status = "🟢" if (datetime.now() - last_activity).seconds < 120 else "🔴"
        else:
            status = "⚪"

        keyboard.append([
            InlineKeyboardButton(
                f"{status} {device['name']}",
                callback_data=f"device_{device['id']}"
            )
        ])

    keyboard.append([InlineKeyboardButton("Back to Menu", callback_data="menu")])
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.edit_message_text(
        "Your devices:\n"
        "🟢 Active (within 2 min) | 🔴 Inactive | ⚪ Never connected",
        reply_markup=reply_markup
    )


async def device_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show device details and management options"""
    query = update.callback_query
    await query.answer()

    device_id = query.data.replace("device_", "")
    device = get_device(device_id)

    if not device:
        await query.edit_message_text("Device not found.")
        return

    last_activity = device['last_activity']
    if last_activity:
        last_activity_str = datetime.fromisoformat(last_activity).strftime('%Y-%m-%d %H:%M:%S')
    else:
        last_activity_str = "Never"

    keyboard = [
        [InlineKeyboardButton("Regenerate Token", callback_data=f"regen_{device_id}")],
        [InlineKeyboardButton("Rename", callback_data=f"rename_{device_id}")],
        [InlineKeyboardButton("Delete", callback_data=f"delete_{device_id}")],
        [InlineKeyboardButton("Back", callback_data="manage_devices")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.edit_message_text(
        f"Device: {device['name']}\n"
        f"ID: `{device['id']}`\n"
        f"Last Activity: {last_activity_str}\n",
        parse_mode='Markdown',
        reply_markup=reply_markup
    )


async def regenerate_token(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Regenerate device token"""
    query = update.callback_query
    await query.answer()

    device_id = query.data.replace("regen_", "")
    device = get_device(device_id)

    if not device:
        await query.edit_message_text("Device not found.")
        return

    new_token = regenerate_device_token(device_id)

    keyboard = [[InlineKeyboardButton("Back to Device", callback_data=f"device_{device_id}")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.edit_message_text(
        f"Token regenerated for {device['name']}!\n\n"
        f"New Auth Token:\n`{new_token}`\n\n"
        f"WARNING: Save this token now! It won't be shown again.",
        parse_mode='Markdown',
        reply_markup=reply_markup
    )


async def rename_device_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start rename device conversation"""
    query = update.callback_query
    await query.answer()

    device_id = query.data.replace("rename_", "")
    device = get_device(device_id)

    if not device:
        await query.edit_message_text("Device not found.")
        return ConversationHandler.END

    # Store device_id in user data
    user_data_store[update.effective_user.id] = {'device_id': device_id}

    await query.edit_message_text(
        f"Current name: {device['name']}\n\n"
        f"Please enter the new name for this device:"
    )

    return RENAME_DEVICE_NAME


async def rename_device_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle new device name input"""
    new_name = update.message.text.strip()
    user_id = update.effective_user.id

    if user_id not in user_data_store:
        await update.message.reply_text("Session expired. Please try again.")
        return ConversationHandler.END

    device_id = user_data_store[user_id]['device_id']
    del user_data_store[user_id]

    update_device_name(device_id, new_name)

    keyboard = [[InlineKeyboardButton("Back to Device", callback_data=f"device_{device_id}")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"Device renamed to '{new_name}' successfully!",
        reply_markup=reply_markup
    )

    return ConversationHandler.END


async def delete_device_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Confirm device deletion"""
    query = update.callback_query
    await query.answer()

    device_id = query.data.replace("delete_", "")
    device = get_device(device_id)

    if not device:
        await query.edit_message_text("Device not found.")
        return

    keyboard = [
        [InlineKeyboardButton("Yes, Delete", callback_data=f"delete_confirm_{device_id}")],
        [InlineKeyboardButton("Cancel", callback_data=f"device_{device_id}")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.edit_message_text(
        f"Are you sure you want to delete device '{device['name']}'?\n\n"
        f"This action cannot be undone.",
        reply_markup=reply_markup
    )


async def delete_device_execute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Execute device deletion"""
    query = update.callback_query
    await query.answer()

    device_id = query.data.replace("delete_confirm_", "")
    device = get_device(device_id)

    if not device:
        await query.edit_message_text("Device not found.")
        return

    device_name = device['name']
    delete_device(device_id)

    keyboard = [[InlineKeyboardButton("Back to Menu", callback_data="menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await query.edit_message_text(
        f"Device '{device_name}' deleted successfully.",
        reply_markup=reply_markup
    )


async def check_inactive_devices(context: ContextTypes.DEFAULT_TYPE):
    """Check for inactive devices and notify users"""
    inactive_devices = get_inactive_devices(minutes=1)

    for device in inactive_devices:
        if not device['user_ids']:
            continue

        user_ids = device['user_ids'].split(',')
        last_activity = datetime.fromisoformat(device['last_activity']).strftime('%Y-%m-%d %H:%M:%S')

        for user_id in user_ids:
            users = get_users_for_device(device['id'])
            for user in users:
                if str(user['id']) == user_id:
                    try:
                        await context.bot.send_message(
                            chat_id=user['telegram_id'],
                            text=f"⚠️ Device Alert\n\n"
                                 f"Device '{device['name']}' has been inactive for more than 1 minute.\n"
                                 f"Last activity: {last_activity}"
                        )
                    except Exception as e:
                        print(f"Failed to send notification to user {user['telegram_id']}: {e}")


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel conversation"""
    if update.effective_user.id in user_data_store:
        del user_data_store[update.effective_user.id]

    keyboard = [[InlineKeyboardButton("Back to Menu", callback_data="menu")]]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text("Cancelled.", reply_markup=reply_markup)
    return ConversationHandler.END


def main():
    """Start the bot"""
    # Initialize database
    init_database()

    # Create application
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    # Add device conversation handler
    add_device_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_device_start, pattern="^add_device$")],
        states={
            ADD_DEVICE_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_device_name)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    # Rename device conversation handler
    rename_device_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(rename_device_start, pattern="^rename_")],
        states={
            RENAME_DEVICE_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, rename_device_name)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(add_device_conv)
    application.add_handler(rename_device_conv)
    application.add_handler(CallbackQueryHandler(menu, pattern="^menu$"))
    application.add_handler(CallbackQueryHandler(manage_devices, pattern="^manage_devices$"))
    application.add_handler(CallbackQueryHandler(device_details, pattern="^device_"))
    application.add_handler(CallbackQueryHandler(regenerate_token, pattern="^regen_"))
    application.add_handler(CallbackQueryHandler(delete_device_confirm, pattern="^delete_(?!confirm_)"))
    application.add_handler(CallbackQueryHandler(delete_device_execute, pattern="^delete_confirm_"))

    # Setup scheduler for checking inactive devices
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        check_inactive_devices,
        'interval',
        minutes=1,
        args=[application]
    )
    scheduler.start()

    # Start the bot
    print("Bot started!")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
