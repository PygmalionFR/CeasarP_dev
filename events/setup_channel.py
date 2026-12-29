import discord
from discord.ext import commands


class SetupChannel(commands.Cog):
    def __init__(self, bot):
        self.bot = bot


async def setup_welcome_channel(guild):
    """Créer un canal et envoyer un message de configuration"""
    try:
        channel = await guild.create_text_channel('bot-setup')
        print(f"Canal créé avec succès sur le serveur {guild.id}")

        embed_setup = discord.Embed(
            title="⚙️ Configuration du bot",
            description="Merci de m'avoir ajouté à votre serveur ! Voici comment configurer le bot en quelques étapes :",
            color=discord.Color.green()
        )

        embed_setup.add_field(
            name="1️⃣ Choisir les salons",
            value=(
                "Sur l'interface web du bot, onglet **Configuration** :\n"
                "messages de bienvenue, logs, passages de niveau et jeux gratuits."
            ),
            inline=False
        )

        embed_setup.add_field(
            name="2️⃣ Définir les 5 rôles : **Fondateur**, **Admin**, **Modérateur**, **MembrePlus**, **Membre**",
            value="Au même endroit, choisissez le rôle Discord qui correspond à chacun.\n‼️⚠️ Créez d'abord ces rôles sur le serveur ! ⚠️‼️",
            inline=False
        )

        embed_setup.set_footer(text="Une fois ces étapes complétées, votre bot sera prêt à l'emploi ! 🚀\n‼️⚠️ Pensez à definir les permission du bot dans `Paramètre du server > intégrations > CeasarP gérer`⚠️‼️")

        await channel.send(embed=embed_setup)
        print(f"Message envoyé dans le canal {channel.id} sur le serveur {guild.id}")

    except discord.Forbidden:
        print(f"Permission insuffisante pour créer un canal sur {guild.id}")
    except discord.HTTPException as e:
        print(f"Erreur lors de la configuration du serveur {guild.id}: {e}")

async def setup(bot):
    await bot.add_cog(SetupChannel(bot))