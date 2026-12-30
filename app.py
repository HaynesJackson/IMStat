import customtkinter
import sqlite3
import sys
import os
from pathlib import Path
from PIL import Image, ImageOps
import cairosvg
import tkinter as tk
from typing import Optional

from pages.welcome import WelcomePage
from pages.game_setup import GameSetupPage
from pages.live_game import LiveGamePage
from game import Game, POSITIONS
from player import Player
import db

PROJ_DIR: Path = Path(__file__).resolve().parent 
ASSETS_DIR: Path = PROJ_DIR / "assets"
DEBUG_LIVE_GAME: bool = False    # TEMP: skip setup and open on the live game page with a fake starting five

class App(customtkinter.CTk):
    def __init__(self) -> None:
        super().__init__()
        db.init_db()
        
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self.title("IMStat")
        self.center_window(1100, 1450)
        self.set_taskbar_icon()    
        
        # fonts
        customtkinter.FontManager.load_font(str(ASSETS_DIR / "DSEG7Classic-Bold.ttf"))
        customtkinter.FontManager.load_font(str(ASSETS_DIR / "DSEG14Classic-Bold.ttf"))
        
        self.scoreboard_number_font = customtkinter.CTkFont(family="DSEG7 Classic", size=48)
        self.scoreboard_letter_font = customtkinter.CTkFont(family="DSEG14 Classic", size=40)
        self.title_font: customtkinter.CTkFont = customtkinter.CTkFont(
            size=26,
            weight="bold"
        )
        self.value_font: customtkinter.CTkFont = customtkinter.CTkFont(
            size=20,
            weight="bold",
            slant="italic"
        )
        self.auto_font: customtkinter.CTkFont = customtkinter.CTkFont(
            size=14,
            slant="italic"
        )
        self.error_font: customtkinter.CTkFont = customtkinter.CTkFont(size=14)
        self.player_name_font: customtkinter.CTkFont = customtkinter.CTkFont(
            size=22,
            weight="bold"
        )
        self.player_other_font: customtkinter.CTkFont = customtkinter.CTkFont(size=18)

        self.container: customtkinter.CTkFrame = customtkinter.CTkFrame(self)
        self.container.pack(fill="both", expand=True)
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)

        # game state
        self.closed: bool = False
        self.current_game: Optional[Game] = None
        self.last_game_id: int = 0 # change to store it in the DB, but for now start at 1

        self.pages: dict[str, WelcomePage | GameSetupPage | LiveGamePage] = {
            "welcomepage" : WelcomePage(self.container, self),
            "game_setup" : GameSetupPage(self.container, self),
            "live_game" : LiveGamePage(self.container, self)
        }

        self.current_page: Optional[customtkinter.CTkFrame] = None    # set by show_page()

        for page in self.pages.values():
            page.grid(row=0, column=0, sticky="nsew")

        if DEBUG_LIVE_GAME:
            self.start_debug_game()
        else:
            self.show_page("welcomepage")
            
    def record_stat(self, player: Player, stats: dict[str, int]) -> bool:
        if not self.current_game.game_id == -1: 
            try:
                if not db.record_stat(self.current_game.game_id, player_id=player.player_id, stats=stats):
                    return False        
            except sqlite3.Error as e:
                print(f"couldn't record stat: {e}")    
                return False
            
        for stat, amount in stats.items():
            player.stats[stat] += amount
        return True
    
    def start_debug_game(self) -> None:
        """TEMP: fake game with a full starting five. Nothing is saved to the database."""
        game: Game = Game(
            date="2027-01-01",
            game_id=-1,    # not a real row
            opponent_name="Debug Opponent",
            season="Winter 2027",
            game_type="regular"
        )
        names: list[tuple[str, str]] = [
            ("Steph", "Hurry"), ("Kobe", "Beef"), ("LeBrick", "James"), ("Tim", "Dunkin' Donuts"), ("Shaquille", "O'Meal")
        ]
        for i, (slot, (first_name, last_name)) in enumerate(zip(POSITIONS, names), start=1):
            player: Player = Player(
                player_id=-i,
                first_name=first_name,
                last_name=last_name,
                height=70 + 2 * i,
                grade="Junior",
                position=slot
            )
            player.jersey = str(i)
            player.is_starter = True
            game.add_player(player)
            game.place_starter(slot, player)

        game.start()
        self.current_game = game
        self.show_page("live_game")

    def set_taskbar_icon(self) -> None:
        png_path: str = os.path.join(ASSETS_DIR, "taskbar_icon.png")
        ico_path: str = os.path.join(ASSETS_DIR, "taskbar_icon.ico")
        svg_path: str = os.path.join(ASSETS_DIR, "taskbar_icon.svg")

        cairosvg.svg2png(
            url=svg_path,
            write_to=png_path,
            output_width=256,
            output_height=256,
        )

        with Image.open(png_path) as image:
            inverted: Image.Image = ImageOps.invert(image.convert("RGB"))
            inverted.putalpha(image.getchannel("A"))
            inverted.save(png_path)

        if sys.platform.startswith("win"):
            self.iconbitmap(ico_path)
        else:
            self.taskbar_icon_image: tk.PhotoImage = tk.PhotoImage(file=png_path)
            self.iconphoto(True, self.taskbar_icon_image)

    def center_window(self, height: int, width: int) -> None:
        scaling: float = customtkinter.ScalingTracker.get_window_scaling(self)
        x: int = int((self.winfo_screenwidth() - width * scaling) / 2)
        y: int = int((self.winfo_screenheight() - height * scaling) / 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def show_page(self, name: str) -> None:
        if hasattr(self.current_page, "on_hide"):   # only pages that define it
            self.current_page.on_hide()

        page: WelcomePage | GameSetupPage | LiveGamePage = self.pages[name]
        if hasattr(page, "on_show"):   # only pages that define it
            page.on_show()

        page.tkraise()
        self.current_page = page

    def init_game(
        self,
        date: str,
        opponent_name: str,
        season: Optional[str] = "Winter 2027",
        game_type: Optional[str] = "regular"
    ) -> None:
        game_id: int = db.create_game(
            date=date,
            opponent_name=opponent_name,
            season=season,
            game_type=game_type
        )
        self.current_game: Optional[Game] = Game(
            date=date,
            game_id=game_id,
            opponent_name=opponent_name,
            season=season,
            game_type=game_type
        )
        self.show_page("game_setup")
            
    def get_all_players(self) -> list[Player]:
        return [Player(**row) for row in db.get_roster()]
    
    def add_player(
        self,
        first_name: str,
        last_name: Optional[str],
        height: int,
        grade: str,
        position: str
    ) -> Optional[int]:
        """Returns the new player's id, or None if the database couldn't save them."""
        try:
            return db.add_player(
                first_name=first_name,
                last_name=last_name,
                height=height,
                grade=grade,
                position=position
            )
        except sqlite3.Error as e:
            print(f"couldn't add player: {e}")
            return None
        
    def begin_game(self) -> bool:
        """Save tonight's players and start the game. Returns False if they couldn't be saved."""
        game: Game = self.current_game
        if game.started:
            return True

        for player in game.playing:
            player.is_starter = game.get_slot(player) is not None

        try:
            db.add_players_to_game(
                game_id=game.game_id,
                players=[
                    (player.player_id, player.jersey.strip(), player.is_starter, game.get_slot(player))
                    for player in game.playing
                ]
            )
        except sqlite3.Error as e:
            print(f"couldn't start game: {e}")
            return False

        game.start()
        
        # show live game page
        self.show_page("live_game")
        return True

    def discard_unstarted_game(self) -> None:
        """Delete the current game if it never got past setup. A started game is always kept."""
        if self.current_game is not None and not self.current_game.started:
            try:
                db.delete_game(self.current_game.game_id)
            except sqlite3.Error as e:
                print(f"couldn't delete game: {e}")

        self.current_game = None

    def back_to_welcome(self) -> None:
        self.discard_unstarted_game()
        self.show_page("welcomepage")
    
    def update_score(self) -> bool:
        if self.current_game.game_id == -1:
            return True
        try:
            if not db.update_scores(game_id=self.current_game.game_id, 
                                    our_score=self.current_game.our_score,
                                    opp_score=self.current_game.opp_score
                                    ):
                return False
        except sqlite3.Error as e:
            print(f"couldn't record scores: {e}")    
            return False
        return True
    
    def remove_player_from_roster(self, player_id: int) -> bool:
        """Returns True if the player was removed, False if not (e.g. they have saved game stats)."""
        try:
            return db.remove_player_from_roster(player_id=player_id)
        except sqlite3.Error as e:
            print(f"couldn't remove player: {e}")
            return False
    
    def on_close(self) -> None:
        if self.closed:    # runs again after mainloop ends
            return

        self.closed = True
        self.discard_unstarted_game()
        self.destroy()
        
if __name__ == "__main__":
    root: App = App()
    try: root.mainloop()
    finally: root.on_close()