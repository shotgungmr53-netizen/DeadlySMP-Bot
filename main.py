import asyncio
import logging
import os
from pathlib import Path

import discord
from discord.ext import commands
from dotenv import load_dotenv

from config import Config
from database import Database
from utils.logger import send_log

ROOT = Path(__file__).parent

def create_bot(config: Config) -> commands.Bot:
    intents = discord.Intents.default()
    intents.message_content = True
    intents.members = True
    intents.guilds = True
    intents.reactions = True
    intents.voice_states = True

    bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)
    bot.config = config
    bot.db = Database(ROOT / "database.db")
    bot.ready_event = asyncio.Event()

    return bot


load_dotenv()
config = Config(ROOT / "config.json")
bot = create_bot(config)
logging.basicConfig(level=logging.INFO)


@bot.event
async def on_ready():
    await bot.wait_until_ready()
    activity = discord.Game(name="Playing DeadlySMP")
    await bot.change_presence(status=discord.Status.online, activity=activity)
    try:
        guild = discord.Object(id=bot.config.GUILD_ID)
        await bot.tree.sync(guild=guild)
        logging.info(f"Synced slash commands for guild {bot.config.GUILD_ID}")
    except Exception as exc:
        logging.warning(f"Failed to sync guild commands: {exc}")

    guild_obj = bot.get_guild(bot.config.GUILD_ID)
    if guild_obj is not None:
        me = guild_obj.me
        if me is not None and me.guild_permissions.change_nickname:
            try:
                await me.edit(nick="DeadlySMP Bot")
            except discord.Forbidden:
                pass
    logging.info(f"Logged in as {bot.user} ({bot.user.id})")


async def setup_cogs():
    for cog_name in [
        "cogs.moderation",
        "cogs.tickets",
        "cogs.logging",
        "cogs.leveling",
        "cogs.utilities",
        "cogs.fun",
        "cogs.reaction_roles",
        "cogs.settings",
        "cogs.ticket_panel",
        "cogs.minecraft",
        "cogs.auto_setup",
    ]:
        await bot.load_extension(cog_name)


@bot.event
async def on_error(event_method, *args, **kwargs):
    logging.exception(f"Error in event {event_method}")


async def main():
    await setup_cogs()
    token = os.getenv("BOT_TOKEN") or config.BOT_TOKEN
    if not token:
        logging.error("No BOT_TOKEN provided in environment or config.json")
        return
    await bot.start(token)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("Shutting down DeadlySMP Bot")
