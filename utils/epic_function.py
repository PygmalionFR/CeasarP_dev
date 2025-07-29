import requests

EPIC_API_URL = "https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions"


def get_epic_free_games():
    """Récupère les jeux gratuits sur Epic Games."""
    response = requests.get(EPIC_API_URL)
    data = response.json()

    free_games = []
    for game in data["data"]["Catalog"]["searchStore"]["elements"]:
        if game["price"]["totalPrice"]["discountPrice"] == 0:
            free_games.append({
                "title": game["title"],
                "image": game["keyImages"][0]["url"] if game["keyImages"] else None,
                "url": f"https://store.epicgames.com/p/{game['productSlug']}",
                "end_date": game["price"]["lineOffers"][0]["appliedRules"][0]["endDate"] if game["price"][
                    "lineOffers"] else "Inconnu",
                "source": "Epic Games"
            })

    return free_games
