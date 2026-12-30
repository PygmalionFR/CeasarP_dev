<?php
declare(strict_types=1);

/* Traitement des formulaires. Les droits sur le serveur sont déjà vérifiés. */

function enregistrer_config(array $serveur, array $droits): void
{
    $id = $serveur['guild_id'];
    $salons = salons($id);
    $roles = roles($id);
    $valeurs = [];
    $groupes = [[array_keys(SALONS), $salons, 'Salon']];
    if (peut_choisir_roles($serveur, $droits)) {
        $groupes[] = [array_keys(ROLES), $roles, 'Rôle'];
    } elseif (array_intersect_key(ROLES, $_POST)) {
        throw new ErreurSite('Seuls les administrateurs et les fondateurs peuvent choisir les rôles.', 403);
    }
    foreach ($groupes as [$champs, $permis, $type]) {
        foreach ($champs as $nom) {
            $v = champ($nom);
            if ($v !== '' && !isset($permis[$v])) {
                throw new ErreurSite("$type inconnu sur ce serveur. Recharge la page et recommence.");
            }
            $valeurs[$nom] = $v === '' ? null : $v;
        }
    }
    $valeurs['game_enabled'] = champ('game_enabled') === '1' ? 1 : 0;
    if ($valeurs['game_enabled'] && $valeurs['game_channel_id'] === null) {
        throw new ErreurSite('Choisis un salon pour les jeux gratuits avant de les activer.');
    }
    $minutes = filter_var(champ('chat_minutes'), FILTER_VALIDATE_INT, ['options' => ['min_range' => 2, 'max_range' => 1440]]);
    if ($minutes === false) {
        throw new ErreurSite('Le délai de relance doit être compris entre 2 et 1440 minutes.');
    }
    $valeurs['chat_minutes'] = $minutes;
    $sql = implode(', ', array_map(fn($c) => "$c = ?", array_keys($valeurs)));
    requete("UPDATE guilds SET $sql WHERE guild_id = ?", [...array_values($valeurs), $id]);
    flash('Configuration enregistrée. Le bot l\'utilise immédiatement.');
}

function modifier_xp(array $serveur): void
{
    $niveau = filter_var(champ('level'), FILTER_VALIDATE_INT, ['options' => ['min_range' => 0, 'max_range' => 100]]);
    if ($niveau === false) {
        throw new ErreurSite('Le niveau doit être compris entre 0 et 100.');
    }
    $max = xp_requis($niveau) - 1;
    $xp = filter_var(champ('xp'), FILTER_VALIDATE_INT, ['options' => ['min_range' => 0, 'max_range' => $max]]);
    if ($xp === false) {
        throw new ErreurSite("Au niveau $niveau, l'XP doit être comprise entre 0 et $max.");
    }
    requete('UPDATE xp SET level = ?, xp = ? WHERE guild_id = ? AND user_id = ?', [$niveau, $xp, $serveur['guild_id'], champ('user_id')]);
    flash('XP du membre modifiée.');
}

function reinitialiser_xp(array $serveur, array $droits): void
{
    if (!$droits['admin']) {
        throw new ErreurSite("Seul un administrateur peut réinitialiser l'XP.", 403);
    }
    if (champ('confirmation') !== 'RESET') {
        throw new ErreurSite('Tape RESET pour confirmer la réinitialisation.');
    }
    requete('UPDATE xp SET xp = 0, level = 0 WHERE guild_id = ?', [$serveur['guild_id']]);
    flash("L'XP de tous les membres a été réinitialisée.");
}

function creer_annonce(array $serveur, array $droits): void
{
    $salon = champ('channel_id');
    $titre = champ('title');
    $contenu = str_replace("\r\n", "\n", champ('content'));
    $everyone = champ('mention_everyone') === '1';
    if (!isset(salons($serveur['guild_id'])[$salon])) {
        throw new ErreurSite('Choisis un salon de ce serveur.');
    }
    if ($titre === '' || mb_strlen($titre) > 200) {
        throw new ErreurSite('Le titre est obligatoire (200 caractères maximum).');
    }
    if ($contenu === '' || mb_strlen($contenu) > 4000) {
        throw new ErreurSite('Le message est obligatoire (4000 caractères maximum).');
    }
    if ($everyone && !$droits['everyone']) {
        throw new ErreurSite("Tu n'as pas la permission de mentionner @everyone.", 403);
    }
    requete(
        'INSERT INTO announcements (guild_id, channel_id, author_id, author_name, title, content, mention_everyone) VALUES (?, ?, ?, ?, ?, ?, ?)',
        [$serveur['guild_id'], $salon, $_SESSION['user']['id'], $_SESSION['user']['nom'], $titre, $contenu, (int) $everyone]
    );
    flash('Annonce transmise au bot. Recharge la page dans quelques secondes pour voir si elle est publiée.');
}
