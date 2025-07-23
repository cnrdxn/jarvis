#!/usr/bin/env python3
"""
Telegram Client for Jarvis Home Assistant

A secure polling-based Telegram bot that acts as another interface to the brain.py server.
Similar to manual_input.py but triggered by Telegram messages instead of console input.

Security Features:
- User ID whitelisting (only specific user can interact)
- Polling-based (no webhooks, no open ports)
- Comprehensive logging of access attempts
- Group/channel message rejection
- Rate limiting protection

Usage:
    python3 -m ecosystem.telegram_client [--port 8001] [--user-id YOUR_USER_ID]
    
Configuration:
    Bot token is automatically loaded from classes/conf.conf under [API_KEYS] telegram-api
"""

import asyncio
import websockets
import json
import logging
import argparse
import time
import sys
import os
from typing import Optional
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# Add the parent directory to the path so we can import from classes/
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from classes.Config import Config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [TELEGRAM CLIENT] %(levelname)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# Suppress noisy libraries
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("telegram").setLevel(logging.WARNING)

class JarvisTelegramClient:
    def __init__(self, brain_port: int = 8001, authorized_user_id: Optional[int] = None):
        """
        Initialize the Telegram client for Jarvis
        
        Args:
            brain_port: Port where brain.py server is running
            authorized_user_id: Telegram user ID allowed to use the bot (None = allow first user and log their ID)
        """
        # Load configuration
        self.config = Config()
        self.bot_token = self.config.get_key("API_KEYS", "telegram-api")
        
        self.brain_port = brain_port
        self.authorized_user_id = authorized_user_id
        self.brain_uri = f"ws://localhost:{brain_port}"
        
        # Rate limiting: track last message time per user to prevent spam
        self.user_last_message = {}
        self.rate_limit_seconds = 2  # Minimum seconds between messages per user
        
        # Initialize Telegram application with polling
        self.application = Application.builder().token(self.bot_token).build()
        
        # Add handlers
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("status", self.status_command))
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        
        logger.info("Jarvis Telegram client initialized")
        logger.info(f"Brain server: {self.brain_uri}")
        logger.info(f"Bot token loaded from config: {self.bot_token[:10]}...{self.bot_token[-10:]}")
        if self.authorized_user_id:
            logger.info(f"Authorized user ID: {self.authorized_user_id}")
        else:
            logger.warning("No user ID specified - will authorize first user who messages the bot")

    def is_user_authorized(self, user_id: int) -> bool:
        """
        Check if user is authorized to use the bot
        
        Args:
            user_id: Telegram user ID to check
            
        Returns:
            True if authorized, False otherwise
        """
        if self.authorized_user_id is None:
            # First user to message gets authorized
            self.authorized_user_id = user_id
            logger.info(f"First user authorized: {user_id}")
            return True
        
        return user_id == self.authorized_user_id

    def is_rate_limited(self, user_id: int) -> bool:
        """
        Check if user is rate limited
        
        Args:
            user_id: Telegram user ID to check
            
        Returns:
            True if rate limited, False otherwise
        """
        now = time.time()
        last_message = self.user_last_message.get(user_id, 0)
        
        if now - last_message < self.rate_limit_seconds:
            return True
            
        self.user_last_message[user_id] = now
        return False

    async def wait_for_brain_response(self, websocket) -> tuple[bool, str]:
        """
        Wait for brain.py to finish processing and capture response text
        
        Args:
            websocket: WebSocket connection to brain.py
            
        Returns:
            (success: bool, response_text: str)
        """
        try:
            timeout_seconds = 300  # 5 minutes timeout (same as manual_input.py)
            
            async def wait_for_done():
                response_text = ""
                async for message in websocket:
                    logger.debug(f"Received from brain: {message}")
                    try:
                        data = json.loads(message)
                        if data.get("status") == "complete":
                            return True, response_text
                    except json.JSONDecodeError:
                        # This is Jarvis's text response
                        response_text = message
                        continue
                return False, response_text
            
            # Wait for completion or timeout
            done_task = asyncio.create_task(wait_for_done())
            timeout_task = asyncio.create_task(asyncio.sleep(timeout_seconds))
            
            done, _ = await asyncio.wait(
                [done_task, timeout_task],
                return_when=asyncio.FIRST_COMPLETED
            )
            
            if timeout_task in done:
                logger.error("Brain response timeout (5 minutes)")
                timeout_task.cancel()
                return False, ""
                
            timeout_task.cancel()
            return done_task.result()
            
        except Exception as e:
            logger.error(f"Error waiting for brain response: {e}")
            return False, ""

    async def send_to_brain(self, message: str) -> tuple[bool, str]:
        """
        Send message to brain.py server using WebSocket (same as manual_input.py)
        
        Args:
            message: User message to send to Jarvis
            
        Returns:
            (success: bool, response_text: str)
        """
        try:
            async with websockets.connect(
                self.brain_uri, 
                ping_interval=None, 
                ping_timeout=None
            ) as websocket:
                # Send client type identification first
                await websocket.send("CLIENT_TYPE:text")
                logger.info(f"Sending to brain: {message[:50]}...")
                
                # Send message using brain.py protocol
                await websocket.send(message)
                await websocket.send("__END_OF_TRANSMISSION__")
                
                # Wait for brain to finish processing and get response
                success, response_text = await self.wait_for_brain_response(websocket)
                
                if success:
                    logger.info("Brain processing completed successfully")
                else:
                    logger.error("Brain processing failed or timed out")
                    
                return success, response_text
                
        except ConnectionRefusedError:
            logger.error("Could not connect to brain.py - is it running on port 8001?")
            return False, ""
        except Exception as e:
            logger.error(f"Error communicating with brain: {e}")
            return False, ""

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        user_id = update.effective_user.id
        
        # Security check
        if not self.is_user_authorized(user_id):
            logger.warning(f"Unauthorized start attempt from user {user_id} (@{update.effective_user.username})")
            return  # Silently ignore unauthorized users
        
        logger.info(f"Start command from authorized user {user_id}")
        
        welcome_msg = (
            "Telegram Interface Active\n\n"
            "You can now send messages directly.\n"
            "Available skills:\n"
            "• Calendar management\n"
            "• Weather updates\n" 
            "• Smart home control\n"
            "• News briefings\n"
            "• And more...\n\n"
            "Just type your message to get started!"
        )
        
        await update.message.reply_text(welcome_msg)

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        user_id = update.effective_user.id
        
        # Security check
        if not self.is_user_authorized(user_id):
            logger.warning(f"Unauthorized help attempt from user {user_id} (@{update.effective_user.username})")
            return
            
        help_msg = (
            "🔹 Available Commands:\n"
            "/start - Initialize Jarvis\n"
            "/help - Show this help\n"
            "/status - Check brain connection\n\n"
            "🔹 Usage:\n"
            "Send any message to chat with Jarvis.\n"
            "He can help with calendar, weather, smart home, news, and more.\n\n"
            "🔒 Security: This bot only responds to your user ID."
        )
        
        await update.message.reply_text(help_msg)

    async def status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /status command - test brain connection"""
        user_id = update.effective_user.id
        
        # Security check  
        if not self.is_user_authorized(user_id):
            logger.warning(f"Unauthorized status attempt from user {user_id} (@{update.effective_user.username})")
            return
            
        await update.message.reply_text("🔄 Testing brain connection...")
        
        # Test connection to brain.py
        try:
            async with websockets.connect(self.brain_uri, ping_interval=None, ping_timeout=None) as websocket:
                # Send client type identification first
                await websocket.send("CLIENT_TYPE:text")
                await websocket.send("status check")
                await websocket.send("__END_OF_TRANSMISSION__")
                
                success, _ = await self.wait_for_brain_response(websocket)
                
                if success:
                    await update.message.reply_text("✅ Brain connection: OK\nJarvis is ready!")
                else:
                    await update.message.reply_text("⚠️ Brain connection: Timeout\nJarvis may be busy.")
                    
        except ConnectionRefusedError:
            await update.message.reply_text("❌ Brain connection: FAILED\nIs brain.py running on port 8001?")
        except Exception as e:
            await update.message.reply_text(f"❌ Brain connection: ERROR\n{str(e)}")

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """
        Handle incoming text messages - the main interaction with Jarvis
        """
        user_id = update.effective_user.id
        username = update.effective_user.username or "Unknown"
        message_text = update.message.text
        
        # Security checks
        if update.message.chat.type != 'private':
            logger.warning(f"Ignoring group/channel message from {user_id} (@{username})")
            return
            
        if not self.is_user_authorized(user_id):
            logger.warning(f"Unauthorized message from user {user_id} (@{username}): {message_text[:50]}...")
            # Silently ignore - don't respond to unauthorized users
            return
            
        if self.is_rate_limited(user_id):
            logger.warning(f"Rate limited user {user_id} (@{username})")
            await update.message.reply_text("⏳ Please wait a moment between messages.")
            return
        
        logger.info(f"Processing message from {user_id} (@{username}): {message_text[:50]}...")
        
        # Show typing indicator while processing
        await context.bot.send_chat_action(chat_id=update.effective_chat.id, action='typing')
        
        # Send to brain.py
        success, response_text = await self.send_to_brain(message_text)
        
        if success and response_text:
            await update.message.reply_text(response_text)
        elif success:
            await update.message.reply_text(
                "✅ Jarvis has processed your message.\n"
                "Check your speakers/audio output for his response!"
            )
        else:
            await update.message.reply_text(
                "❌ Sorry, I couldn't reach Jarvis right now.\n"
                "Please check that brain.py is running and try again."
            )

    def start_polling(self):
        """Start the Telegram bot with polling"""
        logger.info("Starting Telegram bot with polling...")
        logger.info("Bot is now listening for messages. Send /start to begin.")
        
        # Start polling - this runs forever (synchronous method)
        self.application.run_polling(
            poll_interval=1.0,  # Check for messages every second
            timeout=30,         # HTTP timeout for requests
            drop_pending_updates=True  # Ignore messages sent while bot was offline
        )

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="Jarvis Telegram Client")
    parser.add_argument("--port", type=int, default=8001, help="Brain server port (default: 8001)")
    parser.add_argument("--user-id", type=int, help="Authorized Telegram user ID (optional)")
    
    args = parser.parse_args()
    
    # Create and start client (token loaded automatically from config)
    client = JarvisTelegramClient(
        brain_port=args.port,
        authorized_user_id=args.user_id
    )
    
    try:
        client.start_polling()  # This is now synchronous
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Bot error: {e}")

if __name__ == "__main__":
    main()