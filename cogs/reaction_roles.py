import discord
from discord import app_commands
from discord.ext import commands

from utils.embeds import make_embed


def staff_check(interaction: discord.Interaction) -> bool:
    if not interaction.guild or not isinstance(interaction.user, discord.Member):
        return False
    return any(role.id in interaction.client.config.staff_role_ids for role in interaction.user.roles)


class ReactionRoles(commands.Cog):
    reactionrole = app_commands.Group(name="reactionrole", description="Manage reaction roles")

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    def get_mapping(self, message_id: int, emoji: str):
        return self.bot.db.fetchone(
            "SELECT role_id, channel_id FROM reaction_roles WHERE message_id = ? AND emoji = ?",
            (message_id, emoji),
        )

    @reactionrole.command(name="add", description="Create a reaction role mapping")
    @app_commands.check(staff_check)
    @app_commands.describe(channel="Channel containing the message", message_id="Message ID", emoji="Emoji used", role="Role to assign")
    async def reactionrole_add(self, interaction: discord.Interaction, channel: discord.TextChannel, message_id: str, emoji: str, role: discord.Role) -> None:
        await interaction.response.defer(ephemeral=True)
        try:
            int_message_id = int(message_id)
        except ValueError:
            await interaction.followup.send(embed=make_embed("⚠️ Error", "Message ID must be a number."), ephemeral=True)
            return
        message = await channel.fetch_message(int_message_id)
        if message is None:
            await interaction.followup.send(embed=make_embed("⚠️ Error", "Message not found."), ephemeral=True)
            return
        self.bot.db.execute(
            "INSERT OR REPLACE INTO reaction_roles (message_id, guild_id, channel_id, emoji, role_id) VALUES (?, ?, ?, ?, ?)",
            (int_message_id, interaction.guild.id, channel.id, emoji, role.id),
            commit=True,
        )
        await interaction.followup.send(embed=make_embed("✅ Reaction Role Added", f"{emoji} → {role.name} on message {message_id}"), ephemeral=True)

    @reactionrole.command(name="remove", description="Remove a reaction role mapping")
    @app_commands.check(staff_check)
    @app_commands.describe(message_id="Message ID", emoji="Emoji used")
    async def reactionrole_remove(self, interaction: discord.Interaction, message_id: str, emoji: str) -> None:
        await interaction.response.defer(ephemeral=True)
        try:
            int_message_id = int(message_id)
        except ValueError:
            await interaction.followup.send(embed=make_embed("⚠️ Error", "Message ID must be a number."), ephemeral=True)
            return
        self.bot.db.execute(
            "DELETE FROM reaction_roles WHERE message_id = ? AND emoji = ?",
            (int_message_id, emoji),
            commit=True,
        )
        await interaction.followup.send(embed=make_embed("✅ Reaction Role Removed", f"Removed mapping for {emoji} on message {message_id}"), ephemeral=True)

    @reactionrole.command(name="list", description="List reaction role mappings")
    async def reactionrole_list(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        rows = self.bot.db.fetchall("SELECT message_id, emoji, role_id, channel_id FROM reaction_roles")
        if not rows:
            await interaction.followup.send(embed=make_embed("📋 No Reaction Roles", "No mappings are configured."), ephemeral=True)
            return
        description = ""
        for row in rows:
            channel = self.bot.get_channel(row["channel_id"])
            role = interaction.guild.get_role(row["role_id"]) if interaction.guild else None
            description += f"• Message `{row['message_id']}` in {channel.mention if channel else row['channel_id']} → {row['emoji']} → {role.name if role else row['role_id']}\n"
        await interaction.followup.send(embed=make_embed("📋 Reaction Role Mappings", description), ephemeral=True)

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent) -> None:
        if payload.guild_id is None or payload.user_id == self.bot.user.id:
            return
        mapping = self.get_mapping(payload.message_id, str(payload.emoji))
        if mapping is None:
            return
        guild = self.bot.get_guild(payload.guild_id)
        if guild is None:
            return
        member = guild.get_member(payload.user_id)
        if member is None:
            return
        role = guild.get_role(mapping["role_id"])
        if role:
            await member.add_roles(role, reason="Reaction role assigned")

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload: discord.RawReactionActionEvent) -> None:
        if payload.guild_id is None or payload.user_id == self.bot.user.id:
            return
        mapping = self.get_mapping(payload.message_id, str(payload.emoji))
        if mapping is None:
            return
        guild = self.bot.get_guild(payload.guild_id)
        if guild is None:
            return
        member = guild.get_member(payload.user_id)
        if member is None:
            return
        role = guild.get_role(mapping["role_id"])
        if role:
            await member.remove_roles(role, reason="Reaction role removed")

    async def cog_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError) -> None:
        if isinstance(error, app_commands.CheckFailure):
            await interaction.response.send_message(embed=make_embed("⚠️ Permission Denied", "You need a staff role to configure reaction roles."), ephemeral=True)
        else:
            await interaction.response.send_message(embed=make_embed("⚠️ Reaction Role Error", str(error)), ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ReactionRoles(bot))
