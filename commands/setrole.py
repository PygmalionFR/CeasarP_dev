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


class SetRole(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def update_role_id(self, server_id, role_type, role_id):
        """Met à jour l'ID du rôle dans servers.json"""
        servers = load_servers()

        if str(server_id) in servers:
            servers[str(server_id)][f"{role_type}_id"] = role_id
            save_servers(servers)
            return True
        return False

    @app_commands.command(name="setrole", description="Définit l'ID du rôle pour différents rôles")
    @app_commands.describe(role_type="Type de rôle", role="Rôle")
    @app_commands.choices(role_type=[
        app_commands.Choice(name="fondateur", value="fondateur"),
        app_commands.Choice(name="admin", value="admin"),
        app_commands.Choice(name="modo", value="modo"),
        app_commands.Choice(name="membreplus", value="membreplus"),
        app_commands.Choice(name="membre", value="membre")
    ])
    async def set_role(self, interaction: discord.Interaction, role_type: app_commands.Choice[str], role: discord.Role):
        server_id = interaction.guild.id
        success = self.update_role_id(server_id, role_type.value, role.id)

        if success:
            await interaction.response.send_message(f"✅ Le rôle `{role_type.value}` a été défini sur {role.mention}")
        else:
            await interaction.response.send_message("❌ Ce serveur n'est pas enregistré dans la base de données.")


async def setup(bot):
    await bot.add_cog(SetRole(bot))
