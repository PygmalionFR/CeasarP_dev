import requests

GOG_API_URL = "https://www.gog.com/games/ajax/filtered?mediaType=game&price=free"


def get_gog_free_games():
    """Récupère les jeux gratuits sur GOG."""
    response = requests.get(GOG_API_URL, timeout=10)
    data = response.json()

    free_games = []
    for game in data["products"]:
        free_games.append({
            "title": game["title"],
            "image": game["image"] if "image" in game else None,
            "url": f"https://www.gog.com{game['url']}",
            "free_until": "Permanent",
            "source": "GOG"
        })

    return free_games
