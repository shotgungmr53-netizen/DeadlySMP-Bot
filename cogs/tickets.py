import io
import random
import time
from datetime import datetime

import discord
from discord import app_commands
from discord.ext import commands

from utils.embeds import make_embed
from utils.logger import send_log


def is_staff(interaction: discord.Interaction) -> bool:
    return any(role.id in interaction.client.config.staff_role_ids for role in interaction.user.roles if isinstance(interaction.user, discord.Member))

staff_check = is_staff


def ticket_channel_name(user: discord.Member) -> str:
    suffix = random.randint(1000, 9999)
    name = f"ticket-{user.name}-{suffix}".lower()
    return name[:100]


class Tickets(commands.Cog):
    ticket = app_commands.Group(name="ticket", description="Manage support tickets")

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def send_ticket_log(self, title: str, description: str, fields: list[tuple[str, str, bool]]) -> None:
        await send_log(self.bot, self.bot.config.TICKET_LOG_CHANNEL_ID, title, description, fields)

    def build_ticket_overwrites(self, guild: discord.Guild, author: discord.Member) -> dict[discord.Role | discord.Member, discord.PermissionOverwrite]:
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            author: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
        }
        for role_id in self.bot.config.staff_role_ids:
            role = guild.get_role(role_id)
            if role:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
        return overwrites

    async def log_ticket_action(self, interaction: discord.Interaction, action: str, ticket_channel: discord.TextChannel, extra: str = "") -> None:
        await self.send_ticket_log(
            action,
            f"Ticket Channel: {ticket_channel.mention} ({ticket_channel.id})\nModerator: {interaction.user} ({interaction.user.id})\n{extra}",
            [],
        )
        await send_log(
            self.bot,
            self.bot.config.MOD_LOG_CHANNEL_ID,
            action,
            f"Ticket event in {ticket_channel.mention}",
            [("Moderator", str(interaction.user), True), ("Channel ID", str(ticket_channel.id), True)],
        )

    def is_ticket_channel(self, channel: discord.abc.GuildChannel) -> bool:
        return isinstance(channel, discord.TextChannel) and channel.category_id == self.bot.config.TICKET_CATEGORY_ID

    async def get_ticket(self, channel_id: int):
        return self.bot.db.fetchone("SELECT * FROM tickets WHERE ticket_channel_id = ?", (channel_id,))

    @ticket.command(name="create", description="Create a new support ticket")
    @app_commands.describe(topic="Ticket topic")
    async def ticket_create(self, interaction: discord.Interaction, topic: str | None = "General support") -> None:
        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild
        if guild is None:
            return
        category = guild.get_channel(self.bot.config.TICKET_CATEGORY_ID)
        if category is None or not isinstance(category, discord.CategoryChannel):
            await self.send_ticket_log("⚠️ Ticket Create Failed", "Ticket category not found.", [])
            await interaction.followup.send(embed=make_embed("⚠️ Ticket Failed", "Ticket category is not configured."), ephemeral=True)
            return
        name = ticket_channel_name(interaction.user)
        overwrites = self.build_ticket_overwrites(guild, interaction.user)
        channel = await guild.create_text_channel(name, category=category, overwrites=overwrites, topic=f"Ticket opened by {interaction.user}")
        timestamp = int(time.time())
        self.bot.db.execute(
            "INSERT INTO tickets (ticket_channel_id, user_id, topic, status, claimed_by_id, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (channel.id, interaction.user.id, topic, "open", None, timestamp),
            commit=True,
        )
        await channel.send(embed=make_embed("🎫 Ticket Created", f"Welcome {interaction.user.mention}. Staff will be with you soon."))
        await interaction.followup.send(embed=make_embed("✅ Ticket Created", f"Your ticket has been opened: {channel.mention}"), ephemeral=True)
        await self.log_ticket_action(interaction, "🎫 Ticket Created", channel, f"Topic: {topic}")

    @ticket.command(name="close", description="Close the current ticket")
    async def ticket_close(self, interaction: discord.Interaction, reason: str | None = "No reason provided") -> None:
        await interaction.response.defer(ephemeral=True)
        if not isinstance(interaction.channel, discord.TextChannel):
            await interaction.followup.send(embed=make_embed("⚠️ Close Failed", "This command must be used inside a ticket channel."), ephemeral=True)
            return
        ticket = await self.get_ticket(interaction.channel.id)
        if ticket is None:
            await interaction.followup.send(embed=make_embed("⚠️ Close Failed", "This channel is not a ticket."), ephemeral=True)
            return
        archive_category = interaction.guild.get_channel(self.bot.config.TICKET_ARCHIVE_CATEGORY_ID)
        if archive_category is None or not isinstance(archive_category, discord.CategoryChannel):
            await interaction.followup.send(embed=make_embed("⚠️ Close Failed", "Ticket archive category not configured."), ephemeral=True)
            return
        overwrites = interaction.channel.overwrites
        overwrites[interaction.guild.default_role] = discord.PermissionOverwrite(view_channel=False)
        await interaction.channel.edit(category=archive_category, overwrites=overwrites, topic=f"Closed ticket: {reason}")
        self.bot.db.execute("UPDATE tickets SET status = ? WHERE ticket_channel_id = ?", ("closed", interaction.channel.id), commit=True)
        await interaction.followup.send(embed=make_embed("✅ Ticket Closed", f"Ticket closed for reason: {reason}"), ephemeral=True)
        await self.log_ticket_action(interaction, "✅ Ticket Closed", interaction.channel, f"Reason: {reason}")

    @ticket.command(name="add", description="Add a user to the ticket")
    @app_commands.check(staff_check)
    @app_commands.describe(user="User to add to the ticket")
    async def ticket_add(self, interaction: discord.Interaction, user: discord.Member) -> None:
        await interaction.response.defer(ephemeral=True)
        if not isinstance(interaction.channel, discord.TextChannel):
            await interaction.followup.send(embed=make_embed("⚠️ Add Failed", "This command must be used inside a ticket channel."), ephemeral=True)
            return
        await interaction.channel.set_permissions(user, view_channel=True, send_messages=True, read_message_history=True)
        await interaction.followup.send(embed=make_embed("✅ User Added", f"{user.mention} can now see this ticket."), ephemeral=True)
        await self.log_ticket_action(interaction, "➕ Ticket User Added", interaction.channel, f"Added {user} ({user.id})")

    @ticket.command(name="remove", description="Remove a user from the ticket")
    @app_commands.check(staff_check)
    @app_commands.describe(user="User to remove from the ticket")
    async def ticket_remove(self, interaction: discord.Interaction, user: discord.Member) -> None:
        await interaction.response.defer(ephemeral=True)
        if not isinstance(interaction.channel, discord.TextChannel):
            await interaction.followup.send(embed=make_embed("⚠️ Remove Failed", "This command must be used inside a ticket channel."), ephemeral=True)
            return
        await interaction.channel.set_permissions(user, overwrite=None)
        await interaction.followup.send(embed=make_embed("✅ User Removed", f"{user.mention} has been removed from this ticket."), ephemeral=True)
        await self.log_ticket_action(interaction, "➖ Ticket User Removed", interaction.channel, f"Removed {user} ({user.id})")

    @ticket.command(name="rename", description="Rename the current ticket channel")
    @app_commands.check(staff_check)
    @app_commands.describe(new_name="New ticket channel name")
    async def ticket_rename(self, interaction: discord.Interaction, new_name: str) -> None:
        await interaction.response.defer(ephemeral=True)
        if not isinstance(interaction.channel, discord.TextChannel):
            await interaction.followup.send(embed=make_embed("⚠️ Rename Failed", "This command must be used inside a ticket channel."), ephemeral=True)
            return
        await interaction.channel.edit(name=new_name)
        await interaction.followup.send(embed=make_embed("✅ Ticket Renamed", f"Channel renamed to {new_name}."), ephemeral=True)
        await self.log_ticket_action(interaction, "✏️ Ticket Renamed", interaction.channel, f"New name: {new_name}")

    @ticket.command(name="claim", description="Claim responsibility for this ticket")
    @app_commands.check(staff_check)
    async def ticket_claim(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        if not isinstance(interaction.channel, discord.TextChannel):
            await interaction.followup.send(embed=make_embed("⚠️ Claim Failed", "This command must be used inside a ticket channel."), ephemeral=True)
            return
        self.bot.db.execute("UPDATE tickets SET claimed_by_id = ? WHERE ticket_channel_id = ?", (interaction.user.id, interaction.channel.id), commit=True)
        await interaction.followup.send(embed=make_embed("🔥 Ticket Claimed", f"{interaction.user.mention} has claimed this ticket."), ephemeral=True)
        await self.log_ticket_action(interaction, "🔥 Ticket Claimed", interaction.channel, f"Claimed by {interaction.user} ({interaction.user.id})")

    @ticket.command(name="unclaim", description="Unclaim the current ticket")
    @app_commands.check(staff_check)
    async def ticket_unclaim(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        if not isinstance(interaction.channel, discord.TextChannel):
            await interaction.followup.send(embed=make_embed("⚠️ Unclaim Failed", "This command must be used inside a ticket channel."), ephemeral=True)
            return
        self.bot.db.execute("UPDATE tickets SET claimed_by_id = NULL WHERE ticket_channel_id = ?", (interaction.channel.id,), commit=True)
        await interaction.followup.send(embed=make_embed("✅ Ticket Unclaimed", "This ticket is no longer claimed."), ephemeral=True)
        await self.log_ticket_action(interaction, "⭕ Ticket Unclaimed", interaction.channel, "")

    @ticket.command(name="transcript", description="Create a transcript for this ticket")
    @app_commands.check(staff_check)
    async def ticket_transcript(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        if not isinstance(interaction.channel, discord.TextChannel):
            await interaction.followup.send(embed=make_embed("⚠️ Transcript Failed", "This command must be used inside a ticket channel."), ephemeral=True)
            return
        messages = [message async for message in interaction.channel.history(limit=200, oldest_first=True)]
        buffer = io.StringIO()
        for message in messages:
            timestamp = message.created_at.strftime("%Y-%m-%d %H:%M:%S")
            buffer.write(f"[{timestamp}] {message.author}: {message.content}\n")
            if message.attachments:
                for attachment in message.attachments:
                    buffer.write(f" Attachment: {attachment.url}\n")
        buffer.seek(0)
        file = discord.File(fp=io.BytesIO(buffer.getvalue().encode()), filename=f"transcript-{interaction.channel.id}.txt")
        await interaction.followup.send(embed=make_embed("📝 Transcript Created", "Ticket transcript attached."), file=file, ephemeral=True)
        await self.log_ticket_action(interaction, "📝 Transcript Generated", interaction.channel, "")

    @ticket.command(name="list", description="List your open tickets")
    @app_commands.check(lambda interaction: interaction.guild is not None)
    async def ticket_list(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        rows = self.bot.db.fetchall("SELECT ticket_channel_id, status, claimed_by_id, created_at FROM tickets WHERE user_id = ?", (interaction.user.id,))
        if not rows:
            await interaction.followup.send(embed=make_embed("📁 No Tickets", "You have no open tickets."), ephemeral=True)
            return
        description = ""
        for row in rows:
            channel = self.bot.get_channel(row["ticket_channel_id"])
            claimed = f"Claimed by <@{row['claimed_by_id']}>" if row["claimed_by_id"] else "Unclaimed"
            created = datetime.utcfromtimestamp(row["created_at"]).strftime("%Y-%m-%d")
            description += f"• {channel.mention if channel else row['ticket_channel_id']} — {row['status']} — {claimed} — {created}\n"
        await interaction.followup.send(embed=make_embed("🎫 Your Tickets", description), ephemeral=True)

    async def cog_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError) -> None:
        if isinstance(error, app_commands.CheckFailure):
            await interaction.response.send_message(embed=make_embed("⚠️ Permission Denied", "You need access to the server to run this command."), ephemeral=True)
        else:
            await interaction.response.send_message(embed=make_embed("⚠️ Ticket Error", str(error)), ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Tickets(bot))
