from player import Player

class Game():
    def __init__(self, date: str, game_id: int, opponent_name: str, season: str, game_type: str):
        self.game_date = date
        self.game_id = game_id
        self.opponent_name = opponent_name
        self.season = season
        self.game_type = game_type
        self.roster: list[Player] = [Player("test_player", 15, "FR"), Player("test_player", 15, "FR")]
        self.starting_five: list[Player] = []

    def get_roster_player(self, name):
        print()

    def add_roster_player(self, player: Player):
        self.roster[self.roster_len] = player


    def add_starting_five(self):
        print()