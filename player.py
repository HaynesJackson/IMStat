from typing import Optional

class Player():
    def __init__(
        self,
        player_id: int,
        name: str,
        height: int,
        grade: str,
        position: Optional[str] = None
    ) -> None:
        self.player_id: int = player_id
        self.name: str = name
        self.height: int = height                  # inches
        self.grade: str = grade
        self.position: Optional[str] = position    # what they usually play, None = not set. NOT the slot they start in
        self.jersey: str = ""                      # tonight's number, isn't saved with the player
        self.is_starter: bool = False
