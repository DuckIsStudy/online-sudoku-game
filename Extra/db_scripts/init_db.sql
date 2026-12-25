CREATE DATABASE IF NOT EXISTS sudoku_db
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE sudoku_db;

CREATE TABLE IF NOT EXISTS rooms (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    room_code   CHAR(6) NOT NULL UNIQUE,
    status      VARCHAR(20) NOT NULL DEFAULT 'waiting',
    -- status: waiting, playing, finished, abandoned
    created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    closed_at   DATETIME NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS room_players (
    room_id    INT NOT NULL,
    slot       TINYINT NOT NULL,
    nickname   VARCHAR(30) NOT NULL,
    joined_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (room_id, slot),
    CONSTRAINT fk_rp_room FOREIGN KEY (room_id)
        REFERENCES rooms(id) ON DELETE CASCADE,
    CONSTRAINT chk_rp_slot CHECK (slot IN (1, 2))
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS matches (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    room_id       INT NOT NULL,
    puzzle        CHAR(81) NOT NULL,
    solution      CHAR(81) NOT NULL,
    time_limit_s  INT NOT NULL,
    started_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ended_at      DATETIME NULL,
    end_reason    VARCHAR(20) NULL,
    -- end_reason: completed, timeout, forfeit, disconnect, room_closed
    winner_slot   TINYINT NULL,
    CONSTRAINT fk_m_room FOREIGN KEY (room_id) REFERENCES rooms(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS match_players (
    match_id       INT NOT NULL,
    slot           TINYINT NOT NULL,
    nickname       VARCHAR(30) NOT NULL,
    correct_cells  INT NOT NULL DEFAULT 0,
    wrong_moves    INT NOT NULL DEFAULT 0,
    result         VARCHAR(10) NULL,
    -- result: win, lose, draw
    PRIMARY KEY (match_id, slot),
    CONSTRAINT fk_mp_match FOREIGN KEY (match_id)
        REFERENCES matches(id) ON DELETE CASCADE
) ENGINE=InnoDB;