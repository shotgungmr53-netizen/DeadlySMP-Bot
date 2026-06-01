import discord
from discord import app_commands
from discord.ext import commands

from utils.embeds import make_embed


class Utilities(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="help", description="Show DeadlySMP bot commands")
    async def help(self, interaction: discord.Interaction) -> None:
        embed = make_embed("⚔️ DeadlySMP Bot Help", "Slash commands grouped by category")
        embed.add_field(name="Moderation", value="/ban /unban /kick /mute /unmute /warn /warnings /clearwarnings /purge /lock /unlock /slowmode /nuke /softban", inline=False)
        embed.add_field(name="Tickets", value="/ticket-create /ticket-close /ticket-add /ticket-remove /ticket-rename /ticket-claim /ticket-unclaim /ticket-transcript /ticket-list", inline=False)
        embed.add_field(name="Utility", value="/ping /serverinfo /userinfo /rules /ip /about", inline=False)
        embed.add_field(name="Fun", value="/8ball /coinflip /roll /suggest", inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="ping", description="Check bot latency")
    async def ping(self, interaction: discord.Interaction) -> None:
        latency_ms = round(self.bot.latency * 1000)
        await interaction.response.send_message(embed=make_embed("🩸 Pong!", f"Latency: {latency_ms}ms"))

    @app_commands.command(name="serverinfo", description="Show server information")
    async def serverinfo(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(embed=make_embed("⚠️ Error", "This command can only be used in the server."), ephemeral=True)
            return
        embed = make_embed("🌐 Server Info", guild.description or "DeadlySMP Discord server")
        embed.add_field(name="Name", value=guild.name, inline=True)
        embed.add_field(name="ID", value=str(guild.id), inline=True)
        embed.add_field(name="Owner", value=str(guild.owner), inline=True)
        embed.add_field(name="Members", value=str(guild.member_count), inline=True)
        embed.add_field(name="Created", value=guild.created_at.strftime("%Y-%m-%d"), inline=True)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="userinfo", description="Show information about a user")
    @app_commands.describe(user="User to inspect")
    async def userinfo(self, interaction: discord.Interaction, user: discord.Member | None = None) -> None:
        target = user or interaction.user
        embed = make_embed("💀 User Info", f"Information for {target}")
        embed.add_field(name="ID", value=str(target.id), inline=True)
        embed.add_field(name="Joined", value=target.joined_at.strftime("%Y-%m-%d") if target.joined_at else "Unknown", inline=True)
        embed.add_field(name="Account Created", value=target.created_at.strftime("%Y-%m-%d"), inline=True)
        embed.add_field(name="Top Role", value=str(target.top_role), inline=True)
        embed.add_field(name="Roles", value=", ".join(role.name for role in target.roles if role.name != "@everyone") or "None", inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="rules", description="Display the server rules")
    async def rules(self, interaction: discord.Interaction) -> None:
        rules = self.bot.config.RULES_TEXT
        description = "\n".join(f"**{idx}.** {rule}" for idx, rule in enumerate(rules, start=1))
        await interaction.response.send_message(embed=make_embed("📜 Server Rules", description))

    @app_commands.command(name="ip", description="Show the DeadlySMP server IP")
    async def ip(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(embed=make_embed("🌐 DeadlySMP IP", self.bot.config.SERVER_IP))

    @app_commands.command(name="about", description="Learn about DeadlySMP Bot")
    async def about(self, interaction: discord.Interaction) -> None:
        embed = make_embed("🛡️ About DeadlySMP Bot", "Custom server integration with moderation, tickets, leveling, logging, and community utilities.")
        embed.add_field(name="Brand", value="DeadlySMP", inline=True)
        embed.add_field(name="Style", value="Crimson / red embeds", inline=True)
        embed.add_field(name="Developer", value="DeadlySMP Bot", inline=False)
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Utilities(bot))
