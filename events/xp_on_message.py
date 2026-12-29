import asyncio
import discord
from discord.ext import commands
from utils import db
from utils.utils import create_xp_card

class XPMessageEvents(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def send_level_up_image(self, guild, user, level, xp):
        """Envoie la carte d'XP dans le salon de logs d'XP, s'il est défini."""
        channel_id = (await db.get_guild(guild.id)).get("xp_log_channel_id")
        channel = guild.get_channel(channel_id) if channel_id else None
        if channel is None:
            return
        carte = await asyncio.to_thread(create_xp_card, user, level, xp, db.xp_for_next_level(level))
        try:
            await channel.send(file=carte)
        except discord.HTTPException as e:
            print(f"Erreur lors de l'envoi de la carte d'XP : {e}")

    @commands.Cog.listener()
    async def on_message(self, message):
        # Pas d'XP en message privé ni pour les bots
        if message.guild is None or message.author.bot:
            return

        # 2 XP par message, 1 de plus pour une réponse
        gain = 3 if message.reference and message.reference.resolved else 2
        level, xp, leveled_up = await db.add_xp(message.guild.id, message.author, gain)
        if leveled_up:
            await self.send_level_up_image(message.guild, message.author, level, xp)

async def setup(bot):
    await bot.add_cog(XPMessageEvents(bot))
