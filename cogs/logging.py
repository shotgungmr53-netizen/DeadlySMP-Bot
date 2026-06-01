import discord
from discord.ext import commands

from utils.embeds import make_embed
from utils.logger import send_log


class Logging(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.auto_mod_triggers = ["discord.gg/", "discordapp.com/invite/", "discord.com/invite/", "invite/"]

    async def send_log(self, channel_id: int, title: str, description: str, fields=None) -> None:
        await send_log(self.bot, channel_id, title, description, fields)

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message) -> None:
        if message.author.bot or message.guild is None:
            return
        await self.send_log(
            self.bot.config.MESSAGE_LOG_CHANNEL_ID,
            "📝 Message Deleted",
            f"Message by {message.author} ({message.author.id}) deleted in {message.channel.mention}",
            [("Content", message.content or "(embed/attachment)", False), ("Message ID", str(message.id), True)],
        )

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message) -> None:
        if before.author.bot or before.guild is None or before.content == after.content:
            return
        await self.send_log(
            self.bot.config.MESSAGE_LOG_CHANNEL_ID,
            "✏️ Message Edited",
            f"Message by {before.author} ({before.author.id}) edited in {before.channel.mention}",
            [
                ("Before", before.content[:1024] or "None", False),
                ("After", after.content[:1024] or "None", False),
                ("Message ID", str(before.id), True),
            ],
        )

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        await self.send_log(
            self.bot.config.JOIN_LEAVE_CHANNEL_ID,
            "👤 Member Joined",
            f"{member} joined the server.",
            [("User ID", str(member.id), True), ("Account Created", member.created_at.strftime("%Y-%m-%d %H:%M UTC"), True)],
        )

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member) -> None:
        await self.send_log(
            self.bot.config.JOIN_LEAVE_CHANNEL_ID,
            "👤 Member Left",
            f"{member} left the server.",
            [("User ID", str(member.id), True)],
        )

    @commands.Cog.listener()
    async def on_member_ban(self, guild: discord.Guild, user: discord.User) -> None:
        await self.send_log(
            self.bot.config.AUTO_MOD_LOG_CHANNEL_ID,
            "🚨 Member Banned",
            f"{user} was banned from {guild.name}.",
            [("User ID", str(user.id), True)],
        )

    @commands.Cog.listener()
    async def on_member_unban(self, guild: discord.Guild, user: discord.User) -> None:
        await self.send_log(
            self.bot.config.AUTO_MOD_LOG_CHANNEL_ID,
            "🛡️ Member Unbanned",
            f"{user} was unbanned from {guild.name}.",
            [("User ID", str(user.id), True)],
        )

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member) -> None:
        if before.guild is None:
            return
        added = [role for role in after.roles if role not in before.roles]
        removed = [role for role in before.roles if role not in after.roles]
        if added or removed:
            details = ""
            if added:
                details += "Added: " + ", ".join(role.name for role in added) + "\n"
            if removed:
                details += "Removed: " + ", ".join(role.name for role in removed)
            await self.send_log(
                self.bot.config.ROLE_LOG_CHANNEL_ID,
                "🎭 Role Update",
                f"Role changes for {after} ({after.id})",
                [("Details", details or "None", False)],
            )

    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel: discord.abc.GuildChannel) -> None:
        await self.send_log(
            self.bot.config.CHANNEL_LOG_CHANNEL_ID,
            "🔗 Channel Created",
            f"Channel created: {channel.name} ({channel.id})",
            [],
        )

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel: discord.abc.GuildChannel) -> None:
        await self.send_log(
            self.bot.config.CHANNEL_LOG_CHANNEL_ID,
            "🔗 Channel Deleted",
            f"Channel deleted: {channel.name} ({channel.id})",
            [],
        )

    @commands.Cog.listener()
    async def on_guild_channel_update(self, before: discord.abc.GuildChannel, after: discord.abc.GuildChannel) -> None:
        changes = []
        if before.name != after.name:
            changes.append(f"Name: {before.name} -> {after.name}")
        if changes:
            await self.send_log(
                self.bot.config.CHANNEL_LOG_CHANNEL_ID,
                "🔗 Channel Updated",
                f"Channel updated: {after.name} ({after.id})",
                [("Changes", "\n".join(changes), False)],
            )

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent) -> None:
        if payload.guild_id is None:
            return
        guild = self.bot.get_guild(payload.guild_id)
        if guild is None:
            return
        member = guild.get_member(payload.user_id)
        if member is None or member.bot:
            return
        emoji = str(payload.emoji)
        await self.send_log(
            self.bot.config.REACTION_LOG_CHANNEL_ID,
            "🎉 Reaction Added",
            f"{member} reacted with {emoji} on message {payload.message_id}",
            [("Channel ID", str(payload.channel_id), True), ("User ID", str(member.id), True)],
        )

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload: discord.RawReactionActionEvent) -> None:
        if payload.guild_id is None:
            return
        guild = self.bot.get_guild(payload.guild_id)
        if guild is None:
            return
        await self.send_log(
            self.bot.config.REACTION_LOG_CHANNEL_ID,
            "🎉 Reaction Removed",
            f"Reaction {payload.emoji} removed from message {payload.message_id}",
            [("Channel ID", str(payload.channel_id), True), ("User ID", str(payload.user_id), True)],
        )

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState) -> None:
        if member.bot:
            return
        if before.channel is None and after.channel is not None:
            action = "Joined voice"
            description = f"{member} joined {after.channel.name}."
        elif before.channel is not None and after.channel is None:
            action = "Left voice"
            description = f"{member} left {before.channel.name}."
        elif before.channel is not None and after.channel is not None and before.channel != after.channel:
            action = "Moved voice"
            description = f"{member} moved from {before.channel.name} to {after.channel.name}."
        else:
            return
        await self.send_log(
            self.bot.config.VOICE_LOG_CHANNEL_ID,
            f"🔊 {action}",
            description,
            [("User ID", str(member.id), True)],
        )

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or message.guild is None:
            return
        lower = message.content.lower()
        if any(trigger in lower for trigger in self.auto_mod_triggers):
            try:
                await message.delete()
                await self.send_log(
                    self.bot.config.AUTO_MOD_LOG_CHANNEL_ID,
                    "🚨 Auto-Mod Blocked Message",
                    f"Deleted message from {message.author} in {message.channel.mention}",
                    [("Content", message.content[:1024] or "(empty)", False)],
                )
            except discord.Forbidden:
                pass


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Logging(bot))
