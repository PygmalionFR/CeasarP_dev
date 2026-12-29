import discord
from discord.ext import tasks, commands
import asyncio

# Importation des fonctions pour récupérer les jeux gratuits
from utils.epic_function import get_epic_free_games
from utils.steam_function import get_steam_free_games
from utils.gog_function import get_gog_free_games
from utils.embed_freegame import create_game_embed
from utils import db


async def get_all_free_games():
    """Interroge chaque boutique ; une boutique en panne n'empêche pas les autres."""
    jeux = []
    for source in (get_epic_free_games, get_steam_free_games, get_gog_free_games):
        try:
            jeux += await asyncio.to_thread(source)
        except Exception as e:
            print(f"Jeux gratuits, {source.__name__} : {e!r}")
    return jeux


class GameFree(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.check_free_games.start()  # Lancement automatique de la vérification

    async def cog_unload(self):
        self.check_free_games.cancel()

    @tasks.loop(minutes=30)  # Vérifie toutes les 30 minutes
    async def check_free_games(self):
        """Annonce les nouveaux jeux gratuits, une seule fois par serveur."""
        try:
            serveurs = await db.fetch_all(
                "SELECT guild_id, game_channel_id FROM guilds "
                "WHERE present = 1 AND game_enabled = 1 AND game_channel_id IS NOT NULL"
            )
            jeux = await get_all_free_games() if serveurs else []
            for serveur in serveurs:
                channel = self.bot.get_channel(serveur["game_channel_id"])
                if channel:
                    await self.send_free_games(channel, serveur["guild_id"], jeux)
        except Exception as e:  # Ne pas arrêter la boucle : nouvel essai dans 30 minutes
            print(f"Jeux gratuits : {e!r}")

    @check_free_games.before_loop
    async def attendre(self):
        await self.bot.wait_until_ready()

    async def send_free_games(self, channel, guild_id, jeux):
        for game in jeux:
            cle = f"{game['source']}|{game['title']}|{game.get('free_until')}"[:191]
            if await db.fetch_all("SELECT 1 FROM announced_games WHERE guild_id = %s AND game_key = %s", (guild_id, cle)):
                continue
            try:
                await channel.send(embed=create_game_embed(game))
            except discord.HTTPException as e:
                print(f"Jeux gratuits, serveur {guild_id} : {e}")
                return
            await db.execute("INSERT IGNORE INTO announced_games (guild_id, game_key) VALUES (%s, %s)", (guild_id, cle))


async def setup(bot):
    await bot.add_cog(GameFree(bot))
