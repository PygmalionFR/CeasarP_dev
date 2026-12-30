"""Crée la base MySQL, son utilisateur dédié, et importe les anciens fichiers JSON.

Relançable sans risque : les données déjà en base ne sont jamais écrasées.
Usage : python tools/setup_db.py   (WAMP doit être démarré)
"""
import base64
import json
import os
import re
import secrets
from pathlib import Path

import mysql.connector
from dotenv import dotenv_values

RACINE = Path(__file__).resolve().parent.parent
ENV = RACINE / ".env"
BASE = "ceasarp"
NOUVELLES_COLONNES = {
    "chat_channel_id": "BIGINT UNSIGNED NULL AFTER game_enabled",
    "chat_minutes": "SMALLINT UNSIGNED NOT NULL DEFAULT 60 AFTER chat_channel_id",
}


def completer_env():
    """Ajoute à .env les variables manquantes, sans toucher aux existantes."""
    env = dotenv_values(ENV)
    token = env.get("key_test") or ""
    debut = token.split(".")[0]
    try:
        client_id = base64.b64decode(debut + "=" * (-len(debut) % 4)).decode()
    except ValueError:
        client_id = ""
    defauts = {
        "DB_HOST": "127.0.0.1", "DB_PORT": "3306", "DB_USER": BASE,
        "DB_PASSWORD": secrets.token_urlsafe(24), "DB_NAME": BASE,
        "DISCORD_CLIENT_ID": client_id, "DISCORD_CLIENT_SECRET": "",
        "SITE_URL": "http://localhost/ceasarp",
    }
    manquants = {k: v for k, v in defauts.items() if k not in env}
    if manquants:
        texte = ENV.read_text(encoding="utf-8")
        if texte and not texte.endswith("\n"):
            texte += "\n"
        ENV.write_text(texte + "".join(f"{k}={v}\n" for k, v in manquants.items()), encoding="utf-8")
        print("Ajouté à .env :", ", ".join(manquants))
    return dotenv_values(ENV)


def lire_json(nom):
    fichier = RACINE / "data" / nom
    return json.loads(fichier.read_text(encoding="utf-8")) if fichier.exists() else {}


def main():
    env = completer_env()
    base, user = env["DB_NAME"], env["DB_USER"]
    if not re.fullmatch(r"\w+", base) or not re.fullmatch(r"\w+", user):
        raise SystemExit("DB_NAME et DB_USER ne doivent contenir que des lettres, chiffres et _")

    cnx = mysql.connector.connect(
        host=env["DB_HOST"], port=int(env["DB_PORT"]),
        user=os.getenv("MYSQL_ROOT_USER", "root"), password=os.getenv("MYSQL_ROOT_PASSWORD", ""),
    )
    c = cnx.cursor()
    c.execute(f"CREATE DATABASE IF NOT EXISTS `{base}` CHARACTER SET utf8mb4")
    for hote in ("localhost", "127.0.0.1"):
        c.execute(f"CREATE USER IF NOT EXISTS '{user}'@'{hote}' IDENTIFIED BY %s", (env["DB_PASSWORD"],))
        c.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON `{base}`.* TO '{user}'@'{hote}'")
    c.execute(f"USE `{base}`")

    schema = re.sub(r"--.*", "", (RACINE / "sql" / "schema.sql").read_text(encoding="utf-8"))
    for requete in filter(str.strip, schema.split(";")):
        c.execute(requete)

    # Colonnes ajoutées après la première version : compléter les bases déjà créées
    c.execute("SELECT column_name FROM information_schema.columns WHERE table_schema = %s AND table_name = 'guilds'", (base,))
    existantes = {ligne[0] for ligne in c.fetchall()}
    for colonne, definition in NOUVELLES_COLONNES.items():
        if colonne not in existantes:
            c.execute(f"ALTER TABLE guilds ADD COLUMN {colonne} {definition}")
            print(f"Colonne ajoutée : {colonne}")

    serveurs, xp, jeux = lire_json("servers.json"), lire_json("xp_data.json"), lire_json("game.json")
    colonnes = ("owner_id", "welcome_channel_id", "log_channel_id", "fondateur_id",
                "admin_id", "modo_id", "membreplus_id", "membre_id")
    for gid in set(serveurs) | set(xp) | set(jeux):
        s = serveurs.get(gid, {})
        c.execute(
            f"INSERT IGNORE INTO guilds (guild_id, xp_log_channel_id, game_channel_id, {', '.join(colonnes)}) "
            f"VALUES ({', '.join(['%s'] * (3 + len(colonnes)))})",
            (gid, xp.get(gid, {}).get("xp_log_channel"), jeux.get(gid, {}).get("channel_id"),
             *(s.get(k) for k in colonnes)),
        )
        for uid, d in xp.get(gid, {}).items():
            if uid.isdigit():
                c.execute("INSERT IGNORE INTO xp (guild_id, user_id, xp, level) VALUES (%s, %s, %s, %s)",
                          (gid, uid, d["xp"], d["level"]))
    cnx.commit()
    for table in ("guilds", "xp"):
        c.execute(f"SELECT COUNT(*) FROM {table}")
        print(f"{table} : {c.fetchone()[0]} ligne(s)")
    cnx.close()


if __name__ == "__main__":
    main()
