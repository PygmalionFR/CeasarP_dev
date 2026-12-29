import discord
from discord import app_commands
from discord.ext import commands
from utils import db
from utils.permissions import roles_requis, verifier_salon

class Purge(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="purge", description="Efface tous les messages d'un salon")
    @app_commands.guild_only()
    @roles_requis("fondateur_id", defaut="manage_channels")
    @app_commands.describe(channel="Le salon où les messages seront supprimés")
    async def purge_slash(self, interaction: discord.Interaction, channel: discord.TextChannel = None):
        # Vérifier aussi la permission dans le salon visé, pas seulement dans le salon actuel
        target = channel or interaction.channel
        verifier_salon(interaction, target, "manage_channels")

        await interaction.response.defer(ephemeral=True)  # Déférer la réponse pour éviter le timeout

        log = await db.get_log_channel(interaction.guild)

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
