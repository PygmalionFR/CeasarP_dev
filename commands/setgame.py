import discord
import json
import os
from discord import app_commands
from discord.ext import commands

GAME_FILE = "data/game.json"

def load_json(file):
    """Charge un fichier JSON"""
    if not os.path.exists(file):
        return {}

    with open(file, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}

def save_json(file, data):
    """Sauvegarde un fichier JSON"""
    os.makedirs(os.path.dirname(file), exist_ok=True)
    with open(file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

class SetGame(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="setgame", description="Définit le canal pour les jeux gratuits")
    async def set_game_channel(self, interaction: discord.Interaction, channel: discord.TextChannel):
        server_id = str(interaction.guild.id)
        data = load_json(GAME_FILE)

        if server_id not in data:
            data[server_id] = {}

        data[server_id]["channel_id"] = channel.id
        save_json(GAME_FILE, data)

        await interaction.response.send_message(f"✅ Le canal pour les jeux gratuits a été défini sur {channel.mention}")

    @app_commands.command(name="infogame", description="Active ou désactive l'annonce des jeux gratuits")
    async def toggle_game_notifications(self, interaction: discord.Interaction, status: str):
        server_id = str(interaction.guild.id)
        data = load_json(GAME_FILE)

        if server_id not in data:
            await interaction.response.send_message("❌ Aucun canal défini. Utilisez `/setgame` d'abord.")
            return

        data[server_id]["active"] = status.lower() == "on"
        save_json(GAME_FILE, data)

        await interaction.response.send_message(f"🔔 Notifications de jeux gratuits : {'Activées' if status.lower() == 'on' else 'Désactivées'}")

async def setup(bot):
    await bot.add_cog(SetGame(bot))
