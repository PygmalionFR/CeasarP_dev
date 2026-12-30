import datetime
import random

import discord
from discord.ext import commands, tasks
from utils import db

# Sans réponse à une relance, le bot attend ce délai avant d'en envoyer une autre
PAUSE_SANS_REPONSE = datetime.timedelta(hours=24)
SIGNATURE = "💬 Relance de discussion"

QUESTIONS = [
    "Quel est le dernier jeu qui t'a vraiment accroché ?",
    "Quel film peux-tu revoir dix fois sans te lasser ?",
    "C'est quoi ta musique du moment ?",
    "Quel plat pourrais-tu manger tous les jours ?",
    "Si tu gagnais un voyage demain, tu partirais où ?",
    "Quelle série conseillerais-tu à tout le monde ici ?",
    "Quel super-pouvoir choisirais-tu, et pour quoi faire en premier ?",
    "Quel jeu de ton enfance mériterait un remake ?",
    "Raconte ta meilleure anecdote de jeu en ligne !",
    "Quel est le talent le plus inutile que tu possèdes ?",
    "Quel personnage de fiction inviterais-tu à dîner ?",
    "Quelle est la meilleure chose qui te soit arrivée cette semaine ?",
    "Quel objet sur ton bureau en dit le plus sur toi ?",
    "Quelle appli utilises-tu beaucoup trop ?",
    "Si tu pouvais maîtriser un métier en une nuit, ce serait lequel ?",
    "Quel est ton avis le plus impopulaire sur la nourriture ?",
    "Quelle époque aimerais-tu visiter pendant 24 heures ?",
    "Quel animal te ressemble le plus, et pourquoi ?",
    "Quel est le meilleur conseil qu'on t'ait donné ?",
    "Que devrait-on organiser sur ce serveur ?",
]

SONDAGES = [
    ("Tu préfères…", "🌊 Vivre à la mer", "⛰️ Vivre à la montagne"),
    ("Tu préfères…", "🦅 Pouvoir voler", "👻 Devenir invisible"),
    ("Tu préfères…", "⏪ Voyager dans le passé", "⏩ Voyager dans le futur"),
    ("Tu préfères…", "🎮 Jouer en solo", "👥 Jouer en équipe"),
    ("Tu préfères…", "🎬 Une soirée film", "🕹️ Une soirée jeux"),
    ("Tu préfères…", "🐶 Les chiens", "🐱 Les chats"),
    ("Tu préfères…", "🌅 Te lever tôt", "🌙 Te coucher tard"),
    ("Tu préfères…", "🧀 Un an sans fromage", "🍫 Un an sans chocolat"),
    ("Tu préfères…", "📵 Une semaine sans téléphone", "🎵 Un mois sans musique"),
    ("Le débat du jour :", "🥐 Pain au chocolat", "🥖 Chocolatine"),
    ("Le débat du jour :", "🍍 Ananas sur la pizza : oui", "🚫 Ananas sur la pizza : jamais"),
    ("Le débat du jour :", "🥣 Les céréales d'abord", "🥛 Le lait d'abord"),
]

DEFIS = [
    "Décris ton film préféré **uniquement avec des emojis**. Les autres doivent deviner !",
    "Écris une histoire à plusieurs : chacun ajoute **une seule phrase**. Je commence : « Cette nuit-là, le serveur s'est mis à parler tout seul… »",
    "Deux vérités, un mensonge : écris trois choses sur toi, les autres cherchent **le mensonge**.",
    "Poste la **dernière photo ou capture amusante** de ton téléphone (rien de privé !).",
    "Qui se lance ? Trouve le bon nombre avec **/justeprix**.",
    "Un volontaire pour un pierre, feuille, ciseaux ? Lance **/shifumi**.",
    "Qui a le courage ? Défie quelqu'un avec **/roulette_russe**.",
    "Fais deviner un jeu vidéo en **trois mots**, pas un de plus.",
]


