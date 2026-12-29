import asyncio
import discord
from discord import app_commands
from discord.ext import commands
from utils import db
from utils.utils import create_xp_card
from utils.permissions import reserve_aux_membres

class LevelCommand(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="niveau", description="Affiche votre niveau et votre progression")
    @reserve_aux_membres()
    @app_commands.guild_only()
    @app_commands.describe(user="L'utilisateur dont vous voulez voir le niveau")
    async def niveau(self, interaction: discord.Interaction, user: discord.User = None):
        user = user or interaction.user
        data = await db.get_xp(interaction.guild.id, user.id)
        if data is None:
            await interaction.response.send_message("Aucune donnée d'XP trouvée pour cet utilisateur.", ephemeral=True)
            return

        await interaction.response.defer()  # La création de l'image peut dépasser 3 secondes
        max_xp = db.xp_for_next_level(data["level"])
        carte = await asyncio.to_thread(create_xp_card, user, data["level"], data["xp"], max_xp)
        await interaction.followup.send(file=carte)

async def setup(bot):
    await bot.add_cog(LevelCommand(bot))
