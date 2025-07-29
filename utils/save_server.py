import json
import os

SERVERS_FILE = "data/servers.json"  # Vérifie que ce chemin est correct

def load_servers():
    """Charge les serveurs depuis le fichier JSON."""
    if not os.path.exists(SERVERS_FILE):
        return {}

    try:
        with open(SERVERS_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError:
        print("❌ Erreur : Le fichier JSON est corrompu. Réinitialisation...")
        return {}

def save_servers(data):
    """Sauvegarde les données des serveurs dans le fichier JSON."""
    with open(SERVERS_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

def add_server(guild):
    """Ajoute un serveur au fichier JSON avec les valeurs par défaut."""
    servers = load_servers()
    server_id = str(guild.id)  # ID sous forme de chaîne

    if server_id not in servers:
        servers[server_id] = {
            "owner_id": guild.owner.id,
            "welcome_channel_id": None,
            "log_channel_id": None,
            "film_id": None,
            "first_msg": False,
            "fondateur_id": None,
            "admin_id": None,
            "modo_id": None,
            "membreplus_id": None,
            "membre_id": None
        }
        save_servers(servers)
        print(f"✅ Serveur ajouté au fichier JSON : {server_id}")
    else:
        print(f"ℹ️ Serveur {server_id} déjà enregistré.")
