import discord
import random
from discord import app_commands
from discord.ext import commands
from utils.permissions import reserve_aux_membres

BARILLET = 6


def tirer():
    """Fait tourner le barillet et tire : True si la balle part (1 chance sur 6)."""
    return random.randint(1, BARILLET) == 1


def resultat_du_tir(joueur, adversaire=None):
    """Effectue un tir et renvoie l'embed et la vue à afficher (vue None si la partie est finie)."""
    if tirer():
        description = f"{joueur.mention} a perdu ! 💀"
        if adversaire:
            description += f"\n🏆 {adversaire.mention} remporte le duel !"
        embed = discord.Embed(title="💥 BOOM!", description=description, color=discord.Color.dark_red())
        return embed, None

    if adversaire:
        description = f"{joueur.mention} a survécu !\nÀ toi de jouer, {adversaire.mention}."
        view = GameView(adversaire, joueur)
    else:
        description = f"{joueur.mention} a survécu ! Veux-tu rejouer ou abandonner ?"
        view = GameView(joueur)
    embed = discord.Embed(title="🔫 Roulette Russe", description=description, color=discord.Color.gold())
    return embed, view


class RouletteRusse(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="roulette_russe", description="Lance une partie de roulette russe")
    @reserve_aux_membres()
    @app_commands.guild_only()
    @app_commands.describe(user="Défier un membre pour une partie de roulette russe")
    async def roulette_russe(self, interaction: discord.Interaction, user: discord.Member = None):
        if user and user.bot:
            await interaction.response.send_message("❌ Tu ne peux pas défier un bot.", ephemeral=True)
            return

        if user and user != interaction.user:
            embed = discord.Embed(
                title="Roulette Russe",
                description=f"{user.mention}, {interaction.user.mention} vous défie à une partie de roulette russe !",
                color=discord.Color.red()
            )
            view = DuelConfirmationView(interaction.user, user)
        else:
            embed, view = resultat_du_tir(interaction.user)

        if view is None:
            await interaction.response.send_message(embed=embed)
            return
        await interaction.response.send_message(embed=embed, view=view)
        view.message = await interaction.original_response()


class RouletteView(discord.ui.View):
    """Base commune : réserve les boutons aux joueurs concernés et les désactive après 3 minutes."""

    def __init__(self, joueurs, refus):
        super().__init__(timeout=180)
        self.joueurs = joueurs
        self.refus = refus
        self.message = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user in self.joueurs:
            return True
        await interaction.response.send_message(self.refus, ephemeral=True)
        return False

    async def suivant(self, interaction: discord.Interaction, embed, view=None):
        """Remplace le message par l'étape suivante de la partie."""
        self.stop()
        if view:
            view.message = self.message
        await interaction.response.edit_message(embed=embed, view=view)

    async def on_timeout(self):
        for bouton in self.children:
            bouton.disabled = True
        if self.message:
            try:
                await self.message.edit(view=self)
            except discord.HTTPException:
                pass  # Message supprimé ou inaccessible


class GameView(RouletteView):
    """Tour d'un joueur, en solo (sans adversaire) ou en duel."""

    def __init__(self, joueur, adversaire=None):
        super().__init__([joueur], "Ce n'est pas à vous de jouer.")
        self.joueur = joueur
        self.adversaire = adversaire
        self.jouer.label = "Tirer" if adversaire else "Rejouer"

    @discord.ui.button(label="Rejouer", emoji="🔫", style=discord.ButtonStyle.danger)
    async def jouer(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed, view = resultat_du_tir(self.joueur, self.adversaire)
        await self.suivant(interaction, embed, view)

    @discord.ui.button(label="Abandonner", emoji="🏳️", style=discord.ButtonStyle.secondary)
    async def abandonner(self, interaction: discord.Interaction, button: discord.ui.Button):
        description = f"{self.joueur.mention} abandonne la partie."
        if self.adversaire:
            description += f"\n🏆 {self.adversaire.mention} remporte le duel !"
        embed = discord.Embed(title="🏳️ Abandon", description=description, color=discord.Color.greyple())
        await self.suivant(interaction, embed)


class DuelConfirmationView(RouletteView):
    def __init__(self, challenger, challenged):
        super().__init__([challenged], "Ce n'est pas votre duel.")
        self.challenger = challenger
        self.challenged = challenged

    @discord.ui.button(label="Accepter", style=discord.ButtonStyle.success)
    async def accept(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="Roulette Russe",
            description=f"Qui commence ? {self.challenger.mention} ou {self.challenged.mention} ?",
            color=discord.Color.blue()
        )
        await self.suivant(interaction, embed, TurnSelectionView(self.challenger, self.challenged))

    @discord.ui.button(label="Refuser", style=discord.ButtonStyle.danger)
    async def refuse(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = discord.Embed(
            title="Défi refusé",
            description=f"{self.challenged.mention} a refusé le duel.",
            color=discord.Color.greyple()
        )
        await self.suivant(interaction, embed)


class TurnSelectionView(RouletteView):
    """Choix du joueur qui commence le duel, par l'un des deux joueurs."""

    def __init__(self, challenger, challenged):
        super().__init__([challenger, challenged], "Ce n'est pas votre duel.")
        self.challenger = challenger
        self.challenged = challenged
        self.premier.label = challenger.display_name
        self.second.label = challenged.display_name

    async def commencer(self, interaction, joueur, adversaire):
        embed = discord.Embed(
            title="🔫 Roulette Russe",
            description=f"{joueur.mention} commence. À toi de tirer !",
            color=discord.Color.gold()
        )
        await self.suivant(interaction, embed, GameView(joueur, adversaire))

    @discord.ui.button(style=discord.ButtonStyle.primary, label="Joueur 1")
    async def premier(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.commencer(interaction, self.challenger, self.challenged)

    @discord.ui.button(style=discord.ButtonStyle.primary, label="Joueur 2")
    async def second(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.commencer(interaction, self.challenged, self.challenger)


async def setup(bot):
    await bot.add_cog(RouletteRusse(bot))
