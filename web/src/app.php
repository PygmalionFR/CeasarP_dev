<?php
declare(strict_types=1);

/* Socle du site : configuration, base de données, session, sécurité et API Discord. */

const PERM_ADMIN = 0x8;
const PERM_MANAGE_GUILD = 0x20;
const PERM_MENTION_EVERYONE = 0x20000;
const DISCORD_API = 'https://discord.com/api/v10';

const SALONS = [
    'welcome_channel_id' => ['Messages de bienvenue', 'Un message y est envoyé à chaque nouveau membre.'],
    'log_channel_id'     => ['Logs de modération', 'Bans, débans, clear et purge.'],
    'xp_log_channel_id'  => ['Passages de niveau', "Les cartes d'XP y sont publiées."],
    'game_channel_id'    => ['Jeux gratuits', 'Les jeux offerts du moment.'],
    'chat_channel_id'    => ['Relance de discussion', 'Le bot y lance une question, un sondage ou un défi quand plus personne ne parle.'],
];
const ROLES = [
    'fondateur_id' => 'Fondateur', 'admin_id' => 'Admin', 'modo_id' => 'Modérateur',
    'membreplus_id' => 'Membre+', 'membre_id' => 'Membre',
];

/** Erreur dont le message peut être montré au visiteur. */
class ErreurSite extends RuntimeException
{
    public function __construct(string $message, public readonly int $statut = 400)
    {
        parent::__construct($message);
    }
}

/** Lit une variable du fichier .env situé à la racine du projet. */
function config(string $cle): string
{
    static $env = null;
    if ($env === null) {
        $env = [];
        foreach (@file(dirname(__DIR__, 2) . '/.env', FILE_IGNORE_NEW_LINES) ?: [] as $ligne) {
            if (preg_match('/^\s*([A-Za-z_]\w*)\s*=\s*(.*?)\s*$/', $ligne, $m)) {
                $env[$m[1]] = trim($m[2], "\"'");
            }
        }
    }
    return $env[$cle] ?? '';
}

function db(): PDO
{
    static $pdo = null;
    return $pdo ??= new PDO(
        sprintf('mysql:host=%s;port=%s;dbname=%s;charset=utf8mb4', config('DB_HOST'), config('DB_PORT'), config('DB_NAME')),
        config('DB_USER'),
        config('DB_PASSWORD'),
        [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION, PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC, PDO::ATTR_EMULATE_PREPARES => false]
    );
}

function requete(string $sql, array $params = []): PDOStatement
{
    $r = db()->prepare($sql);
    $r->execute($params);
    return $r;
}

