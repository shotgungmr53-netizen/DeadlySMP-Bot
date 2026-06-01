import asyncio
import re
from datetime import datetime

import discord
from discord import app_commands
from discord.ext import commands

from utils.embeds import make_embed
from utils.logger import send_log


def staff_check(interaction: discord.Interaction) -> bool:
    if not interaction.guild:
        return False
    if not isinstance(interaction.user, discord.Member):
        return False
    return any(role.id in interaction.client.config.staff_role_ids for role in interaction.user.roles)


def parse_duration(duration: str | None) -> int | None:
    if duration is None:
        return None
    match = re.match(r"^(\d+)([smhd])$", duration.lower())
    if not match:
        return None
    value = int(match.group(1))
    unit = match.group(2)
    if unit == "s":
        return value
    if unit == "m":
        return value * 60
    if unit == "h":
        return value * 3600
    if unit == "d":
        return value * 86400
    return None


class Moderation(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def log_mod_action(self, title: str, interaction: discord.Interaction, target: str, fields: list[tuple[str, str, bool]]) -> None:
        await send_log(
            self.bot,
            self.bot.config.MOD_LOG_CHANNEL_ID,
            title,
            f"Moderator: {interaction.user} ({interaction.user.id})\nTarget: {target}",
            fields,
        )

    async def send_feedback(self, interaction: discord.Interaction, title: str, description: str) -> None:
        embed = make_embed(title, description)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.check(staff_check)
    @app_commands.command(name="ban", description="Ban a member from DeadlySMP")
    @app_commands.describe(user="Member to ban", reason="Reason for the ban", duration="Optional duration, e.g. 1d, 4h")
    async def ban(self, interaction: discord.Interaction, user: discord.Member, reason: str | None = "No reason provided", duration: str | None = None) -> None:
        await interaction.response.defer(ephemeral=True)
        try:
            await interaction.guild.ban(user, reason=reason, delete_message_days=0)
            await self.send_feedback(interaction, "🔴 User Banned", f"{user.mention} has been banned. Reason: {reason}")
            await self.log_mod_action(
                "⚔️ Ban Executed",
                interaction,
                f"{user} ({user.id})",
                [
                    ("Reason", reason, False),
                    ("Duration", duration or "Permanent", True),
                    ("User ID", str(user.id), True),
                ],
            )
        except Exception as exc:
            await self.send_feedback(interaction, "⚠️ Ban Failed", str(exc))

    @app_commands.check(staff_check)
    @app_commands.command(name="unban", description="Unban a user by username#discriminator")
    @app_commands.describe(user="User to unban", reason="Reason for the unban")
    async def unban(self, interaction: discord.Interaction, user: str, reason: str | None = "No reason provided") -> None:
        await interaction.response.defer(ephemeral=True)
        banned = await interaction.guild.bans()
        target = next((entry for entry in banned if str(entry.user) == user), None)
        if target is None:
            await self.send_feedback(interaction, "⚠️ Unban Failed", "User not found in ban list.")
            return
        await interaction.guild.unban(target.user, reason=reason)
        await self.send_feedback(interaction, "🛡️ User Unbanned", f"{target.user} is now unbanned.")
        await self.log_mod_action(
            "🛡️ Unban Executed",
            interaction,
            f"{target.user} ({target.user.id})",
            [("Reason", reason, False), ("User ID", str(target.user.id), True)],
        )

    @app_commands.check(staff_check)
    @app_commands.command(name="kick", description="Kick a member from the server")
    @app_commands.describe(user="Member to kick", reason="Reason for the kick")
    async def kick(self, interaction: discord.Interaction, user: discord.Member, reason: str | None = "No reason provided") -> None:
        await interaction.response.defer(ephemeral=True)
        try:
            await interaction.guild.kick(user, reason=reason)
            await self.send_feedback(interaction, "🔴 User Kicked", f"{user.mention} was kicked. Reason: {reason}")
            await self.log_mod_action(
                "⚔️ Kick Executed",
                interaction,
                f"{user} ({user.id})",
                [("Reason", reason, False), ("User ID", str(user.id), True)],
            )
        except Exception as exc:
            await self.send_feedback(interaction, "⚠️ Kick Failed", str(exc))

    async def schedule_unmute(self, member: discord.Member, duration_seconds: int) -> None:
        await asyncio.sleep(duration_seconds)
        try:
            role = member.guild.get_role(self.bot.config.ROLE_TEMP_MUTE_ID)
            if role and role in member.roles:
                await member.remove_roles(role, reason="Temporary mute expired")
        except Exception:
            pass

    @app_commands.check(staff_check)
    @app_commands.command(name="mute", description="Mute a member with Temp-Mute role")
    @app_commands.describe(user="Member to mute", duration="Duration e.g. 15m, 1h", reason="Reason for the mute")
    async def mute(self, interaction: discord.Interaction, user: discord.Member, duration: str | None = None, reason: str | None = "No reason provided") -> None:
        await interaction.response.defer(ephemeral=True)
        role = interaction.guild.get_role(self.bot.config.ROLE_TEMP_MUTE_ID)
        if role is None:
            await self.send_feedback(interaction, "⚠️ Mute Failed", "Temp-Mute role not configured.")
            return
        try:
            await user.add_roles(role, reason=reason)
            await self.send_feedback(interaction, "🔴 User Muted", f"{user.mention} has been muted. Reason: {reason}")
            await self.log_mod_action(
                "🩸 Mute Executed",
                interaction,
                f"{user} ({user.id})",
                [("Reason", reason, False), ("Duration", duration or "Until unmuted", True), ("User ID", str(user.id), True)],
            )
            seconds = parse_duration(duration)
            if seconds:
                self.bot.loop.create_task(self.schedule_unmute(user, seconds))
        except Exception as exc:
            await self.send_feedback(interaction, "⚠️ Mute Failed", str(exc))

    @app_commands.check(staff_check)
    @app_commands.command(name="unmute", description="Remove Temp-Mute from a member")
    @app_commands.describe(user="Member to unmute")
    async def unmute(self, interaction: discord.Interaction, user: discord.Member) -> None:
        await interaction.response.defer(ephemeral=True)
        role = interaction.guild.get_role(self.bot.config.ROLE_TEMP_MUTE_ID)
        if role is None:
            await self.send_feedback(interaction, "⚠️ Unmute Failed", "Temp-Mute role not configured.")
            return
        try:
            await user.remove_roles(role, reason="Manual unmute")
            await self.send_feedback(interaction, "🛡️ User Unmuted", f"{user.mention} has been unmuted.")
            await self.log_mod_action(
                "🛡️ Unmute Executed",
                interaction,
                f"{user} ({user.id})",
                [("User ID", str(user.id), True)],
            )
        except Exception as exc:
            await self.send_feedback(interaction, "⚠️ Unmute Failed", str(exc))

    @app_commands.check(staff_check)
    @app_commands.command(name="warn", description="Warn a member")
    @app_commands.describe(user="Member to warn", reason="Reason for the warning")
    async def warn(self, interaction: discord.Interaction, user: discord.Member, reason: str | None = "No reason provided") -> None:
        await interaction.response.defer(ephemeral=True)
        self.bot.db.execute(
            "INSERT INTO warnings (user_id, moderator_id, reason, timestamp) VALUES (?, ?, ?, strftime('%s','now'))",
            (user.id, interaction.user.id, reason),
            commit=True,
        )
        await self.send_feedback(interaction, "⚠️ User Warned", f"{user.mention} has been warned. Reason: {reason}")
        await send_log(
            self.bot,
            self.bot.config.WARNINGS_LOG_CHANNEL_ID,
            "⚠️ Warning Issued",
            f"Moderator: {interaction.user} ({interaction.user.id})\nTarget: {user} ({user.id})",
            [("Reason", reason, False)],
        )
        await self.log_mod_action(
            "⚠️ Warning Issued",
            interaction,
            f"{user} ({user.id})",
            [("Reason", reason, False)],
        )

    @app_commands.check(staff_check)
    @app_commands.command(name="warnings", description="View warnings for a member")
    @app_commands.describe(user="Member to view warnings for")
    async def warnings(self, interaction: discord.Interaction, user: discord.Member) -> None:
        await interaction.response.defer(ephemeral=True)
        rows = self.bot.db.fetchall("SELECT moderator_id, reason, timestamp FROM warnings WHERE user_id = ?", (user.id,))
        if not rows:
            await self.send_feedback(interaction, "✅ No Warnings", f"{user.mention} has no warnings.")
            return
        fields = []
        for idx, row in enumerate(rows, start=1):
            ts = datetime.utcfromtimestamp(row["timestamp"]).strftime("%Y-%m-%d %H:%M UTC")
            fields.append((f"Warning {idx}", f"Moderator: <@{row['moderator_id']}>\nReason: {row['reason']}\nDate: {ts}", False))
        embed = make_embed("⚠️ Warning History", f"Warnings for {user}")
        for name, value, inline in fields[:5]:
            embed.add_field(name=name, value=value, inline=inline)
        await interaction.followup.send(embed=embed)

    @app_commands.check(staff_check)
    @app_commands.command(name="clearwarnings", description="Clear all warnings for a member")
    @app_commands.describe(user="Member to clear warnings for")
    async def clearwarnings(self, interaction: discord.Interaction, user: discord.Member) -> None:
        await interaction.response.defer(ephemeral=True)
        self.bot.db.execute("DELETE FROM warnings WHERE user_id = ?", (user.id,), commit=True)
        await self.send_feedback(interaction, "✅ Warnings Cleared", f"All warnings for {user.mention} have been removed.")
        await self.log_mod_action(
            "🧹 Warnings Cleared",
            interaction,
            f"{user} ({user.id})",
            [],
        )

    @app_commands.check(staff_check)
    @app_commands.command(name="purge", description="Delete recent messages")
    @app_commands.describe(amount="Number of messages to delete", user="Optional user filter")
    async def purge(self, interaction: discord.Interaction, amount: int, user: discord.User | None = None) -> None:
        await interaction.response.defer(ephemeral=True)
        channel = interaction.channel
        if not isinstance(channel, discord.TextChannel):
            await self.send_feedback(interaction, "⚠️ Purge Failed", "This command must be used in a text channel.")
            return
        def predicate(message: discord.Message) -> bool:
            return user is None or message.author.id == user.id
        deleted = await channel.purge(limit=amount, check=predicate)
        await self.send_feedback(interaction, "🧹 Purge Complete", f"Deleted {len(deleted)} messages.")
        await self.log_mod_action(
            "🧹 Purge Executed",
            interaction,
            f"Channel: {channel.name} ({channel.id})",
            [("Amount", str(len(deleted)), True), ("User Filter", str(user) if user else "None", True)],
        )

    async def compute_channel(self, interaction: discord.Interaction, channel: discord.TextChannel | None = None) -> discord.TextChannel | None:
        return channel if channel else interaction.channel if isinstance(interaction.channel, discord.TextChannel) else None

    @app_commands.check(staff_check)
    @app_commands.command(name="lock", description="Lock a channel for @everyone")
    @app_commands.describe(channel="Channel to lock")
    async def lock(self, interaction: discord.Interaction, channel: discord.TextChannel | None = None) -> None:
        await interaction.response.defer(ephemeral=True)
        target_channel = await self.compute_channel(interaction, channel)
        if target_channel is None:
            await self.send_feedback(interaction, "⚠️ Lock Failed", "Channel not found.")
            return
        overwrite = target_channel.overwrites_for(interaction.guild.default_role)
        overwrite.send_messages = False
        await target_channel.set_permissions(interaction.guild.default_role, overwrite=overwrite)
        await self.send_feedback(interaction, "🔒 Channel Locked", f"{target_channel.mention} is now locked.")
        await self.log_mod_action(
            "🔒 Channel Locked",
            interaction,
            f"Channel: {target_channel.name} ({target_channel.id})",
            [],
        )

    @app_commands.check(staff_check)
    @app_commands.command(name="unlock", description="Unlock a channel for @everyone")
    @app_commands.describe(channel="Channel to unlock")
    async def unlock(self, interaction: discord.Interaction, channel: discord.TextChannel | None = None) -> None:
        await interaction.response.defer(ephemeral=True)
        target_channel = await self.compute_channel(interaction, channel)
        if target_channel is None:
            await self.send_feedback(interaction, "⚠️ Unlock Failed", "Channel not found.")
            return
        overwrite = target_channel.overwrites_for(interaction.guild.default_role)
        overwrite.send_messages = True
        await target_channel.set_permissions(interaction.guild.default_role, overwrite=overwrite)
        await self.send_feedback(interaction, "🔓 Channel Unlocked", f"{target_channel.mention} is now unlocked.")
        await self.log_mod_action(
            "🔓 Channel Unlocked",
            interaction,
            f"Channel: {target_channel.name} ({target_channel.id})",
            [],
        )

    @app_commands.check(staff_check)
    @app_commands.command(name="slowmode", description="Set slowmode on a channel")
    @app_commands.describe(channel="Channel to set slowmode on", duration="Seconds of slowmode")
    async def slowmode(self, interaction: discord.Interaction, duration: int, channel: discord.TextChannel | None = None) -> None:
        await interaction.response.defer(ephemeral=True)
        target_channel = await self.compute_channel(interaction, channel)
        if target_channel is None:
            await self.send_feedback(interaction, "⚠️ Slowmode Failed", "Channel not found.")
            return
        await target_channel.edit(slowmode_delay=duration)
        await self.send_feedback(interaction, "⏱️ Slowmode Set", f"{target_channel.mention} now has {duration}s slowmode.")
        await self.log_mod_action(
            "⏱️ Slowmode Changed",
            interaction,
            f"Channel: {target_channel.name} ({target_channel.id})",
            [("Duration", f"{duration}s", True)],
        )

    @app_commands.check(staff_check)
    @app_commands.command(name="nuke", description="Clone and delete a channel to nuke it")
    @app_commands.describe(channel="Channel to nuke")
    async def nuke(self, interaction: discord.Interaction, channel: discord.TextChannel | None = None) -> None:
        await interaction.response.defer(ephemeral=True)
        target_channel = await self.compute_channel(interaction, channel)
        if target_channel is None:
            await self.send_feedback(interaction, "⚠️ Nuke Failed", "Channel not found.")
            return
        new_channel = await target_channel.clone(reason="Nuked by staff command")
        await target_channel.delete()
        await new_channel.send(embed=make_embed("💥 Channel Nuked", "This channel has been reset."))
        await self.send_feedback(interaction, "💥 Channel Nuked", f"{new_channel.mention} has been recreated.")
        await self.log_mod_action(
            "💥 Channel Nuked",
            interaction,
            f"Old channel: {target_channel.name} ({target_channel.id})",
            [("New Channel", f"{new_channel.name} ({new_channel.id})", True)],
        )

    @app_commands.check(staff_check)
    @app_commands.command(name="softban", description="Softban a user by banning and immediately unbanning")
    @app_commands.describe(user="User to softban", reason="Reason for the softban")
    async def softban(self, interaction: discord.Interaction, user: discord.Member, reason: str | None = "No reason provided") -> None:
        await interaction.response.defer(ephemeral=True)
        try:
            await interaction.guild.ban(user, reason=reason, delete_message_days=1)
            await interaction.guild.unban(user, reason="Softban expiration")
            await self.send_feedback(interaction, "🔴 Softban Complete", f"{user.mention} has been softbanned.")
            await self.log_mod_action(
                "⚔️ Softban Executed",
                interaction,
                f"{user} ({user.id})",
                [("Reason", reason, False)],
            )
        except Exception as exc:
            await self.send_feedback(interaction, "⚠️ Softban Failed", str(exc))

    async def cog_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError) -> None:
        if isinstance(error, app_commands.CheckFailure):
            embed = make_embed("⚠️ Permission Denied", "You need a staff role to use this command.")
            await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            await interaction.response.send_message(embed=make_embed("⚠️ Command Error", str(error)), ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Moderation(bot))
