import datetime
import discord

CRIMSON = 0xDC143C
SECONDARY_COLORS = [0xFF0000, 0xFF6B6B, 0x8B0000]


def make_embed(title: str, description: str = None, color: int = CRIMSON) -> discord.Embed:
    embed = discord.Embed(title=title, color=color, timestamp=datetime.datetime.utcnow())
    if description is not None:
        embed.description = description
    embed.set_footer(text="DeadlySMP Bot")
    return embed


def add_fields(embed: discord.Embed, fields: list[tuple[str, str, bool]]) -> discord.Embed:
    for name, value, inline in fields:
        embed.add_field(name=name, value=value, inline=inline)
    return embed
