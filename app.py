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
from game import Game
import db

PROJ_DIR = Path(__file__).resolve().parent 
ASSETS_DIR = PROJ_DIR / "assets"

class App(customtkinter.CTk):
    def __init__(self):
        super().__init__()
        db.init_db()
        
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self.title("IMStat")
        self.center_window(1100, 1450)
        self.set_taskbar_icon()    
        
        # fonts
        self.title_font = customtkinter.CTkFont(size=26, weight="bold")
        self.value_font = customtkinter.CTkFont(size=20, weight="bold", slant="italic")
        self.auto_font = customtkinter.CTkFont(size=14, slant="italic")
        self.player_name_font = customtkinter.CTkFont(size=22, weight="bold")
        self.player_other_font = customtkinter.CTkFont(size=18)

        self.container = customtkinter.CTkFrame(self)
        self.container.pack(fill="both", expand=True)
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)

        # game state
        self.current_game = None
        self.last_game_id = 0 # change to store it in the DB, but for now start at 1

        self.pages = {
            "welcomepage" : WelcomePage(self.container, self),
            "game_setup" : GameSetupPage(self.container, self)
        }

        for page in self.pages.values():
            page.grid(row=0, column=0, sticky="nsew")

        self.show_page("welcomepage")

    def set_taskbar_icon(self):
        png_path = os.path.join(ASSETS_DIR, "taskbar_icon.png")
        ico_path = os.path.join(ASSETS_DIR, "taskbar_icon.ico")
        svg_path = os.path.join(ASSETS_DIR, "taskbar_icon.svg")

        cairosvg.svg2png(
            url=svg_path,
            write_to=png_path,
            output_width=256,
            output_height=256,
        )

        with Image.open(png_path) as image:
            inverted = ImageOps.invert(image.convert("RGB"))
            inverted.putalpha(image.getchannel("A"))
            inverted.save(png_path)

        if sys.platform.startswith("win"):
            self.iconbitmap(ico_path)
        else:
            self.taskbar_icon_image = tk.PhotoImage(file=png_path)
            self.iconphoto(True, self.taskbar_icon_image)

    def center_window(self, height, width):
        scaling = customtkinter.ScalingTracker.get_window_scaling(self)
        x = int((self.winfo_screenwidth() - width * scaling) / 2)
        y = int((self.winfo_screenheight() - height * scaling) / 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def show_page(self, name):
        page = self.pages[name]
        if hasattr(page, "on_show"):   # only pages that define it
            page.on_show()
        page.tkraise()

    def start_new_game(self, date, opponent_name, season: Optional[str] = "Winter 2027", game_type: Optional[str] = "regular"):
        game_id = db.create_game(date=date, opponent_name=opponent_name, season=season, game_type=game_type)
        self.current_game = Game(date=date, game_id=game_id, opponent_name=opponent_name, season=season, game_type=game_type)
        self.show_page("game_setup")
            
    def get_all_players(self):
        return db.get_roster()
    
    def add_player(self, name, height, grade):
        """Returns the new player's id, or None if the database couldn't save them."""
        try:
            return db.add_player(name=name, height=height, grade=grade)
        except sqlite3.Error as e:
            print(f"couldn't add player: {e}")
            return None
    
    def remove_player_from_roster(self, player_id):
        """Returns True if the player was removed, False if not (e.g. they have saved game stats)."""
        try:
            return db.remove_player_from_roster(player_id=player_id)
        except sqlite3.Error as e:
            print(f"couldn't remove player: {e}")
            return False
    
    def on_close(self):
        self.destroy()
        
if __name__ == "__main__":
    root = App()
    try: root.mainloop()
    finally: root.on_close()