function h(mixed $texte): string
{
    return htmlspecialchars((string) $texte, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

function url(string $page = '', array $params = []): string
{
    $q = http_build_query(($page !== '' ? ['page' => $page] : []) + $params);
    return config('SITE_URL') . '/' . ($q !== '' ? "?$q" : '');
}

function rediriger(string $url): never
{
    header('Location: ' . $url, true, 303);
    exit;
}

function flash(string $message, string $type = 'ok'): void
{
    $_SESSION['flash'] = [$type, $message];
}

/** Champ texte d'un formulaire ; refuse les tableaux envoyés à la place d'un texte. */
function champ(string $nom): string
{
    $v = $_POST[$nom] ?? '';
    return is_string($v) ? trim($v) : '';
}

function demarrer(): void
{
    header("Content-Security-Policy: default-src 'none'; style-src 'self'; img-src 'self' https://cdn.discordapp.com; form-action 'self' https://discord.com; base-uri 'none'; frame-ancestors 'none'");
    header('X-Content-Type-Options: nosniff');
    header('Referrer-Policy: same-origin');
    header('Cache-Control: no-store');

    session_name('ceasarp');
    session_set_cookie_params([
        'path' => (parse_url(config('SITE_URL'), PHP_URL_PATH) ?: '') . '/',
        'secure' => str_starts_with(config('SITE_URL'), 'https://'),
        'httponly' => true,
        'samesite' => 'Lax',
    ]);
    ini_set('session.use_strict_mode', '1');
    session_start();
    $_SESSION['csrf'] ??= bin2hex(random_bytes(32));
}

function verifier_csrf(): void
{
    if (!hash_equals($_SESSION['csrf'], champ('csrf'))) {
        throw new ErreurSite('Formulaire expiré. Recharge la page et recommence.', 403);
    }
}

function champ_csrf(): string
{
    return '<input type="hidden" name="csrf" value="' . h($_SESSION['csrf']) . '">';
}

/** Appelle l'API Discord. Renvoie [statut HTTP, réponse décodée]. */
function discord(string $chemin, ?string $jeton = null, ?array $formulaire = null): array
{
    $c = curl_init(DISCORD_API . $chemin);
    curl_setopt_array($c, [
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT => 10,
        CURLOPT_USERAGENT => 'DiscordBot (http://localhost, 1.0)',
        CURLOPT_HTTPHEADER => $jeton ? ["Authorization: Bearer $jeton"] : [],
        // WAMP ne fournit pas de liste de certificats : utiliser celle de Windows
        CURLOPT_SSL_OPTIONS => CURLSSLOPT_NATIVE_CA,
    ]);
    if ($formulaire !== null) {
        curl_setopt($c, CURLOPT_POSTFIELDS, http_build_query($formulaire));
    }
    $corps = curl_exec($c);
    if ($corps === false) {
        error_log('API Discord : ' . curl_error($c));
        throw new ErreurSite('Discord est injoignable pour le moment.', 502);
    }
    return [curl_getinfo($c, CURLINFO_RESPONSE_CODE), json_decode($corps, true) ?? []];
}

/** Garde le nom et l'icône donnés par Discord, pour les afficher même si le bot est éteint. */
function noter_identite(array $s): void
{
    $icone = $s['icon'] ? "https://cdn.discordapp.com/icons/{$s['id']}/{$s['icon']}.png" : null;
    requete('UPDATE guilds SET name = ?, icon = ? WHERE guild_id = ?', [$s['name'], $icone, $s['id']]);
}

/** Recharge les serveurs de l'utilisateur et ses permissions depuis Discord. */
function charger_serveurs(): void
{
    [$statut, $serveurs] = discord('/users/@me/guilds', $_SESSION['jeton']);
    if ($statut === 401) {
        unset($_SESSION['user'], $_SESSION['jeton'], $_SESSION['serveurs']);
        flash('Ta session Discord a expiré, reconnecte-toi.', 'erreur');
        rediriger(url());
    }
    if ($statut !== 200) {
        throw new ErreurSite('Discord ne répond pas correctement. Réessaie dans une minute.', 502);
    }
    $_SESSION['serveurs'] = [];
    foreach ($serveurs as $s) {
        $perms = (int) $s['permissions'];
        $admin = $s['owner'] || ($perms & PERM_ADMIN);
        if ($admin || ($perms & PERM_MANAGE_GUILD)) {
            $_SESSION['serveurs'][$s['id']] = [
                'admin' => (bool) $admin,
                'everyone' => $admin || ($perms & PERM_MENTION_EVERYONE),
            ];
            noter_identite($s);
        }
    }
    $_SESSION['serveurs_maj'] = time();
}

/** Serveurs gérables par l'utilisateur. Les droits sont revérifiés toutes les 2 minutes. */
function mes_droits(): array
{
    if (time() - ($_SESSION['serveurs_maj'] ?? 0) > 120) {
        charger_serveurs();
    }
    return $_SESSION['serveurs'];
}

/** Serveur demandé, seulement si l'utilisateur a le droit de le gérer et que le bot y est. */
function serveur_autorise(): array
{
    $id = $_GET['serveur'] ?? '';
    $droits = is_string($id) ? (mes_droits()[$id] ?? null) : null;
    $serveur = $droits ? requete('SELECT * FROM guilds WHERE guild_id = ? AND present = 1', [$id])->fetch() : null;
    if (!$serveur) {
        throw new ErreurSite("Serveur introuvable, ou tu n'as pas la permission de le gérer.", 404);
    }
    return [$serveur, $droits];
}

/** Le choix des rôles donne accès aux commandes du bot : il est réservé aux administrateurs et au rôle Fondateur. */
function peut_choisir_roles(array $serveur, array $droits): bool
{
    if ($droits['admin']) {
        return true;
    }
    if (!$serveur['fondateur_id']) {
        return false;
    }
    $id = $serveur['guild_id'];
    if (time() - ($_SESSION['mes_roles'][$id]['maj'] ?? 0) > 120) {
        [$statut, $membre] = discord("/users/@me/guilds/$id/member", $_SESSION['jeton']);
        $_SESSION['mes_roles'][$id] = ['maj' => time(), 'roles' => $statut === 200 ? $membre['roles'] : []];
    }
    return in_array((string) $serveur['fondateur_id'], $_SESSION['mes_roles'][$id]['roles'], true);
}

function salons(int $serveur): array
{
    return requete('SELECT channel_id, name FROM guild_channels WHERE guild_id = ? ORDER BY position', [$serveur])->fetchAll(PDO::FETCH_KEY_PAIR);
}

function roles(int $serveur): array
{
    return requete('SELECT role_id, name FROM guild_roles WHERE guild_id = ? ORDER BY position DESC', [$serveur])->fetchAll(PDO::FETCH_KEY_PAIR);
}

/** Même formule que xp_for_next_level dans utils/db.py. */
function xp_requis(int $niveau): int
{
    return $niveau === 0 ? 1 : (int) (50 * 1.3 ** ($niveau - 1));
}
