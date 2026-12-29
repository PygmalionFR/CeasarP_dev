"""Accès à la base MySQL partagée avec l'interface web."""
import asyncio
import os
import threading

import mysql.connector
from mysql.connector import pooling

POOL_SIZE = 5
_pool = None
_lock = threading.Lock()
_places = threading.BoundedSemaphore(POOL_SIZE)

ROLE_FIELDS = ("fondateur_id", "admin_id", "modo_id", "membreplus_id", "membre_id")


def _get_pool():
    global _pool
    with _lock:
        if _pool is None:
            _pool = pooling.MySQLConnectionPool(
                pool_name="ceasarp", pool_size=POOL_SIZE,
                host=os.getenv("DB_HOST", "127.0.0.1"), port=int(os.getenv("DB_PORT", "3306")),
                user=os.getenv("DB_USER"), password=os.getenv("DB_PASSWORD"),
                database=os.getenv("DB_NAME"), charset="utf8mb4", connection_timeout=5,
            )
        return _pool


async def _run(fonction):
    """Exécute fonction(curseur) dans une transaction, sans bloquer le bot."""
    def travail():
        with _places:
            connexion = _get_pool().get_connection()
            try:
                curseur = connexion.cursor(dictionary=True)
                resultat = fonction(curseur)
                connexion.commit()
                curseur.close()
                return resultat
            except BaseException:
                connexion.rollback()
                raise
            finally:
                connexion.close()
    return await asyncio.to_thread(travail)


async def fetch_all(sql, params=()):
    def f(c):
        c.execute(sql, params)
        return c.fetchall()
    return await _run(f)


async def execute(sql, params=()):
    """Exécute une requête d'écriture et renvoie le nombre de lignes touchées."""
    def f(c):
        c.execute(sql, params)
        return c.rowcount
    return await _run(f)


async def check():
    await fetch_all("SELECT 1 FROM guilds LIMIT 1")


# --- Serveurs -------------------------------------------------------------

async def get_guild(guild_id):
    """Réglages d'un serveur, ou dictionnaire vide s'il est inconnu."""
    lignes = await fetch_all("SELECT * FROM guilds WHERE guild_id = %s", (guild_id,))
    return lignes[0] if lignes else {}


async def get_log_channel(guild):
    """Salon de logs du serveur, ou None s'il n'est pas défini ou n'existe plus."""
    channel_id = (await get_guild(guild.id)).get("log_channel_id")
    return guild.get_channel(channel_id) if channel_id else None


async def sync_guild(guild):
    """Copie le nom, les salons textuels et les rôles du serveur pour l'interface web."""
    icone = str(guild.icon.url) if guild.icon else None
    salons = [(guild.id, s.id, s.name, i) for i, s in enumerate(guild.text_channels)]
    roles = [(guild.id, r.id, r.name, r.position) for r in guild.roles if not r.is_default()]

    def f(c):
        c.execute(
            "INSERT INTO guilds (guild_id, name, icon, owner_id, present) VALUES (%s, %s, %s, %s, 1) "
            "ON DUPLICATE KEY UPDATE name = VALUES(name), icon = VALUES(icon), owner_id = VALUES(owner_id), present = 1",
            (guild.id, guild.name, icone, guild.owner_id),
        )
        c.execute("DELETE FROM guild_channels WHERE guild_id = %s", (guild.id,))
        if salons:
            c.executemany("INSERT INTO guild_channels (guild_id, channel_id, name, position) VALUES (%s, %s, %s, %s)", salons)
        c.execute("DELETE FROM guild_roles WHERE guild_id = %s", (guild.id,))
        if roles:
            c.executemany("INSERT INTO guild_roles (guild_id, role_id, name, position) VALUES (%s, %s, %s, %s)", roles)
    await _run(f)


async def set_present(guild_ids):
    """Marque comme absents les serveurs que le bot a quittés."""
    if guild_ids:
        marques = ", ".join(["%s"] * len(guild_ids))
        await execute(f"UPDATE guilds SET present = (guild_id IN ({marques}))", tuple(guild_ids))
    else:
        await execute("UPDATE guilds SET present = 0")


# --- XP ---------------------------------------------------------------------

def xp_for_next_level(level):
    """XP nécessaire pour passer au niveau suivant (même formule dans web/src/app.php)."""
    if level == 0:
        return 1
    return int(50 * (1.3 ** (level - 1)))


async def get_xp(guild_id, user_id):
    lignes = await fetch_all("SELECT xp, level FROM xp WHERE guild_id = %s AND user_id = %s", (guild_id, user_id))
    return lignes[0] if lignes else None


async def add_xp(guild_id, user, gain):
    """Ajoute de l'XP. Renvoie (niveau, xp, a_monté_de_niveau)."""
    def f(c):
        c.execute(
            "INSERT INTO xp (guild_id, user_id, username, avatar) VALUES (%s, %s, %s, %s) "
            "ON DUPLICATE KEY UPDATE username = VALUES(username), avatar = VALUES(avatar)",
            (guild_id, user.id, user.display_name, str(user.display_avatar.url)),
        )
        c.execute("SELECT xp, level FROM xp WHERE guild_id = %s AND user_id = %s FOR UPDATE", (guild_id, user.id))
        ligne = c.fetchone()
        xp, level = ligne["xp"] + gain, ligne["level"]
        depart = level
        while xp >= xp_for_next_level(level):
            xp -= xp_for_next_level(level)
            level += 1
        c.execute("UPDATE xp SET xp = %s, level = %s WHERE guild_id = %s AND user_id = %s", (xp, level, guild_id, user.id))
        return level, xp, level > depart
    return await _run(f)


async def reset_xp(guild_id):
    return await execute("UPDATE xp SET xp = 0, level = 0 WHERE guild_id = %s", (guild_id,))
