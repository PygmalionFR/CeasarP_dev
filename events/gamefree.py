import discord
from discord.ext import tasks, commands
import json
import os

# Importation des fonctions pour récupérer les jeux gratuits
from utils.epic_function import get_epic_free_games
from utils.steam_function import get_steam_free_games
from utils.gog_function import get_gog_free_games
from utils.embed_freegame import create_game_embed

# Définition du chemin du fichier JSON contenant les paramètres du bot
GAME_FILE = "data/game.json"


def load_game_data():
    """Charge les paramètres des serveurs depuis game.json."""
    if not os.path.exists(GAME_FILE):
        return {}

    with open(GAME_FILE, "r", encoding="utf-8") as file:
        try:
            return json.load(file)
        except json.JSONDecodeError:
            print("❌ Erreur : Impossible de lire le fichier JSON. Réinitialisation...")
            return {}


def save_game_data(data):
    """Sauvegarde les paramètres des serveurs dans game.json."""
    os.makedirs(os.path.dirname(GAME_FILE), exist_ok=True)
    with open(GAME_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


class GameFree(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.check_free_games.start()  # Lancement automatique de la vérification

    @tasks.loop(minutes=30)  # Vérifie toutes les 30 minutes
    async def check_free_games(self):
        """Vérifie les nouveaux jeux gratuits et envoie des messages."""
        game_data = load_game_data()

        for server_id, settings in game_data.items():
            if settings.get("enabled", False):  # Vérifie si l'option est activée
                channel_id = settings.get("channel_id")
                if channel_id:
                    channel = self.bot.get_channel(channel_id)
                    if channel:
                        await self.send_free_games(channel)

    async def send_free_games(self, channel):
        """Récupère les jeux gratuits et envoie les embeds."""
        free_games = get_epic_free_games() + get_steam_free_games() + get_gog_free_games()

        for game in free_games:
            embed = create_game_embed(game)
            await channel.send(embed=embed)


async def setup(bot):
    await bot.add_cog(GameFree(bot))
