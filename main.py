import os
import asyncio
import traceback
from dotenv import load_dotenv
import discord
from discord import app_commands
from discord.ext import commands
from utils import db

load_dotenv(override=True)  # .env est prioritaire sur les variables déjà présentes dans le terminal
TOKEN = os.getenv("key_test")

intents = discord.Intents.default()
intents.message_content = True
intents.reactions = True
intents.members = True  # Nécessaire au message de bienvenue

bot = commands.Bot(command_prefix='!', intents=intents)

@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    """Répond clairement en cas de refus et affiche les autres erreurs dans le terminal."""
    if isinstance(error, app_commands.CheckFailure):
        message = "❌ Tu n'as pas la permission d'utiliser cette commande."
    else:
        traceback.print_exception(type(error), error, error.__traceback__)
        message = "❌ Une erreur s'est produite pendant la commande."

    try:
        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)
    except discord.HTTPException as e:
        print(f"Impossible d'envoyer le message d'erreur : {e}")

async def load_extensions():
    for filename in os.listdir('./commands'):
        if filename.endswith('.py') and filename != '__init__.py':
            await bot.load_extension(f'commands.{filename[:-3]}')

    for filename in os.listdir('./game'):
        if filename.endswith('.py') and filename != '__init__.py':
            await bot.load_extension(f'game.{filename[:-3]}')

    for filename in os.listdir('./events'):
        if filename.endswith('.py') and filename != '__init__.py':
            await bot.load_extension(f'events.{filename[:-3]}')

@bot.event
async def on_ready():
    await bot.change_presence(
        activity=discord.Activity(type=discord.ActivityType.watching, name=f"⚙️V2 en préparation ⚙️"),
        status=discord.Status.online)
    print(f'Connecté en tant que {bot.user.name}')

    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} commands")
    except Exception as e:
        print(e)

async def main():
    try:
        await db.check()
    except Exception as e:
        print(f"❌ Base de données inaccessible : {e}")
        print("   Démarre WAMP, puis lance : python tools/setup_db.py")
        return
    async with bot:  # Prépare le bot avant les tâches de fond, et ferme proprement la connexion
        await load_extensions()
        await bot.start(TOKEN)

if __name__ == "__main__":
    asyncio.run(main())