class RelanceDiscussion(commands.Cog):
    """Relance la discussion quand le salon choisi sur le site est resté silencieux."""

    def __init__(self, bot):
        self.bot = bot
        self.paquets = {}  # Serveur -> relances restantes, pour ne pas répéter les mêmes
        self.derniers = {}  # Salon -> (id du dernier message, est-ce une relance)
        self.signales = set()  # Salons dont le manque de permissions a déjà été affiché

    async def cog_load(self):
        self.surveiller.start()

    async def cog_unload(self):
        self.surveiller.cancel()

    @tasks.loop(minutes=1)
    async def surveiller(self):
        try:
            serveurs = await db.fetch_all(
                "SELECT guild_id, chat_channel_id, chat_minutes FROM guilds "
                "WHERE present = 1 AND chat_channel_id IS NOT NULL"
            )
        except Exception as e:  # Base momentanément indisponible : on réessaie dans une minute
            print(f"Relance de discussion : {e!r}")
            return
        for serveur in serveurs:
            try:
                channel = self.bot.get_channel(serveur["chat_channel_id"])
                if isinstance(channel, discord.TextChannel) and channel.guild.id == serveur["guild_id"]:
                    await self.verifier(channel, datetime.timedelta(minutes=serveur["chat_minutes"]))
            except Exception as e:  # Un serveur en erreur ne bloque pas les autres
                print(f"Relance de discussion, serveur {serveur['guild_id']} : {e!r}")

    @surveiller.before_loop
    async def attendre(self):
        await self.bot.wait_until_ready()

    async def verifier(self, channel, delai):
        droits = channel.permissions_for(channel.guild.me)
        if not (droits.view_channel and droits.send_messages and droits.embed_links and droits.read_message_history):
            if channel.id not in self.signales:
                self.signales.add(channel.id)
                print(f"Relance de discussion : permissions manquantes dans #{channel.name}")
            return
        self.signales.discard(channel.id)

        dernier_id = channel.last_message_id
        if dernier_id and self.silence(dernier_id) < delai:
            return
        if dernier_id is None or self.derniers.get(channel.id, (None,))[0] != dernier_id:
            # Relire le salon : le dernier message connu a pu être supprimé
            message = await anext(channel.history(limit=1), None)
            if message is None:
                await self.relancer(channel)
                return
            if self.silence(message.id) < delai:
                return
            # Mémorisé avec l'id connu du salon, pour ne pas relire l'historique chaque minute
            self.derniers[channel.id] = (dernier_id or message.id, self.est_relance(message))

        if self.derniers[channel.id][1]:
            delai = max(delai, PAUSE_SANS_REPONSE)
        if self.silence(self.derniers[channel.id][0]) >= delai:
            await self.relancer(channel)

    @staticmethod
    def silence(message_id):
        return discord.utils.utcnow() - discord.utils.snowflake_time(message_id)

    def est_relance(self, message):
        return message.author.id == self.bot.user.id and (
            message.poll is not None or any(e.footer.text == SIGNATURE for e in message.embeds)
        )

    def tirer(self, guild_id):
        """Pioche une relance ; aucune ne revient avant que toutes soient passées."""
        if not self.paquets.get(guild_id):
            paquet = [("question", q) for q in QUESTIONS] + [("sondage", s) for s in SONDAGES] + [("defi", d) for d in DEFIS]
            random.shuffle(paquet)
            self.paquets[guild_id] = paquet
        return self.paquets[guild_id].pop()

    async def relancer(self, channel):
        genre, contenu = self.tirer(channel.guild.id)
        if genre == "sondage":
            titre, *choix = contenu
            if channel.permissions_for(channel.guild.me).send_polls:
                sondage = discord.Poll(question=titre, duration=datetime.timedelta(hours=24))
                for texte in choix:
                    emoji, libelle = texte.split(" ", 1)
                    sondage.add_answer(text=libelle, emoji=emoji)
                message = await channel.send(poll=sondage)
                self.derniers[channel.id] = (message.id, True)
                return
            contenu = f"{titre}\n\n" + "\n**ou**\n".join(choix)

        titre = {"question": "💭 La question du moment", "sondage": "⚖️ Fais ton choix", "defi": "🎯 Petit défi"}[genre]
        embed = discord.Embed(title=titre, description=contenu, color=0x5865F2)
        embed.set_footer(text=SIGNATURE)
        message = await channel.send(embed=embed)
        self.derniers[channel.id] = (message.id, True)


async def setup(bot):
    await bot.add_cog(RelanceDiscussion(bot))
