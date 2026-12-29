import discord
from discord.ext import commands
from utils import db

class MemberEvents(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        channel_id = (await db.get_guild(member.guild.id)).get("welcome_channel_id")
        channel = member.guild.get_channel(channel_id) if channel_id else None
        if channel is None:
            return

        embed = discord.Embed(
            title=f"Bienvenue {member.display_name} sur {member.guild.name} ! ",
            description="Je t'invite à te présenter \n et à lire le règlement"
        )
        embed.set_thumbnail(
            url="https://discords.com/_next/image?url=https%3A%2F%2Fcdn.discordapp.com%2Fstickers%2F863087410577014805.png&w=128&q=75"
        )
        await channel.send(embed=embed)

async def setup(bot):
    await bot.add_cog(MemberEvents(bot))
