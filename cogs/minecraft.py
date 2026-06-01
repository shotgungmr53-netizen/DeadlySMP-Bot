import discord
from discord import app_commands
from discord.ext import commands

from utils.embeds import make_embed

try:
    from mcstatus import JavaServer
    MCSTATUS_AVAILABLE = True
except ImportError:
    MCSTATUS_AVAILABLE = False


class Minecraft(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.server_cache = None
        self.cache_time = 0

    def get_server(self):
        if not MCSTATUS_AVAILABLE:
            return None
        try:
            return JavaServer.lookup(f"{self.bot.config.MINECRAFT_SERVER_IP}:{self.bot.config.MINECRAFT_SERVER_PORT}")
        except Exception:
            return None

    @app_commands.command(name="mcstatus", description="Check DeadlySMP Minecraft server status")
    async def mcstatus(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()
        if not MCSTATUS_AVAILABLE:
            await interaction.followup.send(embed=make_embed("⚠️ Error", "mcstatus library not installed. Run: pip install mcstatus"))
            return

        server = self.get_server()
        if server is None:
            await interaction.followup.send(embed=make_embed("⚠️ Error", "Failed to connect to Minecraft server lookup service."))
            return

        try:
            status = server.status()
            embed = make_embed("🎮 DeadlySMP Minecraft Status", "Server is **ONLINE**")
            embed.add_field(name="Players Online", value=f"{status.players.online}/{status.players.max}", inline=True)
            embed.add_field(name="MOTD", value=status.description or "(No MOTD)", inline=False)
            embed.add_field(name="Version", value=status.version.name, inline=True)
            embed.add_field(name="Latency", value=f"{status.latency:.0f}ms", inline=True)
            await interaction.followup.send(embed=embed)
        except Exception as exc:
            await interaction.followup.send(embed=make_embed("⚠️ Server Offline", f"Could not reach the Minecraft server.\nError: {str(exc)}"))

    @app_commands.command(name="mcplayers", description="List online DeadlySMP players")
    async def mcplayers(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()
        if not MCSTATUS_AVAILABLE:
            await interaction.followup.send(embed=make_embed("⚠️ Error", "mcstatus library not installed."))
            return

        server = self.get_server()
        if server is None:
            await interaction.followup.send(embed=make_embed("⚠️ Error", "Failed to connect to server lookup."))
            return

        try:
            status = server.status()
            query = server.query()
            players = query.players.names
            embed = make_embed("👥 Online Players", f"{len(players)}/{status.players.max}")
            if players:
                embed.add_field(name="Players", value="\n".join(players[:20]), inline=False)
                if len(players) > 20:
                    embed.add_field(name="And more...", value=f"+{len(players) - 20} more", inline=False)
            else:
                embed.description = "No players online."
            await interaction.followup.send(embed=embed)
        except Exception as exc:
            await interaction.followup.send(embed=make_embed("⚠️ Query Failed", f"Could not query players.\nError: {str(exc)}"))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Minecraft(bot))
