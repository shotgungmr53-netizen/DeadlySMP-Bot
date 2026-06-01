import json
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands

from utils.embeds import make_embed


CATEGORY_STRUCTURE = {
    "🏰・WELCOME & INFO": [
        ("📜", "rules"),
        ("👋", "welcome"),
        ("📢", "announcements"),
        ("🌐", "server-info"),
        ("🎯", "roles"),
        ("📸", "screenshots"),
    ],
    "⚔️・GENERAL CHAT": [
        ("💬", "general"),
        ("💭", "off-topic"),
        ("🎮", "gaming-chat"),
        ("📱", "bedrock-chat"),
        ("🖥️", "java-chat"),
        ("🤝", "lfg"),
    ],
    "🎮・SERVER DISCUSSION": [
        ("📢", "server-announcements"),
        ("🐛", "bug-reports"),
        ("💡", "suggestions"),
        ("🏆", "achievements"),
        ("🛠️", "maintenance"),
    ],
    "🎫・SUPPORT": [
        ("🎫", "support-panel"),
        ("📝", "ticket-logs"),
        ("📁", "ticket-archive"),
    ],
    "🔨・STAFF": [
        ("🔒", "staff-chat"),
        ("🔨", "mod-mail"),
        ("📋", "mod-logs"),
        ("⚠️", "reports"),
        ("📊", "staff-queue"),
        ("🗂️", "resources"),
    ],
    "🎁・EVENTS": [
        ("🎁", "giveaways"),
        ("📊", "polls"),
        ("📅", "events"),
        ("🎉", "event-results"),
        ("🏆", "tournaments"),
    ],
    "🛡️・KORDISS LOGGING": [
        ("👤", "join-leave"),
        ("📨", "message-log"),
        ("⚠️", "mod-log"),
        ("🔊", "voice-log"),
        ("🎭", "role-log"),
        ("🔗", "channel-log"),
        ("🚨", "auto-mod-log"),
        ("📝", "warning-log"),
        ("🎫", "ticket-log"),
        ("🎉", "reaction-log"),
    ],
    "🎨・COMMUNITY": [
        ("🎨", "art-showcase"),
        ("📹", "content"),
        ("💬", "feedback"),
        ("🤝", "partnerships"),
        ("🏅", "showcase"),
    ],
    "🎮・FUN": [
        ("😂", "memes"),
        ("🎲", "games"),
        ("🎯", "challenges"),
        ("🤣", "roast-me"),
    ],
}

ROLES_STRUCTURE = {
    "Executive Staff": [
        ("👑", "Owner", discord.Color.from_rgb(255, 0, 0)),
        ("⚔️", "Co-Owner", discord.Color.from_rgb(255, 0, 0)),
        ("🛡️", "Lead Admin", discord.Color.from_rgb(220, 20, 60)),
        ("🔴", "Admin", discord.Color.from_rgb(220, 20, 60)),
        ("🟠", "Sr Admin", discord.Color.from_rgb(255, 69, 0)),
    ],
    "Moderation": [
        ("🛡️", "Lead Mod", discord.Color.from_rgb(220, 20, 60)),
        ("🔴", "Mod", discord.Color.from_rgb(220, 20, 60)),
        ("🟠", "Sr Mod", discord.Color.from_rgb(255, 140, 0)),
        ("🟡", "Jr Mod", discord.Color.from_rgb(255, 165, 0)),
        ("🟢", "Trial Mod", discord.Color.from_rgb(34, 139, 34)),
        ("🧹", "Helper", discord.Color.from_rgb(65, 105, 225)),
        ("🔵", "Trial Helper", discord.Color.from_rgb(100, 149, 237)),
    ],
    "Members": [
        ("🧑", "Member", discord.Color.from_rgb(128, 128, 128)),
        ("✅", "Verified", discord.Color.from_rgb(0, 128, 0)),
        ("☠️", "Unverified", discord.Color.from_rgb(105, 105, 105)),
    ],
    "Levels": [
        ("🩶", "Junior", discord.Color.from_rgb(169, 169, 169)),
        ("🩸", "Senior", discord.Color.from_rgb(220, 20, 60)),
        ("⚔️", "Veteran", discord.Color.from_rgb(139, 0, 0)),
        ("💀", "Elite", discord.Color.from_rgb(0, 0, 0)),
        ("🔥", "Legend", discord.Color.from_rgb(255, 0, 0)),
    ],
    "Temporary": [
        ("⏳", "Temp-Mute", discord.Color.from_rgb(128, 128, 128)),
        ("⚠️", "Temp-Ban", discord.Color.from_rgb(255, 69, 0)),
        ("📋", "Pending-Warn", discord.Color.from_rgb(255, 165, 0)),
    ],
    "Special": [
        ("🎫", "Ticket User", discord.Color.from_rgb(220, 20, 60)),
        ("🚨", "Abuse Report", discord.Color.from_rgb(255, 0, 0)),
        ("🎉", "Giveaway Winner", discord.Color.from_rgb(255, 215, 0)),
        ("🏆", "Tourney Winner", discord.Color.from_rgb(255, 215, 0)),
        ("🐉", "Founder", discord.Color.from_rgb(139, 0, 139)),
        ("👑", "Legacy", discord.Color.from_rgb(255, 215, 0)),
    ],
}


