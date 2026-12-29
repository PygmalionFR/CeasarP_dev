import datetime
import requests

EPIC_API_URL = "https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions?locale=fr&country=FR&allowCountries=FR"


def _offre_gratuite_en_cours(game):
    """Renvoie la date de fin de l'offre gratuite en cours, ou None."""
    maintenant = datetime.datetime.now(datetime.timezone.utc)
    for groupe in (game.get("promotions") or {}).get("promotionalOffers", []):
        for offre in groupe["promotionalOffers"]:
            debut = datetime.datetime.fromisoformat(offre["startDate"])
            fin = datetime.datetime.fromisoformat(offre["endDate"])
            if offre["discountSetting"]["discountPercentage"] == 0 and debut <= maintenant < fin:
                return fin
    return None


def _slug(game):
    pages = (game.get("offerMappings") or []) + ((game.get("catalogNs") or {}).get("mappings") or [])
    for slug in [p.get("pageSlug") for p in pages] + [game.get("productSlug")]:
        if slug and slug != "[]":
            return slug.removesuffix("/home")
    return None


def get_epic_free_games():
    """Récupère les jeux actuellement offerts sur Epic Games."""
    response = requests.get(EPIC_API_URL, timeout=10)
    response.raise_for_status()

    free_games = []
    for game in response.json()["data"]["Catalog"]["searchStore"]["elements"]:
        fin = _offre_gratuite_en_cours(game)
        if fin is None:
            continue
        slug = _slug(game)
        prix = game["price"]["totalPrice"]
        free_games.append({
            "title": game["title"],
            "description": game.get("description") or "Aucune description disponible.",
            "image": game["keyImages"][0]["url"] if game.get("keyImages") else None,
            "url": f"https://store.epicgames.com/fr/p/{slug}" if slug else "https://store.epicgames.com/fr/free-games",
            "original_price": prix["fmtPrice"]["originalPrice"] if prix["originalPrice"] else "???",
            "free_until": fin.strftime("%d/%m/%Y"),
            "source": "Epic Games"
        })

    return free_games
