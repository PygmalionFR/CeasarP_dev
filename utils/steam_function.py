import requests

STEAM_API_URL = "https://api.steampowered.com/ISteamApps/GetAppList/v2/"


def get_steam_free_games():
    """Récupère les jeux gratuits sur Steam."""
    response = requests.get(STEAM_API_URL)
    data = response.json()

    # Pour Steam, il faut une autre source ou une vérification manuelle, car cette API ne liste pas les jeux gratuits.
    # Ici, on retourne un exemple pour tester.
    free_games = [
        {
            "title": "Team Fortress 2",
            "image": "https://cdn.akamai.steamstatic.com/steam/apps/440/header.jpg",
            "url": "https://store.steampowered.com/app/440/Team_Fortress_2/",
            "end_date": "Permanent",
            "source": "Steam"
        }
    ]

    return free_games