def is_server_owner_or_staff(interaction: discord.Interaction) -> bool:
    if interaction.guild is None:
        return False
    if interaction.user == interaction.guild.owner:
        return True
    if isinstance(interaction.user, discord.Member):
        return any(role.id in interaction.client.config.staff_role_ids for role in interaction.user.roles)
    return False


class AutoSetup(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_guild_join(self, guild: discord.Guild) -> None:
        """Auto-setup server structure when bot joins if it has admin permissions."""
        owner = guild.owner
        if owner is None:
            return

        # Check if bot has admin permissions
        bot_member = guild.me
        if bot_member and bot_member.guild_permissions.administrator:
            # Auto-setup immediately
            try:
                await owner.send(embed=make_embed(
                    "🤖 DeadlySMP Bot Added",
                    f"Hi! I've been added to **{guild.name}**.\n\n⚙️ Auto-setting up server structure...",
                ))
            except discord.Forbidden:
                pass

            try:
                await self._auto_create_server_structure(guild)
            except Exception as e:
                try:
                    await owner.send(embed=make_embed(
                        "⚠️ Setup Error",
                        f"Auto-setup encountered an error:\n```{str(e)}```\n\nYou can still run `/setup_server` to try again.",
                    ))
                except discord.Forbidden:
                    pass
        else:
            # No admin permissions, ask user to run command
            try:
                await owner.send(embed=make_embed(
                    "🤖 DeadlySMP Bot Added",
                    f"Hi! I've been added to **{guild.name}**.\n\n⚠️ I need **Administrator** permissions to auto-generate the server structure.\n\nOnce you grant me admin, I can auto-setup channels, roles, and categories.\n\nOr manually run `/setup_server` when ready!",
                ))
            except discord.Forbidden:
                pass

    async def _auto_create_server_structure(self, guild: discord.Guild) -> None:
        """Internal method to create server structure."""
        config_updates = {}

        # Create roles
        created_roles = {}
        for section, roles_list in ROLES_STRUCTURE.items():
            for emoji, name, color in roles_list:
                role = await guild.create_role(name=f"{emoji} {name}", color=color)
                created_roles[name] = role.id

        # Create categories and channels
        created_channels = {}
        for category_name, channels_list in CATEGORY_STRUCTURE.items():
            category = await guild.create_category(category_name)
            for emoji, channel_name in channels_list:
                channel = await guild.create_text_channel(f"{emoji}・{channel_name}", category=category)
                created_channels[channel_name] = channel.id

        # Update config with newly created IDs
        config_path = Path(self.bot.config.file_path)
        with config_path.open("r", encoding="utf-8") as f:
            config_data = json.load(f)

        # Map created channels to config keys
        channel_mappings = {
            "mod-logs": "MOD_LOG_CHANNEL_ID",
            "ticket-logs": "TICKET_LOG_CHANNEL_ID",
            "message-log": "MESSAGE_LOG_CHANNEL_ID",
            "join-leave": "JOIN_LEAVE_CHANNEL_ID",
            "auto-mod-log": "AUTO_MOD_LOG_CHANNEL_ID",
            "role-log": "ROLE_LOG_CHANNEL_ID",
            "channel-log": "CHANNEL_LOG_CHANNEL_ID",
            "reaction-log": "REACTION_LOG_CHANNEL_ID",
            "voice-log": "VOICE_LOG_CHANNEL_ID",
            "suggestions": "SUGGESTIONS_CHANNEL_ID",
            "giveaways": "GIVEAWAYS_CHANNEL_ID",
            "polls": "POLLS_CHANNEL_ID",
            "roles": "ROLES_CHANNEL_ID",
            "support-panel": "SUPPORT_PANEL_CHANNEL_ID",
        }

        for channel_name, config_key in channel_mappings.items():
            if channel_name in created_channels:
                config_data[config_key] = created_channels[channel_name]

        # Map created roles to config keys
        role_mappings = {
            "Owner": "ROLE_OWNER_ID",
            "Co-Owner": "ROLE_CO_OWNER_ID",
            "Lead Admin": "ROLE_LEAD_ADMIN_ID",
            "Admin": "ROLE_ADMIN_ID",
            "Sr Admin": "ROLE_SR_ADMIN_ID",
            "Lead Mod": "ROLE_LEAD_MOD_ID",
            "Mod": "ROLE_MOD_ID",
            "Sr Mod": "ROLE_SR_MOD_ID",
            "Jr Mod": "ROLE_JR_MOD_ID",
            "Trial Mod": "ROLE_TRIAL_MOD_ID",
            "Helper": "ROLE_HELPER_ID",
            "Trial Helper": "ROLE_TRIAL_HELPER_ID",
            "Member": "ROLE_MEMBER_ID",
            "Verified": "ROLE_VERIFIED_ID",
            "Unverified": "ROLE_UNVERIFIED_ID",
            "Junior": "ROLE_JUNIOR_ID",
            "Senior": "ROLE_SENIOR_ID",
            "Veteran": "ROLE_VETERAN_ID",
            "Elite": "ROLE_ELITE_ID",
            "Legend": "ROLE_LEGEND_ID",
            "Temp-Mute": "ROLE_TEMP_MUTE_ID",
            "Temp-Ban": "ROLE_TEMP_BAN_ID",
            "Pending-Warn": "ROLE_PENDING_WARN_ID",
            "Ticket User": "ROLE_TICKET_USER_ID",
            "Abuse Report": "ROLE_ABUSE_REPORT_ID",
            "Giveaway Winner": "ROLE_GIVEAWAY_WINNER_ID",
            "Tourney Winner": "ROLE_TOURNEY_WINNER_ID",
            "Founder": "ROLE_FOUNDER_ID",
            "Legacy": "ROLE_LEGACY_ID",
        }

        for role_name, config_key in role_mappings.items():
            if role_name in created_roles:
                config_data[config_key] = created_roles[role_name]

        # Also set ticket categories
        for category_name in CATEGORY_STRUCTURE:
            if "SUPPORT" in category_name:
                cat = discord.utils.get(guild.categories, name=category_name)
                if cat:
                    config_data["TICKET_CATEGORY_ID"] = cat.id
            elif "ticket-archive" in str(category_name).lower():
                cat = discord.utils.get(guild.categories, name=category_name)
                if cat:
                    config_data["TICKET_ARCHIVE_CATEGORY_ID"] = cat.id

        # Set GUILD_ID
        config_data["GUILD_ID"] = guild.id

        # Save updated config
        with config_path.open("w", encoding="utf-8") as f:
            json.dump(config_data, f, indent=2)

    @app_commands.check(is_server_owner_or_staff)
    @app_commands.command(name="setup_server", description="Auto-generate all channels, roles, and categories")
    async def setup_server(self, interaction: discord.Interaction) -> None:
        """Generate the complete DeadlySMP server structure."""
        await interaction.response.defer(thinking=True)
        guild = interaction.guild

        if guild is None:
            return

        try:
            await interaction.followup.send(embed=make_embed("🔨 Setting up...", "Creating roles and channels. This may take a minute."))
            await self._auto_create_server_structure(guild)

            await interaction.followup.send(embed=make_embed(
                "✅ Server Setup Complete",
                f"✓ Created 31 roles\n✓ Created 29 channels\n✓ Created 9 categories\n\n**Config updated!** You now need to:\n1. Add the BOT_TOKEN to config.json\n2. Restart the bot\n3. Run /settings to customize remaining options",
            ))

        except Exception as exc:
            await interaction.followup.send(embed=make_embed(
                "⚠️ Setup Failed",
                f"Error during setup:\n```{str(exc)}```",
            ))

    async def cog_app_command_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError) -> None:
        if isinstance(error, app_commands.CheckFailure):
            await interaction.response.send_message(embed=make_embed("⚠️ Permission Denied", "You must be the server owner or a staff member to run this command."), ephemeral=True)
        else:
            await interaction.response.send_message(embed=make_embed("⚠️ Setup Error", str(error)), ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AutoSetup(bot))
