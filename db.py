import sqlite3
from pathlib import Path
from typing import Any, Optional

PROJ_DIR: Path = Path(__file__).resolve().parent
DB_PATH: Path = PROJ_DIR / "data" / "imstat.db"

SCHEMA: str = """
CREATE TABLE IF NOT EXISTS players (
    player_id     INTEGER PRIMARY KEY,
    first_name    TEXT NOT NULL,
    last_name     TEXT,                                 -- optional, NULL = not given
    height        INTEGER,
    grade         TEXT,
    position      TEXT                                  -- what they usually play, NULL = not set
                  CHECK (position IN ('PG', 'SG', 'SF', 'PF', 'C'))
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
    jersey_num    TEXT,                                 -- random each game, TEXT so 00 and 0 stay different
    is_starter    INTEGER NOT NULL DEFAULT 0
                  CHECK (is_starter IN (0, 1)),         -- NEW: SQLite has no real bool
    position      TEXT
                  CHECK (position IN ('PG', 'SG', 'SF', 'PF', 'C')),    -- position for this game, does NOT mean they started, see is_starter
    points        INTEGER NOT NULL DEFAULT 0,
    rebounds      INTEGER NOT NULL DEFAULT 0,
    assists       INTEGER NOT NULL DEFAULT 0,
    steals        INTEGER NOT NULL DEFAULT 0,
    blocks        INTEGER NOT NULL DEFAULT 0,
    turnovers     INTEGER NOT NULL DEFAULT 0,
    fouls         INTEGER NOT NULL DEFAULT 0,
    minutes       INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (game_id, player_id)                    -- one row per player per game
    -- the shooting columns are in SHOOTING_COLUMNS, add_shooting_columns() adds them
);
"""

# m = made, a = attempted. SQLite works out the GENERATED ones itself, so they can't be written to.
# Percentages are like 45.5, or NULL with no attempts.
SHOOTING_COLUMNS: dict[str, str] = {
    "fg2m": "INTEGER NOT NULL DEFAULT 0",
    "fg2a": "INTEGER NOT NULL DEFAULT 0",
    "fg3m": "INTEGER NOT NULL DEFAULT 0",
    "fg3a": "INTEGER NOT NULL DEFAULT 0",
    "ftm": "INTEGER NOT NULL DEFAULT 0",
    "fta": "INTEGER NOT NULL DEFAULT 0",
    "fgm": "INTEGER GENERATED ALWAYS AS (fg2m + fg3m) VIRTUAL",
    "fga": "INTEGER GENERATED ALWAYS AS (fg2a + fg3a) VIRTUAL",
    "fg_pct": "REAL GENERATED ALWAYS AS (ROUND(100.0 * (fg2m + fg3m) / (fg2a + fg3a), 1)) VIRTUAL",
    "fg3_pct": "REAL GENERATED ALWAYS AS (ROUND(100.0 * fg3m / fg3a, 1)) VIRTUAL",
    "ft_pct": "REAL GENERATED ALWAYS AS (ROUND(100.0 * ftm / fta, 1)) VIRTUAL"
}

def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(exist_ok=True)
    conn: sqlite3.Connection = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row            # rows act like dicts: row["name"]
    conn.execute("PRAGMA foreign_keys = ON")  # SQLite has these OFF by default
    return conn

def init_db() -> None:
    conn: sqlite3.Connection = get_connection()
    with conn:                                # commits on success, rolls back on error
        conn.executescript(SCHEMA)
        add_position_column(conn, "players")
        add_position_column(conn, "player_stats")
        make_jersey_text(conn)
        split_player_names(conn)
        add_shooting_columns(conn)

    conn.close()

def add_position_column(conn: sqlite3.Connection, table: str) -> None:
    """Databases made before position existed need it added, CREATE TABLE IF NOT EXISTS won't do it."""
    columns: set[str] = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
    if "position" not in columns:
        conn.execute(
            f"""
            ALTER TABLE {table} ADD COLUMN position TEXT
            CHECK (position IN ('PG', 'SG', 'SF', 'PF', 'C'))
            """
        )

def make_jersey_text(conn: sqlite3.Connection) -> None:
    """Databases made when jersey_num was an INTEGER need it changed to TEXT, SQLite can't do it in place."""
    types: dict[str, str] = {row["name"]: row["type"] for row in conn.execute("PRAGMA table_info(player_stats)")}
    if types["jersey_num"] == "INTEGER":
        conn.execute("BEGIN")    # all four steps or none
        conn.execute("ALTER TABLE player_stats ADD COLUMN jersey_text TEXT")
        conn.execute("UPDATE player_stats SET jersey_text = CAST(jersey_num AS TEXT)")
        conn.execute("ALTER TABLE player_stats DROP COLUMN jersey_num")
        conn.execute("ALTER TABLE player_stats RENAME COLUMN jersey_text TO jersey_num")

