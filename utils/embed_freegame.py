import discord

# Icônes des plateformes
PLATFORM_ICONS = {
    "Epic Games": "https://upload.wikimedia.org/wikipedia/commons/3/31/Epic_Games_logo.png",
    "Steam": "https://upload.wikimedia.org/wikipedia/commons/8/83/Steam_icon_logo.svg",
    "GOG": "https://upload.wikimedia.org/wikipedia/commons/4/4a/GOG.com_logo.svg"
}

# Couleurs des embeds par plateforme
PLATFORM_COLORS = {
    "Epic Games": discord.Color.dark_gray(),
    "Steam": discord.Color.blue(),
    "GOG": discord.Color.purple()
}


def create_game_embed(game):
    """Crée un embed personnalisé pour un jeu gratuit."""

    title = game["title"]
    url = game["url"]
    description = game.get("description", "Aucune description disponible.")
    image = game.get("image", None)
    original_price = game.get("original_price", "???")
    free_until = game.get("free_until", "???")
    platform = game["source"]

    embed = discord.Embed(
        title=f"**{title} gratuit sur {platform} !**",
        url=url,
        description=description,
        color=PLATFORM_COLORS.get(platform, discord.Color.blue())
    )

    # Ajouter l'icône de la plateforme
    platform_icon = PLATFORM_ICONS.get(platform, None)
    if platform_icon:
        embed.set_thumbnail(url=platform_icon)

    # Ajout des informations principales
    embed.add_field(name="💰 Prix", value=f"~~{original_price}~~ ➜ **Gratuit**", inline=True)
    embed.add_field(name="📅 Offre jusqu'au", value=free_until, inline=True)
    embed.add_field(name="🔗 Lien", value=f"[Ouvrir dans la boutique !]({url})", inline=False)

    # Ajout de l'image du jeu
    if image:
        embed.set_image(url=image)

    # Footer
    embed.set_footer(text="Profitez-en tant que c'est gratuit ! 🎮")

    return embed
