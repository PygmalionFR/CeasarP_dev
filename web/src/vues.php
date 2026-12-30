<?php
declare(strict_types=1);

function page(string $titre, callable $contenu, ?array $serveur = null, string $onglet = ''): void
{
    $user = $_SESSION['user'] ?? null;
    $flash = $_SESSION['flash'] ?? null;
    unset($_SESSION['flash']);
    ?>
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title><?= h($titre) ?> · CeasarP</title>
    <link rel="stylesheet" href="<?= h(config('SITE_URL')) ?>/style.css">
</head>
<body>
<header class="haut">
    <a class="marque" href="<?= h(url()) ?>">CeasarP</a>
    <?php if ($user): ?>
    <form method="post" action="<?= h(url('deconnexion')) ?>">
        <?= champ_csrf() ?>
        <span><?= h($user['nom']) ?></span>
        <button class="discret">Se déconnecter</button>
    </form>
    <?php endif ?>
</header>
<main>
    <?php if ($serveur): ?>
    <p class="retour"><a href="<?= h(url()) ?>">← Tous les serveurs</a></p>
    <h1><?= h($serveur['name'] ?: $serveur['guild_id']) ?></h1>
    <nav class="onglets">
        <?php foreach (['config' => 'Configuration', 'xp' => 'XP', 'annonces' => 'Annonces'] as $p => $nom): ?>
        <a href="<?= h(url($p, ['serveur' => $serveur['guild_id']])) ?>"<?= $p === $onglet ? ' aria-current="page"' : '' ?>><?= $nom ?></a>
        <?php endforeach ?>
    </nav>
    <?php endif ?>
    <?php if ($flash): ?>
    <p class="flash <?= h($flash[0]) ?>" role="status"><?= h($flash[1]) ?></p>
    <?php endif ?>
    <?php $contenu() ?>
</main>
</body>
</html>
<?php
}

function menu(string $nom, array $options, mixed $actuel, string $prefixe, bool $actif = true): void
{
    echo '<select id="', $nom, '" name="', $nom, '"', $actif ? '' : ' disabled', '><option value="">Non défini</option>';
    foreach ($options as $id => $libelle) {
        echo '<option value="', h($id), '"', (string) $id === (string) $actuel ? ' selected' : '', '>', h($prefixe . $libelle), '</option>';
    }
    // Un salon ou rôle supprimé de Discord n'est plus proposé : le signaler
    echo '</select>';
    if ($actuel && !isset($options[$actuel])) {
        echo '<small class="alerte">L\'ancien choix n\'existe plus sur Discord.</small>';
    }
}

function vue_accueil(): void
{
    page('Connexion', function () { ?>
    <section class="accueil">
        <h1>Gère ton bot depuis le navigateur</h1>
        <p>Configuration, XP des membres et annonces, pour les serveurs où tu as la permission « Gérer le serveur ».</p>
        <a class="bouton" href="<?= h(url('connexion')) ?>">Se connecter avec Discord</a>
    </section>
    <?php });
}

function vue_serveurs(array $serveurs): void
{
    page('Serveurs', function () use ($serveurs) { ?>
    <h1>Tes serveurs</h1>
    <?php if (!$serveurs): ?>
    <p>Aucun serveur à gérer. Il faut que le bot soit présent sur le serveur, qu'il ait démarré au moins une fois, et que tu aies la permission « Gérer le serveur ».</p>
    <?php endif ?>
    <ul class="serveurs">
        <?php foreach ($serveurs as $s): ?>
        <li><a href="<?= h(url('config', ['serveur' => $s['guild_id']])) ?>">
            <?php if ($s['icon']): ?><img src="<?= h($s['icon']) ?>" alt="" width="44" height="44">
            <?php else: ?><span class="initiale" aria-hidden="true"><?= h(mb_strtoupper(mb_substr($s['name'] ?: '?', 0, 1))) ?></span><?php endif ?>
            <strong><?= h($s['name'] ?: $s['guild_id']) ?></strong>
        </a></li>
        <?php endforeach ?>
    </ul>
    <?php });
}

