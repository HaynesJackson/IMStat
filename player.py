from typing import Optional

class Player():
    def __init__(self, name: str, number: int, grade: Optional[str] = None):
        self.player_id = None
        self.name = name
        self.number = number
        self.grade = grade