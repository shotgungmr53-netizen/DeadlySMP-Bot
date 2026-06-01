import random

import discord
from discord import app_commands
from discord.ext import commands

from utils.embeds import make_embed


class Fun(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.eightball_responses = [
            "Absolutely.",
            "No chance.",
            "It is certain.",
            "Ask again later.",
            "Very doubtful.",
            "Yes — definitely.",
            "Better not tell you now.",
        ]

    @app_commands.command(name="8ball", description="Ask the DeadlySMP 8-ball a question")
    @app_commands.describe(question="Your yes/no question")
    async def eightball(self, interaction: discord.Interaction, question: str) -> None:
        answer = random.choice(self.eightball_responses)
        await interaction.response.send_message(embed=make_embed("🎱 8-Ball", f"**Question:** {question}\n**Answer:** {answer}"))

    @app_commands.command(name="coinflip", description="Flip a coin")
    async def coinflip(self, interaction: discord.Interaction) -> None:
        result = random.choice(["Heads", "Tails"])
        await interaction.response.send_message(embed=make_embed("🪙 Coinflip", f"You got **{result}**."))

    @app_commands.command(name="roll", description="Roll a dice")
    @app_commands.describe(die="Die format: d6, d20, etc.")
    async def roll(self, interaction: discord.Interaction, die: str = "d20") -> None:
        count, sides = 1, 20
        if die.startswith("d") and die[1:].isdigit():
            sides = int(die[1:])
        else:
            if "d" in die:
                parts = die.split("d")
                if parts[0].isdigit() and parts[1].isdigit():
                    count = int(parts[0])
                    sides = int(parts[1])
        count = max(1, min(count, 10))
        sides = max(2, min(sides, 1000))
        rolls = [random.randint(1, sides) for _ in range(count)]
        total = sum(rolls)
        await interaction.response.send_message(embed=make_embed("🎲 Roll", f"Rolling {count}d{sides}: {rolls} \nTotal: {total}"))

    @app_commands.command(name="suggest", description="Send a suggestion to the suggestions channel")
    @app_commands.describe(suggestion="Your suggestion text")
    async def suggest(self, interaction: discord.Interaction, suggestion: str) -> None:
        suggestions_channel = self.bot.get_channel(self.bot.config.SUGGESTIONS_CHANNEL_ID)
        if suggestions_channel is None:
            await interaction.response.send_message(embed=make_embed("⚠️ Error", "Suggestions channel not configured."), ephemeral=True)
            return
        embed = make_embed("💡 New Suggestion", suggestion)
        embed.set_author(name=str(interaction.user), icon_url=interaction.user.display_avatar.url)
        message = await suggestions_channel.send(embed=embed)
        await message.add_reaction("👍")
        await message.add_reaction("👎")
        await interaction.response.send_message(embed=make_embed("✅ Suggestion Sent", f"Your suggestion was posted in {suggestions_channel.mention}."), ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Fun(bot))