def add_shooting_columns(conn: sqlite3.Connection) -> None:
    """Add any shooting columns player_stats doesn't have yet, for both new and old databases."""
    # table_xinfo because table_info leaves out GENERATED columns
    columns: set[str] = {row["name"] for row in conn.execute("PRAGMA table_xinfo(player_stats)")}
    for name, definition in SHOOTING_COLUMNS.items():
        if name not in columns:
            conn.execute(f"ALTER TABLE player_stats ADD COLUMN {name} {definition}")

def split_player_names(conn: sqlite3.Connection) -> None:
    """Databases made when players had one name column need it split, everything after the first space is the last name."""
    columns: set[str] = {row["name"] for row in conn.execute("PRAGMA table_info(players)")}
    if "name" in columns:
        if not conn.in_transaction:    # make_jersey_text() may have already begun one
            conn.execute("BEGIN")      # all steps or none
        conn.execute("ALTER TABLE players RENAME COLUMN name TO first_name")
        conn.execute("ALTER TABLE players ADD COLUMN last_name TEXT")
        for row in conn.execute("SELECT player_id, first_name FROM players").fetchall():
            first_name, _, last_name = row["first_name"].strip().partition(" ")
            conn.execute(
                "UPDATE players SET first_name = ?, last_name = ? WHERE player_id = ?",
                (first_name, clean_last_name(last_name), row["player_id"])
            )

def clean_last_name(last_name: Optional[str]) -> Optional[str]:
    """A blank last name is saved as NULL."""
    return (last_name or "").strip() or None

def create_game(
    date: str,
    opponent_name: str,
    season: Optional[str] = "Winter 2027",
    game_type: str = "regular"
) -> int:
    conn: sqlite3.Connection = get_connection()
    with conn:
        cur: sqlite3.Cursor = conn.execute(
            "INSERT INTO games (date, season, opponent_name, game_type) VALUES (?, ?, ?, ?)",
            (date, season, opponent_name, game_type),
        )

    conn.close()
    return cur.lastrowid                      # the auto-assigned game_id

def delete_game(game_id: int) -> bool:
    """Deletes the game and any player_stats rows that belong to it."""
    conn: sqlite3.Connection = get_connection()
    with conn:
        cur: sqlite3.Cursor = conn.execute("DELETE FROM games WHERE game_id = ?", (game_id,))

    conn.close()
    return cur.rowcount == 1

def finish_game(game_id: int, our_score: int, opp_score: int) -> bool:
    conn: sqlite3.Connection = get_connection()
    with conn:
        cur: sqlite3.Cursor = conn.execute(
            """
            UPDATE games SET status = 'final', our_score = ?, opp_score = ? WHERE games.game_id = ?
            """, (our_score, opp_score, game_id)
        )

    conn.close()
    return cur.rowcount == 1 # true if found game and updated, 0 if no game was found, TODO add handler

def add_player(first_name: str, last_name: Optional[str], height: int, grade: str, position: str) -> int:
    conn: sqlite3.Connection = get_connection()
    with conn:
        cur: sqlite3.Cursor = conn.execute(
            "INSERT INTO players (first_name, last_name, height, grade, position) VALUES (?, ?, ?, ?, ?)",
            [first_name.strip(), clean_last_name(last_name), height, grade.strip(), position]
        )

    conn.close()
    return cur.lastrowid

def get_roster() -> list[dict[str, Any]]:
    conn: sqlite3.Connection = get_connection()
    with conn:
        cur: sqlite3.Cursor = conn.execute(
            """
            SELECT player_id, first_name, last_name, height, grade, position
            FROM players
            ORDER BY first_name COLLATE NOCASE, last_name COLLATE NOCASE
            """
        )

    rows: list[sqlite3.Row] = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def add_player_to_game(
    game_id: int,
    player_id: int,
    jersey_num: Optional[str],
    is_starter: bool,
    position: Optional[str] = None,
) -> int:
    """position doesn't say whether they started, bench players can have one too. That's what is_starter is for."""
    conn: sqlite3.Connection = get_connection()
    with conn:
        cur: sqlite3.Cursor = conn.execute(
            """
            INSERT INTO player_stats (game_id, player_id, jersey_num, is_starter, position)
            VALUES (?, ?, ?, ?, ?)
            """,
            (game_id, player_id, jersey_num, is_starter, position)
        )

    conn.close()
    return cur.lastrowid

def update_scores(game_id: int, opp_score: int, our_score: int) -> bool:
    conn: sqlite3.Connection = get_connection()
    try:
        with conn:
            cur: sqlite3.Cursor = conn.execute(
                "UPDATE games SET opp_score = ?, our_score = ? WHERE game_id = ?",
                (opp_score, our_score, game_id)
            )
    finally: 
        conn.close()
    return cur.rowcount == 1

def add_players_to_game(game_id: int, players: list[tuple[int, str, bool, Optional[str]]]) -> None:
    """Save everyone at once, if one fails then none are saved. Each player is (player_id, jersey_num, is_starter, position)."""
    conn: sqlite3.Connection = get_connection()
    try:
        with conn:
            conn.executemany(
                """
                INSERT INTO player_stats (game_id, player_id, jersey_num, is_starter, position)
                VALUES (?, ?, ?, ?, ?)
                """,
                [(game_id, *player) for player in players]
            )
    finally:
        conn.close()
        
