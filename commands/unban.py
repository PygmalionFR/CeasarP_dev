import discord
from discord import app_commands
from discord.ext import commands
import datetime
from utils import db
from utils.permissions import roles_requis


class Unban(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="unban", description="Débannir un utilisateur !")
    @app_commands.guild_only()
    @roles_requis("fondateur_id", "admin_id", defaut="ban_members")
    @app_commands.describe(user="Le membre à débannir")
    async def unban_slash(self, interaction: discord.Interaction, user: str):
        await interaction.response.defer()
        log = await db.get_log_channel(interaction.guild)

        # Recherche de l'utilisateur à débannir, par nom ou par ID
        target_user = None
        async for banned_user in interaction.guild.bans(limit=None):
            if user in (banned_user.user.name, str(banned_user.user.id)):
                target_user = banned_user
                break

        # Si l'utilisateur est trouvé parmi les bannis, on le débanni
        if target_user:
            await interaction.guild.unban(target_user.user)

            ts = int(datetime.datetime.now().timestamp())  # Timestamp pour l'heure d'exécution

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

            await interaction.followup.send(embed=embed)

            # Envoyer également le message dans le canal de log, si disponible
            if log:
                await log.send(embed=embed)
            else:
                await interaction.followup.send("Canal de log non défini.", ephemeral=True)
        else:
            await interaction.followup.send(f"L'utilisateur `{user}` n'est pas dans la liste des bannis.")


async def setup(bot):
    await bot.add_cog(Unban(bot))
