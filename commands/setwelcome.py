import discord
import json
import os
from discord import app_commands
from discord.ext import commands

# Définition du chemin du fichier JSON
SERVERS_FILE = "data/servers.json"


def load_servers():
    """Charge les serveurs depuis le fichier JSON."""
    if not os.path.exists(SERVERS_FILE):
        return {}

    with open(SERVERS_FILE, "r", encoding="utf-8") as file:
        try:
            return json.load(file)
        except json.JSONDecodeError:
            print("❌ Erreur : Impossible de lire le fichier JSON. Réinitialisation...")
            return {}


def save_servers(data):
    """Sauvegarde les serveurs dans le fichier JSON."""
    os.makedirs(os.path.dirname(SERVERS_FILE), exist_ok=True)  # Créer le dossier si nécessaire
    with open(SERVERS_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


class SetWelcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def update_welcome_channel(self, server_id, channel_id):
        """Met à jour l'ID du canal de bienvenue dans servers.json"""
        servers = load_servers()

        if str(server_id) in servers:
            servers[str(server_id)]["welcome_channel_id"] = channel_id
            save_servers(servers)
            return True
        return False

    @app_commands.command(name="setwelcome", description="Définit l'ID du canal de bienvenue")
    @app_commands.describe(channel="Le canal de bienvenue")
    async def set_welcome_channel(self, interaction: discord.Interaction, channel: discord.TextChannel):
        server_id = interaction.guild.id
        success = self.update_welcome_channel(server_id, channel.id)

        if success:
            await interaction.response.send_message(f"✅ Le canal de bienvenue a été défini sur {channel.mention}")
        else:
            await interaction.response.send_message("❌ Ce serveur n'est pas enregistré dans la base de données.")


async def setup(bot):
    await bot.add_cog(SetWelcome(bot))