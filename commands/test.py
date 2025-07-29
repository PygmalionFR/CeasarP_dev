import discord
from discord import app_commands
from discord.ext import commands

# Importation des fonctions pour récupérer les jeux gratuits
from utils.epic_function import get_epic_free_games
from utils.steam_function import get_steam_free_games
from utils.gog_function import get_gog_free_games
from utils.embed_freegame import create_game_embed


class TestGame(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="testgame", description="Force l'envoi des jeux gratuits")
    async def test_game(self, interaction: discord.Interaction):
        await interaction.response.defer()  # Permet d'éviter un timeout de Discord pendant le traitement

        free_games = get_epic_free_games() + get_steam_free_games() + get_gog_free_games()

        if not free_games:
            await interaction.followup.send("❌ Aucun jeu gratuit trouvé.", ephemeral=True)
            return

        for game in free_games:
            embed = create_game_embed(game)
            await interaction.channel.send(embed=embed)

        await interaction.followup.send("✅ Jeux gratuits envoyés avec succès !", ephemeral=True)


async def setup(bot):
    await bot.add_cog(TestGame(bot))
