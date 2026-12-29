from typing import Optional

class Player():
    def __init__(
        self,
        player_id: int,
        first_name: str,
        height: int,
        grade: str,
        position: Optional[str] = None,
        last_name: Optional[str] = None
    ) -> None:
        self.player_id: int = player_id
        self.first_name: str = first_name
        self.last_name: Optional[str] = last_name  # None = not given
        self.height: int = height                  # inches
        self.grade: str = grade
        self.position: Optional[str] = position    # what they usually play, None = not set. NOT the slot they start in
        self.jersey: str = ""                      # tonight's number, isn't saved with the player
        self.is_starter: bool = False
        self.stats: dict[str, int] = {"points": 0, 
                                      "rebounds": 0, 
                                      "assists": 0, 
                                      "steals": 0, 
                                      "blocks": 0, 
                                      "turnovers":0,
                                      "fouls": 0, 
                                      "minutes": 0,
                                      "fg2m": 0, 
                                      "fg2a": 0, 
                                      "fg3m": 0, 
                                      "fg3a": 0, 
                                      "ftm": 0, 
                                      "fta": 0}

    @property
    def full_name(self) -> str:
        """First and last name, or just the first if they have no last name."""
        return f"{self.first_name} {self.last_name}" if self.last_name else self.first_name

    @property
    def short_name(self) -> str:
        """First initial and last name like S.Curry, or just the first name if they have no last name."""
        return f"{self.first_name[0]}.{self.last_name}" if self.last_name else self.first_name

