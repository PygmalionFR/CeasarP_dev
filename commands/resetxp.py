import discord
from discord import app_commands
from discord.ext import commands
from utils import db
from utils.permissions import roles_requis

class ResetXP(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="resetxp", description="Réinitialiser l'XP de tous les membres du serveur")
    @app_commands.guild_only()
    @roles_requis("fondateur_id", defaut="administrator")
    async def resetxp(self, interaction: discord.Interaction):
        await db.reset_xp(interaction.guild.id)
        await interaction.response.send_message("L'XP de tous les membres du serveur a été réinitialisée.", ephemeral=True)

    @resetxp.error
    async def resetxp_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, app_commands.CheckFailure):
            return  # Refus de permission : géré dans main.py
        print(f"Error in /resetxp command: {error}")  # Log pour le débogage
        await interaction.response.send_message("Une erreur s'est produite lors de la réinitialisation de l'XP.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(ResetXP(bot))