function vue_config(array $s, bool $roles_modifiables): void
{
    $salons = salons($s['guild_id']);
    $roles = roles($s['guild_id']);
    page('Configuration', function () use ($s, $salons, $roles, $roles_modifiables) { ?>
    <?php if (!$salons): ?>
    <p class="flash erreur">Les salons ne sont pas encore connus. Démarre le bot, puis recharge cette page.</p>
    <?php return; endif ?>
    <form method="post">
        <?= champ_csrf() ?>
        <section class="bloc">
            <h2>Salons</h2>
            <?php foreach (SALONS as $nom => [$titre, $aide]): ?>
            <div class="ligne">
                <label for="<?= $nom ?>"><?= h($titre) ?><small><?= h($aide) ?></small></label>
                <div><?php menu($nom, $salons, $s[$nom], '# ') ?></div>
            </div>
            <?php endforeach ?>
            <div class="ligne">
                <label for="chat_minutes">Relancer après<small>Minutes sans message, de 2 à 1440 (24 heures). Sans réponse, le bot attend 24 heures avant de recommencer.</small></label>
                <div><input type="number" id="chat_minutes" name="chat_minutes" min="2" max="1440" required value="<?= h($s['chat_minutes']) ?>"></div>
            </div>
            <label class="case"><input type="checkbox" name="game_enabled" value="1"<?= $s['game_enabled'] ? ' checked' : '' ?>> Annoncer les jeux gratuits</label>
        </section>
        <section class="bloc">
            <h2>Rôles</h2>
            <p>Ces rôles décident qui peut utiliser les commandes du bot. La commande <code>/help</code> affiche les rôles requis pour chacune. Les administrateurs du serveur ont toujours accès à tout.</p>
            <?php if (!$roles_modifiables): ?>
            <p>Seuls les administrateurs et les fondateurs peuvent les changer. Si on vient de te donner ce rôle, déconnecte-toi puis reconnecte-toi.</p>
            <?php endif ?>
            <?php foreach (ROLES as $nom => $titre): ?>
            <div class="ligne">
                <label for="<?= $nom ?>"><?= h($titre) ?></label>
                <div><?php menu($nom, $roles, $s[$nom], '@', $roles_modifiables) ?></div>
            </div>
            <?php endforeach ?>
        </section>
        <button class="bouton">Enregistrer la configuration</button>
    </form>
    <?php }, $s, 'config');
}

