import discord
from discord import app_commands
from discord.ext import commands

from utils.embeds import make_embed


class TicketPanelButton(discord.ui.Button):
    def __init__(self, bot: commands.Bot):
        super().__init__(style=discord.ButtonStyle.red, label="Create Ticket", emoji="🎫")
        self.bot = bot

    async def callback(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        ticket_role = interaction.guild.get_role(self.bot.config.TICKET_PANEL_ROLE_ID)
        if ticket_role is None:
            await interaction.followup.send(embed=make_embed("⚠️ Error", "Ticket panel role not configured."), ephemeral=True)
            return
        if not isinstance(interaction.user, discord.Member):
            await interaction.followup.send(embed=make_embed("⚠️ Error", "User not found."), ephemeral=True)
            return
        if ticket_role not in interaction.user.roles:
            await interaction.followup.send(embed=make_embed("⚠️ Access Denied", f"You need the {ticket_role.mention} role to create a ticket."), ephemeral=True)
            return
        try:
            await interaction.client.get_cog("Tickets").ticket_create(interaction, topic="Support Request")
        except Exception as exc:
            await interaction.followup.send(embed=make_embed("⚠️ Error", f"Failed to create ticket: {str(exc)}"), ephemeral=True)


class TicketPanelView(discord.ui.View):
    def __init__(self, bot: commands.Bot):
        super().__init__(timeout=None)
        self.add_item(TicketPanelButton(bot))


class TicketPanel(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.check(lambda interaction: any(role.id in interaction.client.config.staff_role_ids for role in interaction.user.roles if isinstance(interaction.user, discord.Member)))
    @app_commands.command(name="setup_ticket_panel", description="Create a ticket panel message with a button")
    @app_commands.describe(channel="Channel to post the panel in")
    async def setup_ticket_panel(self, interaction: discord.Interaction, channel: discord.TextChannel) -> None:
        await interaction.response.defer(ephemeral=True)
        embed = make_embed("🎫 Support Ticket Panel", "Click the button below to create a support ticket. A staff member will respond shortly.")
        view = TicketPanelView(self.bot)
        message = await channel.send(embed=embed, view=view)
        await interaction.followup.send(embed=make_embed("✅ Ticket Panel Created", f"Panel posted in {channel.mention}\nMessage ID: {message.id}"), ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(TicketPanel(bot))
