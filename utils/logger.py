from typing import List, Optional
import discord
from utils.embeds import make_embed


def format_member(member: discord.Member) -> str:
    return f"{member} ({member.id})"


async def send_log(bot: discord.Client, channel_id: int, title: str, description: str, fields: Optional[List[tuple[str, str, bool]]] = None) -> None:
    channel = bot.get_channel(channel_id)
    if channel is None:
        return
    embed = make_embed(title, description)
    if fields:
        for name, value, inline in fields:
            embed.add_field(name=name, value=value, inline=inline)
    await channel.send(embed=embed)