function vue_xp(array $s, array $droits, array $membres, int $numero, bool $suite): void
{
    page('XP', function () use ($s, $droits, $membres, $numero, $suite) { ?>
    <?php if (!$membres): ?>
    <p>Aucun membre n'a encore d'XP. Elle se gagne en écrivant sur le serveur.</p>
    <?php else: ?>
    <div class="defile"><table>
        <thead><tr><th>Rang</th><th>Membre</th><th>Progression</th><th>Niveau et XP</th></tr></thead>
        <tbody>
        <?php foreach ($membres as $i => $m): $requis = xp_requis($m['level']); $nom = $m['username'] ?? $m['user_id']; ?>
        <tr>
            <td><?= ($numero - 1) * 50 + $i + 1 ?></td>
            <td class="membre"><?php if ($m['avatar']): ?><img src="<?= h($m['avatar']) ?>" alt="" width="32" height="32" loading="lazy"><?php endif ?><?= h($nom) ?></td>
            <td><progress max="<?= $requis ?>" value="<?= $m['xp'] ?>"></progress><small><?= $m['xp'] ?> / <?= $requis ?> XP</small></td>
            <td><form method="post" class="xp">
                <?= champ_csrf() ?>
                <input type="hidden" name="action" value="modifier">
                <input type="hidden" name="user_id" value="<?= h($m['user_id']) ?>">
                <input type="number" name="level" min="0" max="100" value="<?= $m['level'] ?>" aria-label="Niveau de <?= h($nom) ?>">
                <input type="number" name="xp" min="0" value="<?= $m['xp'] ?>" aria-label="XP de <?= h($nom) ?>">
                <button class="discret">Modifier</button>
            </form></td>
        </tr>
        <?php endforeach ?>
        </tbody>
    </table></div>
    <?php endif ?>
    <p class="pagination">
        <?php if ($numero > 1): ?><a href="<?= h(url('xp', ['serveur' => $s['guild_id'], 'p' => $numero - 1])) ?>">← Précédents</a><?php endif ?>
        <?php if ($suite): ?><a href="<?= h(url('xp', ['serveur' => $s['guild_id'], 'p' => $numero + 1])) ?>">Suivants →</a><?php endif ?>
    </p>
    <?php if ($droits['admin'] && $membres): ?>
    <section class="bloc danger">
        <h2>Réinitialiser l'XP</h2>
        <p>Remet tous les membres du serveur au niveau 0. C'est irréversible.</p>
        <form method="post" class="xp">
            <?= champ_csrf() ?>
            <input type="hidden" name="action" value="reset">
            <label for="confirmation">Tape RESET pour confirmer</label>
            <input id="confirmation" name="confirmation" autocomplete="off" required pattern="RESET">
            <button class="bouton rouge">Réinitialiser l'XP</button>
        </form>
    </section>
    <?php endif ?>
    <?php }, $s, 'xp');
}

function vue_annonces(array $s, array $droits, array $annonces): void
{
    $salons = salons($s['guild_id']);
    $saisie = $_SESSION['saisie'] ?? [];
    unset($_SESSION['saisie']);
    page('Annonces', function () use ($s, $droits, $annonces, $salons, $saisie) { ?>
    <form method="post" class="bloc">
        <?= champ_csrf() ?>
        <h2>Nouvelle annonce</h2>
        <label for="channel_id">Salon</label>
        <?php menu('channel_id', $salons, $saisie['channel_id'] ?? null, '# ') ?>
        <label for="title">Titre</label>
        <input id="title" name="title" maxlength="200" required value="<?= h($saisie['title'] ?? '') ?>">
        <label for="content">Message</label>
        <textarea id="content" name="content" rows="7" maxlength="4000" required><?= h($saisie['content'] ?? '') ?></textarea>
        <?php if ($droits['everyone']): ?>
        <label class="case"><input type="checkbox" name="mention_everyone" value="1"> Mentionner @everyone</label>
        <?php endif ?>
        <button class="bouton">Publier l'annonce</button>
    </form>
    <h2>Dernières annonces</h2>
    <?php if (!$annonces): ?><p>Aucune annonce envoyée depuis le site.</p><?php endif ?>
    <?php $etats = ['pending' => 'En attente du bot', 'sending' => 'Envoi en cours', 'sent' => 'Publiée', 'failed' => 'Échec']; ?>
    <ul class="annonces">
        <?php foreach ($annonces as $a): ?>
        <li>
            <strong><?= h($a['title']) ?></strong> <span class="etat <?= h($a['status']) ?>"><?= $etats[$a['status']] ?></span>
            <small># <?= h($salons[$a['channel_id']] ?? 'salon supprimé') ?>, par <?= h($a['author_name']) ?>, le <?= date('d/m/Y à H:i', (int) $a['ts']) ?></small>
            <?php if ($a['error']): ?><small class="alerte"><?= h($a['error']) ?></small><?php endif ?>
        </li>
        <?php endforeach ?>
    </ul>
    <?php }, $s, 'annonces');
}

function vue_erreur(string $message): void
{
    page('Erreur', function () use ($message) { ?>
    <h1>Ça n'a pas marché</h1>
    <p><?= h($message) ?></p>
    <p><a href="<?= h(url()) ?>">Retour à l'accueil</a></p>
    <?php });
}
