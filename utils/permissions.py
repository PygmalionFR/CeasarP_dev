from discord import app_commands
from utils import db

MEMBRES = ("membreplus_id", "membre_id")


def _a_un_role(interaction, reglages, champs):
    """True ou False selon les rôles du membre, None si aucun de ces rôles n'est défini."""
    # @everyone porte l'identifiant du serveur : il ne doit jamais donner l'accès
    autorises = {reglages.get(c) for c in champs} - {None, interaction.guild_id}
    if not autorises:
        return None
    return any(role.id in autorises for role in interaction.user.roles)


def roles_requis(*champs, defaut):
    """Réserve une commande aux rôles choisis sur le site.

    champs : rôles autorisés, parmi db.ROLE_FIELDS (ex. "fondateur_id").
    defaut : permission Discord exigée tant qu'aucun de ces rôles n'est défini.
    Les administrateurs du serveur gardent toujours l'accès.
    """
    if not champs or set(champs) - set(db.ROLE_FIELDS):
        raise ValueError(f"Rôles invalides : {champs}")

    async def verifier(interaction):
        if interaction.permissions.administrator:
            return True
        autorise = _a_un_role(interaction, await db.get_guild(interaction.guild_id), champs)
        if autorise is None:
            if getattr(interaction.permissions, defaut):
                return True
            raise app_commands.MissingPermissions([defaut])
        interaction.extras["acces_par_role"] = autorise
        return autorise

    # Lus par /help pour afficher le rôle requis
    verifier.champs, verifier.defaut = champs, defaut
    return app_commands.check(verifier)


def reserve_aux_membres():
    """Réserve une commande aux rôles Membre et Membre+, et au staff.

    Elle reste ouverte à tous tant que le rôle Membre n'est pas défini.
    """
    async def verifier(interaction):
        if interaction.guild_id is None or interaction.permissions.administrator:
            return True
        reglages = await db.get_guild(interaction.guild_id)
        if _a_un_role(interaction, reglages, ("membre_id",)) is None:
            return True
        return _a_un_role(interaction, reglages, db.ROLE_FIELDS)

    verifier.champs, verifier.defaut = MEMBRES, None
    return app_commands.check(verifier)


def verifier_salon(interaction, salon, permission):
    """Refuse d'agir dans un salon que l'utilisateur ne voit pas ou ne peut pas gérer.

    Un accès obtenu par rôle suffit si le salon est visible ; sinon il faut la permission dans ce salon.
    """
    droits = salon.permissions_for(interaction.user)
    exigee = "view_channel" if interaction.extras.get("acces_par_role") else permission
    if not getattr(droits, exigee):
        raise app_commands.MissingPermissions([exigee])
