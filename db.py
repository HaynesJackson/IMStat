import sqlite3
from pathlib import Path
from typing import Any, Optional

PROJ_DIR: Path = Path(__file__).resolve().parent
DB_PATH: Path = PROJ_DIR / "data" / "imstat.db"

SCHEMA: str = """
CREATE TABLE IF NOT EXISTS players (
    player_id     INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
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
);
"""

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

def add_player(name: str, height: int, grade: str, position: str) -> int:
    conn: sqlite3.Connection = get_connection()
    with conn:
        cur: sqlite3.Cursor = conn.execute(
            "INSERT INTO players (name, height, grade, position) VALUES (?, ?, ?, ?)",
            [name.strip(), height, grade.strip(), position]
        )

    conn.close()
    return cur.lastrowid

def get_roster() -> list[dict[str, Any]]:
    conn: sqlite3.Connection = get_connection()
    with conn:
        cur: sqlite3.Cursor = conn.execute(
            """
            SELECT player_id, name, height, grade, position
            FROM players
            ORDER BY name COLLATE NOCASE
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
            SELECT p.player_id, p.name, ps.jersey_num, ps.is_starter, ps.position
            FROM players AS p JOIN player_stats AS ps ON p.player_id = ps.player_id
            WHERE ps.game_id = ?
            ORDER BY ps.is_starter DESC, p.name COLLATE NOCASE 
            """, [game_id] # first 5 return are starters, TODO mark that in UI
        )

    rows: list[sqlite3.Row] = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]

VALID_STATS: set[str] = {"points", "rebounds", "assists", "steals", "blocks", "turnovers", "fouls", "minutes"}

def record_stat(game_id: int, player_id: int, stat: str, amount: int) -> bool:
    if stat not in VALID_STATS:
        raise ValueError(f"unknown stat: {stat}")
    
    conn: sqlite3.Connection = get_connection()
    with conn:
        cur: sqlite3.Cursor = conn.execute(
            f"UPDATE player_stats SET {stat} = MAX({stat} + ?, 0) WHERE game_id = ? AND player_id = ?",
            (amount, game_id, player_id)
        )

    conn.close()
    return cur.rowcount == 1

def get_box_score(game_id: int) -> list[dict[str, Any]]:
    conn: sqlite3.Connection = get_connection()
    with conn:
        cur: sqlite3.Cursor = conn.execute(
            """
            SELECT p.player_id, p.name, ps.jersey_num, ps.points, ps.rebounds, ps.assists, ps.steals, ps.blocks, ps.turnovers, ps.fouls, ps.minutes
            FROM players AS p JOIN player_stats AS ps ON p.player_id = ps.player_id
            WHERE ps.game_id = ?
            ORDER BY p.name COLLATE NOCASE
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

def rename_player(player_id: int, new_name: str) -> bool:
    """Fix a player's name everywhere (typo, nickname, etc.)."""
    conn: sqlite3.Connection = get_connection()
    with conn:
        cur: sqlite3.Cursor = conn.execute(
            "UPDATE players SET name = ? WHERE player_id = ?",
            (new_name.strip(), player_id)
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
    
    