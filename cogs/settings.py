import json

import discord
from discord import app_commands
from discord.ext import commands

from utils.embeds import make_embed


def staff_check(interaction: discord.Interaction) -> bool:
    if not interaction.guild or not isinstance(interaction.user, discord.Member):
        return False
    return any(role.id in interaction.client.config.staff_role_ids for role in interaction.user.roles)


def parse_value(raw_value: str, current_value: object) -> object:
    raw_lower = raw_value.lower()
    if isinstance(current_value, bool):
        if raw_lower in {"true", "yes", "1"}:
            return True
        if raw_lower in {"false", "no", "0"}:
            return False
        raise ValueError("Value must be true or false.")
    if isinstance(current_value, int):
        return int(raw_value)
    if isinstance(current_value, float):
        return float(raw_value)
    if isinstance(current_value, list) or isinstance(current_value, dict):
        return json.loads(raw_value)
    return raw_value


class Settings(commands.Cog):
    settings = app_commands.Group(name="settings", description="View and edit bot configuration")
    minecraft = app_commands.Group(name="minecraft", description="Minecraft server settings")

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @settings.command(name="list", description="List editable bot config keys")
    @app_commands.check(staff_check)
    async def list(self, interaction: discord.Interaction) -> None:
        keys = sorted(self.bot.config.data.keys())
        description = "\n".join(keys)
        embed = make_embed("⚙️ Settings Keys", description[:4096])
        embed.add_field(name="Usage", value="/settings view <key>\n/settings set <key> <value>", inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @settings.command(name="view", description="View a configuration value")
    @app_commands.check(staff_check)
    @app_commands.describe(key="Config key to view")
    async def view(self, interaction: discord.Interaction, key: str) -> None:
        if key not in self.bot.config.data:
            await interaction.response.send_message(embed=make_embed("⚠️ Invalid Key", f"The key `{key}` is not in config."), ephemeral=True)
            return
        value = self.bot.config.data[key]
        pretty_value = json.dumps(value, indent=2, ensure_ascii=False) if isinstance(value, (dict, list)) else str(value)
        embed = make_embed("🔍 Settings View", f"**{key}**\n```json\n{pretty_value[:1900]}\n```")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @settings.command(name="set", description="Set a configuration value")
    @app_commands.check(staff_check)
    @app_commands.describe(key="Config key to update", value="New config value")
    async def set(self, interaction: discord.Interaction, key: str, value: str) -> None:
        if key not in self.bot.config.data:
            await interaction.response.send_message(embed=make_embed("⚠️ Invalid Key", f"The key `{key}` is not in config."), ephemeral=True)
            return
        current_value = self.bot.config.data[key]
        try:
            new_value = parse_value(value, current_value)
        except ValueError as exc:
            await interaction.response.send_message(embed=make_embed("⚠️ Value Error", str(exc)), ephemeral=True)
            return
        self.bot.config.update(key, new_value)
        embed = make_embed("✅ Config Updated", f"Updated `{key}` to `{new_value}`.")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @minecraft.command(name="ip", description="View/set Minecraft server IP")
    @app_commands.check(staff_check)
    @app_commands.describe(new_ip="New server IP (optional)")
    async def minecraft_ip(self, interaction: discord.Interaction, new_ip: str | None = None) -> None:
        if new_ip is None:
            current_ip = self.bot.config.MINECRAFT_SERVER_IP
            embed = make_embed("🎮 Minecraft Server IP", f"Current IP: `{current_ip}`\n\nUse `/minecraft ip <new_ip>` to change it.")
            await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            self.bot.config.update("MINECRAFT_SERVER_IP", new_ip)
            embed = make_embed("✅ IP Updated", f"Minecraft server IP changed to: `{new_ip}`")
            await interaction.response.send_message(embed=embed)

    @minecraft.command(name="port", description="View/set Minecraft server port")
    @app_commands.check(staff_check)
    @app_commands.describe(new_port="New server port (optional)")
    async def minecraft_port(self, interaction: discord.Interaction, new_port: int | None = None) -> None:
        if new_port is None:
            current_port = self.bot.config.MINECRAFT_SERVER_PORT
            embed = make_embed("🎮 Minecraft Server Port", f"Current port: `{current_port}`\n\nUse `/minecraft port <new_port>` to change it.")
            await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            if not (1 <= new_port <= 65535):
                await interaction.response.send_message(embed=make_embed("⚠️ Invalid Port", "Port must be between 1 and 65535."), ephemeral=True)
                return
            self.bot.config.update("MINECRAFT_SERVER_PORT", new_port)
            embed = make_embed("✅ Port Updated", f"Minecraft server port changed to: `{new_port}`")
            await interaction.response.send_message(embed=embed)

    @minecraft.command(name="status", description="Show current Minecraft server settings")
    @app_commands.check(staff_check)
    async def minecraft_status(self, interaction: discord.Interaction) -> None:
        ip = self.bot.config.MINECRAFT_SERVER_IP
        port = self.bot.config.MINECRAFT_SERVER_PORT
        embed = make_embed("🎮 Minecraft Server Settings", f"**IP:** `{ip}`\n**Port:** `{port}`\n\nServer address: `{ip}:{port}`")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    async def cog_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError) -> None:
        if isinstance(error, app_commands.CheckFailure):
            await interaction.response.send_message(embed=make_embed("⚠️ Permission Denied", "Only staff roles can edit settings."), ephemeral=True)
        else:
            await interaction.response.send_message(embed=make_embed("⚠️ Error", str(error)), ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Settings(bot))
