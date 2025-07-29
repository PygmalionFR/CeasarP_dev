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


def get_log_channel_id(server_id):
    """Récupère l'ID du canal de log pour un serveur depuis le fichier JSON."""
    servers = load_servers()
    return servers.get(str(server_id), {}).get("log_channel_id")


class Purge(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="purge", description="Efface tous les messages d'un salon")
    @app_commands.describe(channel="Le salon où les messages seront supprimés")
    async def purge_slash(self, interaction: discord.Interaction, channel: discord.TextChannel = None):
        await interaction.response.defer(ephemeral=True)  # Déférer la réponse pour éviter le timeout

        server_id = interaction.guild.id
        log_channel_id = get_log_channel_id(server_id)
        log = interaction.guild.get_channel(log_channel_id) if log_channel_id else None

        if channel is None:
            channel = interaction.channel

        deleted_messages = 0
        while True:
            deleted = await channel.purge(limit=100)  # Suppression en lots de 100 messages
            deleted_messages += len(deleted)
            if len(deleted) < 100:  # Si on a supprimé moins de 100 messages, on arrête
                break

        # Embed de log
        embed = discord.Embed(
            title="🚮 Salon Purgé",
            description=f"**Salon :** {channel.mention}\n**Messages supprimés :** {deleted_messages}",
            color=discord.Color.red()
        )
        embed.add_field(name="🛠️ Modérateur", value=interaction.user.mention, inline=False)

        if log:
            await log.send(embed=embed)

        # Confirmation pour l'admin qui a exécuté la commande
        await interaction.followup.send(f"✅ {deleted_messages} messages ont été supprimés dans {channel.mention}.")


async def setup(bot):
    await bot.add_cog(Purge(bot))
