import sqlite3
from pathlib import Path

PROJ_DIR = Path(__file__).resolve().parent
DB_PATH = PROJ_DIR / "data" / "imstat.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS players (
    player_id     INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    height        INTEGER,
    grade         TEXT
);

CREATE TABLE IF NOT EXISTS games (
    game_id       INTEGER PRIMARY KEY,
    date          TEXT NOT NULL,                        -- ISO 'YYYY-MM-DD'
    season        TEXT,                                 -- e.g. 'Winter 2027'
    opponent_name TEXT NOT NULL,                        -- CHANGED: was opponent
    game_type     TEXT NOT NULL DEFAULT 'regular'
                  CHECK (game_type IN ('regular', 'playoff')),          -- NEW: CHECK
    status        TEXT NOT NULL DEFAULT 'in_progress'
                  CHECK (status IN ('in_progress', 'final')),           -- NEW
    our_score     INTEGER NOT NULL DEFAULT 0,           -- CHANGED: was home_score
    opp_score     INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS player_stats (
    game_id       INTEGER NOT NULL REFERENCES games(game_id) ON DELETE CASCADE,
    player_id     INTEGER NOT NULL REFERENCES players(player_id),
    jersey_num        INTEGER,                              -- random each game
    is_starter    INTEGER NOT NULL DEFAULT 0
                  CHECK (is_starter IN (0, 1)),         -- NEW: SQLite has no real bool
    points        INTEGER NOT NULL DEFAULT 0,
    rebounds      INTEGER NOT NULL DEFAULT 0,
    assists       INTEGER NOT NULL DEFAULT 0,
    steals        INTEGER NOT NULL DEFAULT 0,
    blocks        INTEGER NOT NULL DEFAULT 0,
    turnovers     INTEGER NOT NULL DEFAULT 0,
    fouls         INTEGER NOT NULL DEFAULT 0,
    minutes       INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (game_id, player_id)                    -- one row per player per game
);
"""

def get_connection():
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row            # rows act like dicts: row["name"]
    conn.execute("PRAGMA foreign_keys = ON")  # SQLite has these OFF by default
    return conn

def init_db():
    conn = get_connection()
    with conn:                                # commits on success, rolls back on error
        conn.executescript(SCHEMA)
    conn.close()

def create_game(date, opponent_name, season="Winter 2027", game_type="regular"):
    conn = get_connection()
    with conn:
        cur = conn.execute(
            "INSERT INTO games (date, season, opponent_name, game_type) VALUES (?, ?, ?, ?)",
            (date, season, opponent_name, game_type),
        )
    conn.close()
    return cur.lastrowid                      # the auto-assigned game_id

def finish_game(game_id, our_score, opp_score):
    conn = get_connection()
    with conn:
        cur = conn.execute(
            """
            UPDATE games SET status = 'final', our_score = ?, opp_score = ? WHERE games.game_id = ?
            """, (our_score, opp_score, game_id)
        )
    conn.close()
    return cur.rowcount == 1 # true if found game and updated, 0 if no game was found, TODO add handler

def add_player(name, height, grade):
    conn = get_connection()
    with conn:
        cur = conn.execute(
            "INSERT INTO players (name, height, grade) VALUES (?, ?, ?)",
            [name.strip(), height, grade.strip()]
        )
    conn.close()
    return cur.lastrowid

def get_roster():
    conn = get_connection()
    with conn:
        cur = conn.execute(
            """
            SELECT player_id, name, height, grade
            FROM players
            ORDER BY name COLLATE NOCASE
            """
        )
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def add_player_to_game(game_id, player_id, jersey_num, starter):
    conn = get_connection()
    with conn:
        cur = conn.execute(
            "INSERT INTO player_stats (game_id, player_id, jersey_num, is_starter) VALUES (?, ?, ?, ?)",
            (game_id, player_id, jersey_num, starter)     
        )
    conn.close()
    return cur.lastrowid

def get_game_players(game_id):
    conn = get_connection()
    with conn:
        cur = conn.execute(
            """
            SELECT p.player_id, p.name, ps.jersey_num, ps.is_starter
            FROM players AS p JOIN player_stats AS ps ON p.player_id = ps.player_id
            WHERE ps.game_id = ?
            ORDER BY ps.is_starter DESC, p.name COLLATE NOCASE 
            """, [game_id] # first 5 return are starters, TODO mark that in UI
        )
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

VALID_STATS = {"points", "rebounds", "assists", "steals", "blocks", "turnovers", "fouls", "minutes"}

def record_stat(game_id, player_id, stat, amount):
    if stat not in VALID_STATS:
        raise ValueError(f"unknown stat: {stat}")
    
    conn = get_connection()
    with conn:
        cur = conn.execute(
            f"UPDATE player_stats SET {stat} = MAX({stat} + ?, 0) WHERE game_id = ? AND player_id = ?",
            (amount, game_id, player_id)
        )
    conn.close()
    return cur.rowcount == 1

def get_box_score(game_id):
    conn = get_connection()
    with conn:
        cur = conn.execute(
            """
            SELECT p.player_id, p.name, ps.jersey_num, ps.points, ps.rebounds, ps.assists, ps.steals, ps.blocks, ps.turnovers, ps.fouls, ps.minutes
            FROM players AS p JOIN player_stats AS ps ON p.player_id = ps.player_id
            WHERE ps.game_id = ?
            ORDER BY p.name COLLATE NOCASE
            """, [game_id]
        )
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_games():
    conn = get_connection()
    with conn:
        cur = conn.execute(
            """
            SELECT game_id, date, season, opponent_name, our_score, opp_score
            FROM games
            WHERE status = 'final'
            ORDER BY date DESC, game_id DESC
            """
        )
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def remove_player_from_game(game_id, player_id):
    conn = get_connection()
    with conn:
        cur = conn.execute(
            "DELETE FROM player_stats WHERE game_id = ? AND player_id = ?",
            (game_id, player_id)
        )
    conn.close()
    return cur.rowcount == 1

def remove_player_from_roster(player_id):
    conn = get_connection()
    with conn:
        cur = conn.execute(
            "DELETE FROM players WHERE player_id = ?",
            [player_id]
        )
    conn.close()
    return cur.rowcount == 1

def rename_player(player_id, new_name):
    """Fix a player's name everywhere (typo, nickname, etc.)."""
    conn = get_connection()
    with conn:
        cur = conn.execute(
            "UPDATE players SET name = ? WHERE player_id = ?",
            (new_name.strip(), player_id)
        )
    conn.close()
    return cur.rowcount == 1    # False if no player has that id


def reassign_player_in_game(game_id, old_player_id, new_player_id):
    """Move one game's stat line from the wrong player to the right one."""
    conn = get_connection()
    try:
        with conn:
            cur = conn.execute(
                """
                UPDATE player_stats
                SET player_id = ?
                WHERE game_id = ? AND player_id = ?
                """,
                (new_player_id, game_id, old_player_id)
            )
    except sqlite3.IntegrityError:
        # new player already has a row in this game, or new_player_id doesn't exist
        return False
    finally:
        conn.close()
    return cur.rowcount == 1    # False if old player wasn't in this game

def get_game(game_id):
    conn = get_connection()
    with conn:
        cur = conn.execute(
            """ 
            SELECT game_id, date, season, opponent_name, game_type, status, our_score, opp_score
            FROM games
            WHERE game_id = ?
            """, (game_id)
        )
    row = cur.fetchone()
    return dict(row) if row else None
    
    