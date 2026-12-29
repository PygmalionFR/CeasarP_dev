import discord
from discord import app_commands
from discord.ext import commands
import datetime
from utils import db
from utils.permissions import roles_requis

class Ban(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ban", description="Bannir un utilisateur !")
    @app_commands.guild_only()
    @roles_requis("fondateur_id", "admin_id", defaut="ban_members")
    @app_commands.describe(user="Le membre à bannir", reason="Raison du ban")
    async def ban_slash(self, interaction: discord.Interaction, user: discord.Member, reason: str = None):
        # Interdire de bannir un membre de rang égal ou supérieur au sien
        guild = interaction.guild
        if user.id == guild.owner_id or (
            interaction.user.id != guild.owner_id and user.top_role >= interaction.user.top_role
        ):
            await interaction.response.send_message("❌ Tu ne peux pas bannir un membre de rang égal ou supérieur au tien.", ephemeral=True)
            return

        # Si aucune raison n'est donnée, définir une raison par défaut
        if reason is None:
            reason = "Aucune raison fournie"

        log_channel = await db.get_log_channel(guild)
        ts = int(datetime.datetime.now().timestamp())

        # Bannir l'utilisateur
        await interaction.guild.ban(user, reason=reason)

        # Créer l'embed pour annoncer le bannissement
        embed = discord.Embed(title="Bannissement", description="Un modérateur a banni un membre", color=0xff0000)
        embed.add_field(name="`Membre Information` :", value=f"`Utilisateur` : {user.mention}\n `Date` : <t:{ts}:R>\n `Modérateur responsable` : {interaction.user.mention}\n `Raison` :\n ```{reason}```")
        embed.timestamp = datetime.datetime.now()

        # Répondre à l'interaction avec l'embed
        await interaction.response.send_message(embed=embed)

        # Envoyer l'embed dans le canal de log
        if log_channel:
            await log_channel.send(embed=embed)

async def setup(bot):
    # Appel asynchrone à add_cog avec await
    await bot.add_cog(Ban(bot))
