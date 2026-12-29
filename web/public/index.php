<?php
declare(strict_types=1);

$src = dirname(__DIR__) . '/src';
require "$src/app.php";
require "$src/actions.php";
require "$src/vues.php";

date_default_timezone_set('Europe/Paris');
ini_set('display_errors', '0');

function connexion(): never
{
    if (config('DISCORD_CLIENT_SECRET') === '') {
        throw new ErreurSite('DISCORD_CLIENT_SECRET est vide dans le fichier .env.', 500);
    }
    $_SESSION['oauth_state'] = bin2hex(random_bytes(16));
    rediriger('https://discord.com/oauth2/authorize?' . http_build_query([
        'client_id' => config('DISCORD_CLIENT_ID'),
        'response_type' => 'code',
        'redirect_uri' => config('SITE_URL') . '/callback.php',
        'scope' => 'identify guilds guilds.members.read',
        'state' => $_SESSION['oauth_state'],
    ]));
}

function retour_discord(): never
{
    $attendu = $_SESSION['oauth_state'] ?? '';
    unset($_SESSION['oauth_state']);
    $state = $_GET['state'] ?? '';
    $code = $_GET['code'] ?? '';
    if ($attendu === '' || !is_string($state) || !hash_equals($attendu, $state)) {
        throw new ErreurSite('Connexion expirée ou invalide. Recommence depuis l\'accueil.', 403);
    }
    if (!is_string($code) || $code === '') {
        throw new ErreurSite('Connexion annulée.');
    }
    [$statut, $jeton] = discord('/oauth2/token', null, [
        'client_id' => config('DISCORD_CLIENT_ID'),
        'client_secret' => config('DISCORD_CLIENT_SECRET'),
        'grant_type' => 'authorization_code',
        'code' => $code,
        'redirect_uri' => config('SITE_URL') . '/callback.php',
    ]);
    if ($statut !== 200) {
        error_log("OAuth Discord : HTTP $statut " . ($jeton['error'] ?? ''));
        throw new ErreurSite('Discord a refusé la connexion. Vérifie DISCORD_CLIENT_SECRET dans .env.', 502);
    }
    [$statut, $moi] = discord('/users/@me', $jeton['access_token']);
    if ($statut !== 200) {
        throw new ErreurSite('Impossible de lire ton profil Discord.', 502);
    }
    session_regenerate_id(true);
    $_SESSION['csrf'] = bin2hex(random_bytes(32));
    $_SESSION['jeton'] = $jeton['access_token'];
    unset($_SESSION['mes_roles']);
    $_SESSION['user'] = ['id' => $moi['id'], 'nom' => $moi['global_name'] ?? $moi['username']];
    charger_serveurs();
    rediriger(url());
}

function traiter(): void
{
    $page = is_string($_GET['page'] ?? '') ? ($_GET['page'] ?? '') : '';
    $post = $_SERVER['REQUEST_METHOD'] === 'POST';

    if (defined('RETOUR_DISCORD')) {
        retour_discord();
    }
    if ($page === 'connexion') {
        connexion();
    }
    if (!isset($_SESSION['user'])) {
        vue_accueil();
        return;
    }
    if ($post) {
        verifier_csrf();
    }
    if ($page === 'deconnexion' && $post) {
        $_SESSION = [];
        session_regenerate_id(true);
        rediriger(url());
    }
    if ($page === '') {
        $ids = array_keys(mes_droits());
        $serveurs = $ids ? requete(
            'SELECT guild_id, name, icon FROM guilds WHERE present = 1 AND guild_id IN (' . implode(',', array_fill(0, count($ids), '?')) . ') ORDER BY name',
            $ids
        )->fetchAll() : [];
        vue_serveurs($serveurs);
        return;
    }
    if (!in_array($page, ['config', 'xp', 'annonces'], true)) {
        throw new ErreurSite('Cette page n\'existe pas.', 404);
    }

    [$serveur, $droits] = serveur_autorise();
    $id = $serveur['guild_id'];
    $numero = max(1, min(100000, (int) (is_string($_GET['p'] ?? '') ? ($_GET['p'] ?? 1) : 1)));

    if ($post) {
        try {
            match ($page) {
                'config' => enregistrer_config($serveur, $droits),
                'xp' => champ('action') === 'reset' ? reinitialiser_xp($serveur, $droits) : modifier_xp($serveur),
                'annonces' => creer_annonce($serveur, $droits),
            };
        } catch (ErreurSite $e) {
            flash($e->getMessage(), 'erreur');
            if ($page === 'annonces') { // Ne pas perdre le texte déjà écrit
                $_SESSION['saisie'] = ['channel_id' => champ('channel_id'), 'title' => champ('title'), 'content' => champ('content')];
            }
        }
        rediriger(url($page, ['serveur' => $id] + ($page === 'xp' ? ['p' => $numero] : [])));
    }

    switch ($page) {
        case 'config':
            vue_config($serveur, peut_choisir_roles($serveur, $droits));
            break;
        case 'xp':
            $membres = requete('SELECT * FROM xp WHERE guild_id = ? ORDER BY level DESC, xp DESC, user_id LIMIT 51 OFFSET ' . ($numero - 1) * 50, [$id])->fetchAll();
            vue_xp($serveur, $droits, array_slice($membres, 0, 50), $numero, count($membres) > 50);
            break;
        case 'annonces':
            vue_annonces($serveur, $droits, requete('SELECT *, UNIX_TIMESTAMP(created_at) AS ts FROM announcements WHERE guild_id = ? ORDER BY id DESC LIMIT 20', [$id])->fetchAll());
            break;
    }
}

ob_start();
try {
    demarrer();
    traiter();
} catch (ErreurSite $e) {
    ob_clean();
    http_response_code($e->statut);
    vue_erreur($e->getMessage());
} catch (Throwable $e) {
    error_log((string) $e);
    ob_clean();
    http_response_code(500);
    vue_erreur($e instanceof PDOException ? 'La base de données est inaccessible. Vérifie que WAMP est démarré.' : 'Erreur interne du site.');
}
