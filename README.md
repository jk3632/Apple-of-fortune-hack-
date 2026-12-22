# Grok Discord Market Analysis Bot

An educational Discord bot that combines a basic Yahoo Finance market snapshot with Grok analysis from xAI.

The bot is read-only. It does not place trades or provide guaranteed results.

## Setup

1. Create a Discord application and bot in the Discord Developer Portal.
2. Enable the application commands scope and invite the bot with the `bot` and `applications.commands` permissions.
3. Create an xAI API key.
4. Install Python dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

5. Copy `.env.example` to `.env` and add:

   ```text
   DISCORD_BOT_TOKEN=...
   XAI_API_KEY=...
   XAI_MODEL=grok-3-mini
   ```

6. Export the values and start the bot:

   ```bash
   set -a && . ./.env && set +a
   python bot.py
   ```

## Commands

- `/market symbol:AAPL` - display a basic market snapshot.
- `/analyze symbol:AAPL horizon:Short term` - display snapshot data and cautious Grok analysis.
- `/disclaimer` - display the educational-use notice.

This project is for educational use only and is not financial advice.
