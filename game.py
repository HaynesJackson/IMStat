from typing import Optional
import time

from player import Player

POSITIONS: list[str] = ["PG", "SG", "SF", "PF", "C"]   # order they show up on the setup page
MIN_STARTERS: int = 4    # IM rules let a team start one short, 4v5

class Game():
    def __init__(
        self,
        date: str,
        game_id: int,
        opponent_name: str,
        season: str,
        game_type: str
    ) -> None:
        self.game_date: str = date
        self.game_id: int = game_id
        self.opponent_name: str = opponent_name
        self.season: str = season
        self.game_type: str = game_type
        self.playing: list[Player] = []    # everyone playing tonight, starters and bench
        self.starters: dict[str, Optional[Player]] = {pos: None for pos in POSITIONS}   # slot -> player, None = empty
        self.on_court: dict[str, Optional[Player]] = {pos: None for pos in POSITIONS}   # same as starters, but changes with subs
        self.actions: list[tuple[Optional[Player], str | int]] = []    # every action recorded so far, newest last, for undo. (None, points) = opponent scored
        self.started: bool = False         # True once the players are saved and the game has begun
        self.clock_running = False
        self.clock_started_at = 0.0
        self.clock_banked = 0.0
        self.our_score = 0
        self.opp_score = 0

    @property
    def bench(self) -> list[Player]:
        """Everyone playing tonight who isn't in a starting slot."""
        return [player for player in self.playing if self.get_slot(player) is None]

    @property
    def subs(self) -> list[Player]:
        """Everyone playing tonight who isn't on the court right now. bench is for setup, it only looks at starters."""
        return [player for player in self.playing if player not in self.on_court.values()]

    @property
    def starter_count(self) -> int:
        """How many starting slots are filled."""
        return sum(player is not None for player in self.starters.values())

    @property
    def can_start(self) -> bool:
        """True with a full five, or with the four that IM rules allow."""
        return self.starter_count >= MIN_STARTERS

    def get_player(self, player_id: int) -> Optional[Player]:
        """The player with this id, or None if they aren't playing tonight."""
        for player in self.playing:
            if player.player_id == player_id:
                return player

        return None

    def add_player(self, player: Player) -> None:
        if self.get_player(player.player_id) is None:
            self.playing.append(player)

    def remove_player(self, player: Player) -> None:
        """Take a player out of tonight's game. Does nothing if they aren't playing."""
        if player in self.playing:
            self.remove_starter(player)
            self.playing.remove(player)
            player.jersey = ""

    def get_slot(self, player: Player) -> Optional[str]:
        """The slot this player is starting in, or None if they're not a starter.

        Can be different from player.position, anyone can start in any slot.
        """
        for slot, starter in self.starters.items():
            if starter is player:
                return slot

        return None

    def place_starter(self, slot: str, player: Player) -> None:
        """Put a player in a slot. If someone was already there, the two swap places."""
        if slot not in self.starters:
            raise ValueError(f"unknown slot: {slot}")

        if player not in self.playing:
            raise ValueError(f"{player.full_name} isn't playing tonight")

        old_slot: Optional[str] = self.get_slot(player)
        displaced: Optional[Player] = self.starters[slot]

        self.starters[slot] = player
        if old_slot is not None and old_slot != slot:
            self.starters[old_slot] = displaced
        # otherwise the player came from the bench, so the displaced player is now on it

    def remove_starter(self, player: Player) -> None:
        """Empty this player's slot. Does nothing if they're not a starter."""
        slot: Optional[str] = self.get_slot(player)
        if slot is not None:
            self.starters[slot] = None
            
    def start(self) -> None:
        """Begin the game with the starters on the court."""
        self.on_court = dict(self.starters)    # a copy, so subs don't change who started
        self.started = True

    def sub_in(self, slot: str, player: Player) -> None:
        """Put a player from the bench in this slot on the court. Whoever was there goes to the bench."""
        if slot not in self.on_court:
            raise ValueError(f"unknown slot: {slot}")

        if player not in self.subs:
            raise ValueError(f"{player.full_name} isn't on the bench")

        self.on_court[slot] = player

    def elapsed(self) -> float:
        """Retrieves the time counted since the clock has begun"""
        if self.clock_running:
            return self.clock_banked + (time.monotonic() - self.clock_started_at)
        return self.clock_banked
    
    def start_clock(self) -> None:
        if self.clock_running:
            return
        self.clock_started_at = time.monotonic()
        self.clock_running = True
        
    def stop_clock(self) -> None:
        if not self.clock_running:
            return
        self.clock_banked += time.monotonic() - self.clock_started_at
        self.clock_running = False