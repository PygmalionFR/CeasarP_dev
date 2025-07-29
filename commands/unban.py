import discord
from discord import app_commands
from discord.ext import commands
import datetime
import json
import os

# Définir le chemin du fichier JSON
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


class Unban(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="unban", description="Débannir un utilisateur !")
    @app_commands.describe(user="Le membre à débannir")
    async def unban_slash(self, interaction: discord.Interaction, user: str):
        server_id = str(interaction.guild.id)

        # Charger les données du serveur à partir du fichier JSON
        server_data = load_servers()

        if server_id in server_data:
            log_channel_id = server_data[server_id].get('log_channel_id')
            log = interaction.guild.get_channel(log_channel_id) if log_channel_id else None
        else:
            await interaction.response.send_message("Erreur : Données du serveur non trouvées.", ephemeral=True)
            return

        # Recherche de l'utilisateur à débannir
        banned_users = await interaction.guild.bans()
        target_user = None
        for banned_user in banned_users:
            if banned_user.user.name == user:
                target_user = banned_user
                break

        # Si l'utilisateur est trouvé parmi les bannis, on le débanni
        if target_user:
            await interaction.guild.unban(target_user.user)

            ts = int(datetime.datetime.utcnow().timestamp())  # Timestamp pour l'heure d'exécution

            embed = discord.Embed(
                title="Unban",
                description="Un modérateur a débanni un membre",
                color=discord.Color.green()
            )
            embed.add_field(
                name="`Membre Information` :",
                value=f"`Utilisateur` : {target_user.user.mention}\n `Date` : <t:{ts}:R>\n `Modérateur responsable` : {interaction.user.mention}",
                inline=False
            )
            embed.timestamp = datetime.datetime.now()

            await interaction.response.send_message(embed=embed)

            # Envoyer également le message dans le canal de log, si disponible
            if log:
                await log.send(embed=embed)
            else:
                await interaction.followup.send("Canal de log non défini.", ephemeral=True)
        else:
            await interaction.response.send_message(f"L'utilisateur `{user}` n'est pas dans la liste des bannis.")


async def setup(bot):
    await bot.add_cog(Unban(bot))
