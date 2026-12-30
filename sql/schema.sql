-- Base partagée entre le bot (Python) et l'interface web (PHP)
CREATE TABLE IF NOT EXISTS guilds (
  guild_id BIGINT UNSIGNED PRIMARY KEY,
  name VARCHAR(100) NOT NULL DEFAULT '',
  icon VARCHAR(255) NULL,
  owner_id BIGINT UNSIGNED NULL,
  present TINYINT(1) NOT NULL DEFAULT 1,
  welcome_channel_id BIGINT UNSIGNED NULL,
  log_channel_id BIGINT UNSIGNED NULL,
  xp_log_channel_id BIGINT UNSIGNED NULL,
  game_channel_id BIGINT UNSIGNED NULL,
  game_enabled TINYINT(1) NOT NULL DEFAULT 0,
  chat_channel_id BIGINT UNSIGNED NULL,
  chat_minutes SMALLINT UNSIGNED NOT NULL DEFAULT 60,
  fondateur_id BIGINT UNSIGNED NULL,
  admin_id BIGINT UNSIGNED NULL,
  modo_id BIGINT UNSIGNED NULL,
  membreplus_id BIGINT UNSIGNED NULL,
  membre_id BIGINT UNSIGNED NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS guild_channels (
  guild_id BIGINT UNSIGNED NOT NULL,
  channel_id BIGINT UNSIGNED NOT NULL,
  name VARCHAR(100) NOT NULL,
  position INT NOT NULL DEFAULT 0,
  PRIMARY KEY (guild_id, channel_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS guild_roles (
  guild_id BIGINT UNSIGNED NOT NULL,
  role_id BIGINT UNSIGNED NOT NULL,
  name VARCHAR(100) NOT NULL,
  position INT NOT NULL DEFAULT 0,
  PRIMARY KEY (guild_id, role_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS xp (
  guild_id BIGINT UNSIGNED NOT NULL,
  user_id BIGINT UNSIGNED NOT NULL,
  username VARCHAR(100) NULL,
  avatar VARCHAR(255) NULL,
  xp BIGINT UNSIGNED NOT NULL DEFAULT 0,
  level INT UNSIGNED NOT NULL DEFAULT 0,
  PRIMARY KEY (guild_id, user_id),
  KEY classement (guild_id, level, xp)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS announcements (
  id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  guild_id BIGINT UNSIGNED NOT NULL,
  channel_id BIGINT UNSIGNED NOT NULL,
  author_id BIGINT UNSIGNED NOT NULL,
  author_name VARCHAR(100) NOT NULL,
  title VARCHAR(256) NOT NULL,
  content TEXT NOT NULL,
  mention_everyone TINYINT(1) NOT NULL DEFAULT 0,
  status ENUM('pending','sending','sent','failed') NOT NULL DEFAULT 'pending',
  error VARCHAR(255) NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY file_attente (status, id),
  KEY historique (guild_id, id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Jeux gratuits déjà annoncés, pour ne pas les renvoyer toutes les 30 minutes
CREATE TABLE IF NOT EXISTS announced_games (
  guild_id BIGINT UNSIGNED NOT NULL,
  game_key VARCHAR(191) NOT NULL,
  announced_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (guild_id, game_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
