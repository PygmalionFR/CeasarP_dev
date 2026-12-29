import discord
from discord import app_commands
from discord.ext import commands
from utils import db
from utils.permissions import roles_requis, verifier_salon

class Clear(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="clear", description="Permet d'effacer des messages")
    @app_commands.guild_only()
    @roles_requis("fondateur_id", "admin_id", "modo_id", defaut="manage_messages")
    @app_commands.describe(amount="Le nombre de messages à supprimer", channel="Le salon où les messages seront supprimés")
    async def clear_slash(self, interaction: discord.Interaction, amount: app_commands.Range[int, 1, 1000], channel: discord.TextChannel = None):
        # Vérifier aussi la permission dans le salon visé, pas seulement dans le salon actuel
        target = channel or interaction.channel
        verifier_salon(interaction, target, "manage_messages")

        await interaction.response.defer(ephemeral=True)
        deleted = await target.purge(limit=amount)

        embed = discord.Embed(title="Messages supprimés", color=discord.Color.blurple())
        embed.add_field(name="Info modération", value=f"{interaction.user.name} a effacé {len(deleted)} messages dans {target.mention}")
        await interaction.followup.send(embed=embed, ephemeral=True)

        log = await db.get_log_channel(interaction.guild)
        if log:
            await log.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Clear(bot))
