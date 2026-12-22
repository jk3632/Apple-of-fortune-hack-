import asyncio
import os
from dataclasses import dataclass

import aiohttp
import discord
import yfinance as yf
from discord import app_commands


DISCLAIMER = (
    "Educational analysis only, not financial advice. Markets are risky; "
    "verify the data and consider a licensed financial professional."
)


@dataclass(frozen=True)
class MarketSnapshot:
    symbol: str
    name: str
    currency: str
    price: float | None
    previous_close: float | None
    change_percent: float | None
    volume: int | None
    fifty_two_week_high: float | None
    fifty_two_week_low: float | None


def _number(value, default=None):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


async def get_market_snapshot(symbol: str) -> MarketSnapshot:
    symbol = symbol.upper().strip()
    if not symbol or any(character in symbol for character in "\r\n"):
        raise ValueError("Enter a valid ticker symbol.")

    def fetch():
        ticker = yf.Ticker(symbol)
        info = ticker.info
        price = _number(info.get("regularMarketPrice") or info.get("currentPrice"))
        previous_close = _number(info.get("regularMarketPreviousClose") or info.get("previousClose"))
        change_percent = _number(info.get("regularMarketChangePercent"))

        if change_percent is None and price is not None and previous_close:
            change_percent = ((price - previous_close) / previous_close) * 100

        volume = info.get("regularMarketVolume") or info.get("volume")
        try:
            volume = int(volume)
        except (TypeError, ValueError):
            volume = None

        return MarketSnapshot(
            symbol=symbol,
            name=info.get("shortName") or info.get("longName") or symbol,
            currency=info.get("currency") or "unknown",
            price=price,
            previous_close=previous_close,
            change_percent=change_percent,
            volume=volume,
            fifty_two_week_high=_number(info.get("fiftyTwoWeekHigh")),
            fifty_two_week_low=_number(info.get("fiftyTwoWeekLow")),
        )

    return await asyncio.to_thread(fetch)


def format_snapshot(snapshot: MarketSnapshot) -> str:
    def fmt(value, suffix=""):
        return "n/a" if value is None else f"{value:,.2f}{suffix}"

    change = "n/a" if snapshot.change_percent is None else f"{snapshot.change_percent:+.2f}%"
    volume = "n/a" if snapshot.volume is None else f"{snapshot.volume:,}"
    return (
        f"Symbol: {snapshot.symbol}\n"
        f"Name: {snapshot.name}\n"
        f"Price: {fmt(snapshot.price)} {snapshot.currency}\n"
        f"Previous close: {fmt(snapshot.previous_close)} {snapshot.currency}\n"
        f"Change: {change}\n"
        f"Volume: {volume}\n"
        f"52-week range: {fmt(snapshot.fifty_two_week_low)} - "
        f"{fmt(snapshot.fifty_two_week_high)} {snapshot.currency}"
    )


async def ask_grok(snapshot: MarketSnapshot, horizon: str) -> str:
    api_key = os.getenv("XAI_API_KEY")
    if not api_key:
        raise RuntimeError("XAI_API_KEY is not configured.")

    model = os.getenv("XAI_MODEL", "grok-3-mini")
    prompt = (
        "Act as a cautious educational market-analysis assistant. "
        "Use only the supplied snapshot and state that live market conditions may differ. "
        "Do not claim certainty, predict guaranteed returns, or tell the user to place a trade. "
        "Explain key risks, relevant observations, and 2-3 scenarios. "
        "Keep the response under 700 words.\n\n"
        f"Horizon: {horizon}\n"
        f"Market snapshot:\n{format_snapshot(snapshot)}"
    )

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You provide educational market analysis, not personalized financial advice."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }

    async with aiohttp.ClientSession() as session:
        async with session.post(
            "https://api.x.ai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=aiohttp.ClientTimeout(total=60),
        ) as response:
            body = await response.text()
            if response.status != 200:
                raise RuntimeError(f"Grok API returned HTTP {response.status}: {body[:300]}")

    import json

    data = json.loads(body)
    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError):
        raise RuntimeError("Grok API returned an unexpected response.")


intents = discord.Intents.default()
client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)


@client.event
async def on_ready():
    await tree.sync()
    print(f"Logged in as {client.user}")


@tree.command(name="analyze", description="Get cautious Grok market analysis for a ticker")
@app_commands.describe(symbol="Ticker symbol, for example AAPL or MSFT", horizon="Analysis horizon")
@app_commands.choices(
    horizon=[
        app_commands.Choice(name="Intraday", value="Intraday"),
        app_commands.Choice(name="Short term", value="Short term"),
        app_commands.Choice(name="Long term", value="Long term"),
    ]
)
async def analyze(
    interaction: discord.Interaction,
    symbol: str,
    horizon: app_commands.Choice[str] = "Short term",
):
    await interaction.response.defer(thinking=True)
    try:
        snapshot = await get_market_snapshot(symbol)
        analysis = await ask_grok(snapshot, horizon.value if isinstance(horizon, app_commands.Choice) else horizon)
        response = f"## {snapshot.name} ({snapshot.symbol})\n\n"
        response += f"**Market snapshot**\n```text\n{format_snapshot(snapshot)}\n```\n\n"
        response += f"**Grok analysis**\n{analysis}\n\n**Disclaimer:** {DISCLAIMER}"
        await interaction.followup.send(response[:2000])
    except Exception as error:
        await interaction.followup.send(f"Could not complete the analysis: {error}")


@tree.command(name="market", description="View a basic market snapshot for a ticker")
@app_commands.describe(symbol="Ticker symbol, for example AAPL or MSFT")
async def market(interaction: discord.Interaction, symbol: str):
    await interaction.response.defer(thinking=True)
    try:
        snapshot = await get_market_snapshot(symbol)
        await interaction.followup.send(
            f"## {snapshot.name} ({snapshot.symbol})\n```text\n"
            f"{format_snapshot(snapshot)}\n```\n**Disclaimer:** {DISCLAIMER}"
        )
    except Exception as error:
        await interaction.followup.send(f"Could not retrieve market data: {error}")


@tree.command(name="disclaimer", description="Show the bot's financial-risk disclaimer")
async def disclaimer(interaction: discord.Interaction):
    await interaction.response.send_message(DISCLAIMER)


def main():
    token = os.getenv("DISCORD_BOT_TOKEN")
    if not token:
        raise SystemExit("DISCORD_BOT_TOKEN is not configured.")
    if not os.getenv("XAI_API_KEY"):
        raise SystemExit("XAI_API_KEY is not configured.")
    client.run(token)


if __name__ == "__main__":
    main()
