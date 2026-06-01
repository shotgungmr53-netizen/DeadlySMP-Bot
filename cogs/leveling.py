import time
from datetime import datetime

import discord
from discord import app_commands
from discord.ext import commands

from utils.embeds import make_embed
from utils.logger import send_log


class Leveling(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.cooldowns: dict[int, float] = {}

    def get_next_level_xp(self, level: int) -> int:
        return (level + 1) * 100

    async def award_xp(self, message: discord.Message) -> None:
        if message.author.bot or message.guild is None:
            return
        excluded_channel_ids = {
            self.bot.config.MESSAGE_LOG_CHANNEL_ID,
            self.bot.config.JOIN_LEAVE_CHANNEL_ID,
            self.bot.config.AUTO_MOD_LOG_CHANNEL_ID,
            self.bot.config.TICKET_LOG_CHANNEL_ID,
            self.bot.config.SUGGESTIONS_CHANNEL_ID,
            self.bot.config.GIVEAWAYS_CHANNEL_ID,
            self.bot.config.POLLS_CHANNEL_ID,
            self.bot.config.ROLES_CHANNEL_ID,
            self.bot.config.VERIFICATION_CHANNEL_ID,
        }
        if message.channel.id in excluded_channel_ids:
            return
        if getattr(message.channel, "category_id", None) in {
            self.bot.config.TICKET_CATEGORY_ID,
            self.bot.config.TICKET_ARCHIVE_CATEGORY_ID,
        }:
            return
        last = self.cooldowns.get(message.author.id, 0)
        now = time.time()
        if now - last < self.bot.config.XP_COOLDOWN_SECONDS:
            return
        self.cooldowns[message.author.id] = now
        row = self.bot.db.fetchone("SELECT xp, level FROM levels WHERE user_id = ?", (message.author.id,))
        if row:
            xp = row["xp"] + self.bot.config.XP_PER_MESSAGE
            level = row["level"]
            self.bot.db.execute("UPDATE levels SET xp = ? WHERE user_id = ?", (xp, message.author.id), commit=True)
        else:
            xp = self.bot.config.XP_PER_MESSAGE
            level = 0
            self.bot.db.execute("INSERT INTO levels (user_id, xp, level) VALUES (?, ?, ?)", (message.author.id, xp, level), commit=True)
        next_xp = self.get_next_level_xp(level)
        if xp >= next_xp:
            await self.level_up(message.author, level + 1, xp)

    async def update_level_roles(self, member: discord.Member, new_level: int) -> None:
        role_map = self.bot.config.level_role_map
        assigned = None
        for threshold, role_id in sorted(role_map.items()):
            role = member.guild.get_role(role_id)
            if role is None:
                continue
            if new_level >= threshold:
                assigned = role
            else:
                if role in member.roles:
                    await member.remove_roles(role, reason="Level role updated")
        if assigned and assigned not in member.roles:
            await member.add_roles(assigned, reason="Level role reward")
            await send_log(
                self.bot,
                self.bot.config.LEVEL_LOG_CHANNEL_ID,
                "🔥 Level Role Assigned",
                f"Assigned {assigned.name} to {member} ({member.id}) for reaching level {new_level}",
                [],
            )

    async def level_up(self, member: discord.Member, new_level: int, xp: int) -> None:
        self.bot.db.execute("UPDATE levels SET level = ? WHERE user_id = ?", (new_level, member.id), commit=True)
        await self.update_level_roles(member, new_level)
        await send_log(
            self.bot,
            self.bot.config.LEVEL_LOG_CHANNEL_ID,
            "🔥 Level Up",
            f"{member} advanced to level {new_level}!",
            [("XP", str(xp), True), ("User ID", str(member.id), True)],
        )

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        await self.award_xp(message)

    @app_commands.command(name="level", description="Show your current level")
    async def level(self, interaction: discord.Interaction, user: discord.Member | None = None) -> None:
        target = user or interaction.user
        if isinstance(target, discord.User) and not isinstance(target, discord.Member):
            target = await interaction.guild.fetch_member(target.id)
        row = self.bot.db.fetchone("SELECT xp, level FROM levels WHERE user_id = ?", (target.id,))
        xp = row["xp"] if row else 0
        level = row["level"] if row else 0
        await interaction.response.send_message(embed=make_embed("🔥 Level Info", f"{target} is level {level} with {xp} XP."))

    @app_commands.command(name="rank", description="Show the server ranking leaderboard")
    async def rank(self, interaction: discord.Interaction) -> None:
        rows = self.bot.db.fetchall("SELECT user_id, xp, level FROM levels ORDER BY level DESC, xp DESC LIMIT 10")
        if not rows:
            await interaction.response.send_message(embed=make_embed("📊 Rank", "No ranking data yet."))
            return
        description = ""
        for idx, row in enumerate(rows, start=1):
            user_id = row["user_id"]
            level = row["level"]
            xp = row["xp"]
            member = interaction.guild.get_member(user_id) if interaction.guild else None
            name = member.display_name if member else f"<@{user_id}>"
            description += f"**#{idx}** {name} — Level {level} — {xp} XP\n"
        await interaction.response.send_message(embed=make_embed("📊 Server Rankings", description))


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Leveling(bot))
