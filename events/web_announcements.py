import discord
from discord.ext import commands, tasks
from utils import db

class WebAnnouncements(commands.Cog):
    """Publie les annonces écrites depuis l'interface web."""

    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        # Une annonce restée « sending » a peut-être déjà été publiée : on ne la renvoie pas
        await db.execute(
            "UPDATE announcements SET status = 'failed', error = %s WHERE status = 'sending'",
            ("Bot arrêté pendant l'envoi : vérifie le salon avant de recommencer.",)
        )
        self.publier.start()

    async def cog_unload(self):
        self.publier.cancel()

    @tasks.loop(seconds=5)
    async def publier(self):
        try:
            annonces = await db.fetch_all("SELECT * FROM announcements WHERE status = 'pending' ORDER BY id LIMIT 10")
            for annonce in annonces:
                # Réserver l'annonce, pour ne jamais la publier deux fois
                if not await db.execute(
                    "UPDATE announcements SET status = 'sending' WHERE id = %s AND status = 'pending'", (annonce["id"],)
                ):
                    continue
                try:
                    erreur = await self.envoyer(annonce)
                except discord.HTTPException as e:
                    erreur = f"Discord a refusé l'envoi : {e.text or e.status}"
                except Exception as e:
                    print(f"Annonce {annonce['id']} : {e!r}")
                    erreur = "Erreur interne du bot."
                await db.execute(
                    "UPDATE announcements SET status = %s, error = %s WHERE id = %s",
                    ("failed" if erreur else "sent", erreur[:255] if erreur else None, annonce["id"])
                )
        except Exception as e:  # Base momentanément indisponible : on réessaie au prochain passage
            print(f"Annonces web : {e!r}")

    @publier.before_loop
    async def attendre(self):
        await self.bot.wait_until_ready()

    async def envoyer(self, annonce):
        """Publie l'annonce. Renvoie None, ou la raison du refus."""
        guild = self.bot.get_guild(annonce["guild_id"])
        channel = guild.get_channel(annonce["channel_id"]) if guild else None
        if not isinstance(channel, discord.TextChannel):
            return "Salon introuvable."

        # Revérifier les droits de l'auteur auprès de Discord, sans se fier au site
        try:
            auteur = await guild.fetch_member(annonce["author_id"])
        except discord.NotFound:
            return "L'auteur n'est plus sur le serveur."
        droits = channel.permissions_for(auteur)
        if not (auteur.guild_permissions.manage_guild and droits.view_channel and droits.send_messages):
            return "L'auteur n'a pas la permission d'écrire dans ce salon."
        everyone = bool(annonce["mention_everyone"])
        if everyone and not droits.mention_everyone:
            return "L'auteur n'a pas la permission de mentionner @everyone."

        embed = discord.Embed(title=annonce["title"], description=annonce["content"], color=0x5865F2)
        embed.set_footer(text=f"Annonce de {auteur.display_name}")
        await channel.send(
            "@everyone" if everyone else None, embed=embed,
            allowed_mentions=discord.AllowedMentions(everyone=everyone, users=False, roles=False)
        )
        return None

async def setup(bot):
    await bot.add_cog(WebAnnouncements(bot))
