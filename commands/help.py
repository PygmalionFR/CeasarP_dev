import discord
from discord import app_commands
from discord.ext import commands
from utils import db

# Ordre d'affichage. Le rôle requis n'est pas écrit ici : il est lu sur la commande elle-même.
COMMANDES_STAFF = {
    # Fondateur
    "testgame": "Force l'envoi des jeux gratuits",
    "resetxp": "Réinitialise l'XP des utilisateurs",
    "purge": "Supprime tous les messages d’un canal",
    # Fondateur et Admin
    "ban": "Bannit un utilisateur du serveur",
    "unban": "Débannit un utilisateur",
    "bca": "Envoie un message de broadcast (Admin)",
    # Fondateur, Admin et Modo
    "bc": "Envoie un message de broadcast",
    "clear": "Supprime un nombre défini de messages",
}

COMMANDES_MEMBRES = {
    # Informations
    "help": "Affiche cette aide",
    "info": "Affiche les informations du serveur",
    "botinfo": "Affiche les informations sur le bot",
    "niveau": "Affiche ton niveau et ta progression",
    # Outils
    "timer": "Définit un minuteur",
    "tirage_au_sort": "Effectue un tirage au sort",
    "diffusion": "Permet de programmer une diffusion avec heure, lieu et image",
    # Jeux et fun
    "invocation": "Invoque un utilisateur",
    "gifle": "Donne une gifle à un utilisateur",
    "justeprix": "Joue au jeu du Juste Prix",
    "shifumi": "Joue à pierre, feuille, ciseaux",
    "roulette_russe": "Joue à la roulette russe, seul ou contre un membre",
}

PERMISSIONS = {
    "administrator": "Administrateur",
    "ban_members": "Bannir des membres",
    "manage_channels": "Gérer les salons",
    "manage_guild": "Gérer le serveur",
    "manage_messages": "Gérer les messages",
    "mention_everyone": "Mentionner everyone",
}


def acces(commande, reglages):
    """Rôles requis, ou la règle appliquée tant que ces rôles ne sont pas définis."""
    regle = next((c for c in commande.checks if hasattr(c, "champs")), None)
    if regle is None or (regle.defaut is None and not reglages.get("membre_id")):
        return "Tout le monde"
    roles = [f"<@&{reglages[c]}>" for c in regle.champs if reglages.get(c)]
    return ", ".join(roles) or f"Permission « {PERMISSIONS[regle.defaut]} »"


class Help(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def creer_embed(self, titre, description, couleur, commandes, reglages):
        embed = discord.Embed(title=titre, description=description, color=couleur)
        for nom, texte in commandes.items():
            commande = self.bot.tree.get_command(nom)
            if commande:
                embed.add_field(
                    name=f"/{nom}",
                    value=f"**Description :** {texte}\n**Rôle requis :** {acces(commande, reglages)}",
                    inline=False
                )
        return embed

    @app_commands.command(name="help", description="Affiche l'aide pour toutes les commandes")
    @app_commands.guild_only()
    async def help_slash(self, interaction: discord.Interaction):
        reglages = await db.get_guild(interaction.guild.id)
        await interaction.response.send_message(embeds=[
            self.creer_embed("🔧 Commandes Admin", "Liste des commandes réservées aux membres du staff :",
                             discord.Color.red(), COMMANDES_STAFF, reglages),
            self.creer_embed("🔹 Commandes Utilisateurs", "Liste des commandes accessibles aux membres :",
                             discord.Color.blue(), COMMANDES_MEMBRES, reglages),
        ])


async def setup(bot):
    await bot.add_cog(Help(bot))
