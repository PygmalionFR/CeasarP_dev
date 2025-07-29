import discord
import random
from discord import app_commands
from discord.ext import commands


class RouletteRusse(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        print("RouletteRusse cog initialized")

    @app_commands.command(name="roulette_russe", description="Lance une partie de roulette russe")
    @app_commands.describe(user="Défier un membre pour une partie de roulette russe")
    async def roulette_russe(self, interaction: discord.Interaction, user: discord.Member = None):
        print(f"Command executed by {interaction.user}")
        if user and user != interaction.user:
            print(f"Duel requested with {user}")
            embed = discord.Embed(
                title="Roulette Russe",
                description=f"{user.mention}, {interaction.user.mention} vous défie à une partie de roulette russe !",
                color=discord.Color.red()
            )
            view = DuelConfirmationView(interaction.user, user)
            await interaction.response.send_message(embed=embed, view=view)
        else:
            print("Starting solo game")
            await self.start_game(interaction, interaction.user)

    async def start_game(self, interaction: discord.Interaction, user1=None, user2=None, turn=None):
        print("Starting game logic")
        barillet = 6
        bullet = random.randint(1, barillet)
        print(f"Bullet position: {bullet}")

        if user1 is None:
            user1 = interaction.user  # Assigne l'utilisateur par défaut en solo

        turn = user1 if turn is None else user2 if turn == user1 else user1
        print(f"Current turn: {turn}")

        if bullet == 1:
            print(f"{turn} has lost")
            embed = discord.Embed(
                title="💥 BOOM!",
                description=f"{turn.mention} a perdu ! 💀",
                color=discord.Color.dark_red()
            )
            await interaction.response.send_message(embed=embed)
        else:
            print(f"{turn} survived")
            embed = discord.Embed(
                title="🔫 Roulette Russe",
                description=f"{turn.mention} a survécu ! Veux-tu rejouer ou abandonner ?",
                color=discord.Color.gold()
            )
            view = SoloGameView(interaction, self.start_game, turn, user1, user2)
            await interaction.response.send_message(embed=embed, view=view)


class DuelConfirmationView(discord.ui.View):
    def __init__(self, challenger, challenged):
        super().__init__()
        self.challenger = challenger
        self.challenged = challenged
        print(f"DuelConfirmationView initialized for {challenger} vs {challenged}")

    @discord.ui.button(label="Accepter", style=discord.ButtonStyle.success)
    async def accept(self, interaction: discord.Interaction, button: discord.ui.Button):
        print(f"{interaction.user} accepted the duel")
        if interaction.user != self.challenged:
            return await interaction.response.send_message("Ce n'est pas votre duel.", ephemeral=True)

        embed = discord.Embed(
            title="Roulette Russe",
            description=f"Qui commence ? {self.challenger.mention} ou {self.challenged.mention} ?",
            color=discord.Color.blue()
        )
        view = TurnSelectionView(self.challenger, self.challenged)
        await interaction.response.edit_message(embed=embed, view=view)

    @discord.ui.button(label="Refuser", style=discord.ButtonStyle.danger)
    async def refuse(self, interaction: discord.Interaction, button: discord.ui.Button):
        print(f"{interaction.user} refused the duel")
        if interaction.user != self.challenged:
            return await interaction.response.send_message("Ce n'est pas votre duel.", ephemeral=True)

        embed = discord.Embed(
            title="Défi refusé",
            description=f"{self.challenged.mention} a refusé le duel.",
            color=discord.Color.greyple()
        )
        await interaction.response.edit_message(embed=embed, view=None)


async def setup(bot):
    print("Loading RouletteRusse cog")
    await bot.add_cog(RouletteRusse(bot))