def get_game_players(game_id: int) -> list[dict[str, Any]]:
    conn: sqlite3.Connection = get_connection()
    with conn:
        cur: sqlite3.Cursor = conn.execute(
            """
            SELECT p.player_id, p.first_name, p.last_name, ps.jersey_num, ps.is_starter, ps.position
            FROM players AS p JOIN player_stats AS ps ON p.player_id = ps.player_id
            WHERE ps.game_id = ?
            ORDER BY ps.is_starter DESC, p.first_name COLLATE NOCASE, p.last_name COLLATE NOCASE 
            """, [game_id] # starters come first (4 or 5 of them), TODO mark that in UI
        )

    rows: list[sqlite3.Row] = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

VALID_STATS: set[str] = {"points", "rebounds", "assists", "steals", "blocks", "turnovers", "fouls", "minutes",
                         "fg2m", "fg2a", "fg3m", "fg3a", "ftm", "fta"}

def record_stat(game_id: int, player_id: int, stats: dict[str, int]) -> bool:
    conn: sqlite3.Connection = get_connection()
    try: 
        with conn:
            for stat, amount in stats.items():
                if stat not in VALID_STATS:
                    raise ValueError(f"unknown stat: {stat}")
                cur: sqlite3.Cursor = conn.execute(
                    f"UPDATE player_stats SET {stat} = MAX({stat} + ?, 0) WHERE game_id = ? AND player_id = ?",
                    (amount, game_id, player_id)
                )

    finally: 
        conn.close()
    return cur.rowcount == 1

def get_box_score(game_id: int) -> list[dict[str, Any]]:
    conn: sqlite3.Connection = get_connection()
    with conn:
        cur: sqlite3.Cursor = conn.execute(
            """
            SELECT p.player_id, p.first_name, p.last_name, ps.jersey_num, ps.points, ps.rebounds, ps.assists, ps.steals, ps.blocks, ps.turnovers, ps.fouls, ps.minutes,
                   ps.fgm, ps.fga, ps.fg_pct, ps.fg2m, ps.fg2a, ps.fg3m, ps.fg3a, ps.fg3_pct, ps.ftm, ps.fta, ps.ft_pct
            FROM players AS p JOIN player_stats AS ps ON p.player_id = ps.player_id
            WHERE ps.game_id = ?
            ORDER BY p.first_name COLLATE NOCASE, p.last_name COLLATE NOCASE
            """, [game_id]
        )

    rows: list[sqlite3.Row] = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_games() -> list[dict[str, Any]]:
    conn: sqlite3.Connection = get_connection()
    with conn:
        cur: sqlite3.Cursor = conn.execute(
            """
            SELECT game_id, date, season, opponent_name, our_score, opp_score
            FROM games
            WHERE status = 'final'
            ORDER BY date DESC, game_id DESC
            """
        )

    rows: list[sqlite3.Row] = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def remove_player_from_game(game_id: int, player_id: int) -> bool:
    conn: sqlite3.Connection = get_connection()
    with conn:
        cur: sqlite3.Cursor = conn.execute(
            "DELETE FROM player_stats WHERE game_id = ? AND player_id = ?",
            (game_id, player_id)
        )

    conn.close()
    return cur.rowcount == 1

def remove_player_from_roster(player_id: int) -> bool:
    conn: sqlite3.Connection = get_connection()
    with conn:
        cur: sqlite3.Cursor = conn.execute(
            "DELETE FROM players WHERE player_id = ?",
            [player_id]
        )

    conn.close()
    return cur.rowcount == 1

def rename_player(player_id: int, first_name: str, last_name: Optional[str] = None) -> bool:
    """Fix a player's name everywhere (typo, nickname, etc.)."""
    conn: sqlite3.Connection = get_connection()
    with conn:
        cur: sqlite3.Cursor = conn.execute(
            "UPDATE players SET first_name = ?, last_name = ? WHERE player_id = ?",
            (first_name.strip(), clean_last_name(last_name), player_id)
        )

    conn.close()
    return cur.rowcount == 1    # False if no player has that id


def reassign_player_in_game(game_id: int, old_player_id: int, new_player_id: int) -> bool:
    """Move one game's stat line from the wrong player to the right one."""
    conn: sqlite3.Connection = get_connection()
    try:
        with conn:
            cur: sqlite3.Cursor = conn.execute(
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

def get_game(game_id: int) -> Optional[dict[str, Any]]:
    conn: sqlite3.Connection = get_connection()
    with conn:
        cur: sqlite3.Cursor = conn.execute(
            """ 
            SELECT game_id, date, season, opponent_name, game_type, status, our_score, opp_score
            FROM games
            WHERE game_id = ?
            """, (game_id,)
        )

    row: Optional[sqlite3.Row] = cur.fetchone()
    conn.close()
    return dict(row) if row else None
    
    