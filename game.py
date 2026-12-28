from typing import Optional

from player import Player

POSITIONS: list[str] = ["PG", "SG", "SF", "PF", "C"]   # order they show up on the setup page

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
        self.on_court: list[Player] = []
        self.started: bool = False         # True once the players are saved and the game has begun

    @property
    def bench(self) -> list[Player]:
        """Everyone playing tonight who isn't in a starting slot."""
        return [player for player in self.playing if self.get_slot(player) is None]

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
            raise ValueError(f"{player.name} isn't playing tonight")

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
