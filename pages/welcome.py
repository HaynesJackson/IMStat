import customtkinter
from PIL import Image
from pathlib import Path
import os
import datetime
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from app import App

PROJ_DIR: Path = Path(__file__).resolve().parent.parent
ASSETS_DIR: Path = PROJ_DIR / "assets"

DATE_SUBTITLE: str = "(Date of game; automatic by default)"
OPPONENT_SUBTITLE: str = "(Name of the other team)"

class WelcomePage(customtkinter.CTkFrame):
    def __init__(self, parent: customtkinter.CTkFrame, app: "App") -> None:
        super().__init__(parent)
        self.app: "App" = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.create_topbar()
        self.create_options()

    def create_topbar(self) -> None:
        topbar: customtkinter.CTkFrame = customtkinter.CTkFrame(
            self,
            height=100,
            corner_radius=2,
            fg_color="#D73F09"
        )
        topbar.grid(row=0, column=0, sticky="ew")
        topbar.grid_rowconfigure(0, weight=1)
        topbar.grid_columnconfigure((0, 2), weight=1, uniform="side")
        topbar.grid_columnconfigure(1, weight=0)

        logo: customtkinter.CTkImage = customtkinter.CTkImage(
            Image.open(os.path.join(ASSETS_DIR, "topbar_icon.png"))
        )

        customtkinter.CTkLabel(
            topbar, 
            text="  IMStat", 
            image=logo, 
            compound="left",
            anchor="w",
            font=self.app.title_font
            ).grid(row=0, column=0, padx=10, pady=(20, 10), sticky="w")

        welcome: None = customtkinter.CTkLabel(
            topbar, 
            text="Welcome!", 
            anchor="w", 
            compound="left", 
            font=self.app.value_font
            ).grid(row=0, column=1, pady=10, sticky="w")

    def create_options(self) -> None:
        main_section: customtkinter.CTkFrame = customtkinter.CTkFrame(
            self,
            height=600,
            fg_color="transparent"
        )
        main_section.grid(row=1, column=0, padx=0, pady=20, sticky="nsew")
        main_section.grid_columnconfigure(0, weight=1)
        main_section.grid_rowconfigure(0, weight=1, uniform="rows")

        options: customtkinter.CTkFrame = customtkinter.CTkFrame(
            main_section,
            height=400,
            fg_color="transparent"
        )
        options.grid(row=0, column=0, padx=50, pady=80, sticky="nsew")
        options.grid_columnconfigure((0, 1), weight=1, uniform="cards")
        options.rowconfigure(0, weight=1)

        self.create_new_game_option(options)
        self.create_load_game_option(options)
    
    def new_game_handler (self) -> None:
        date_error: str = ""
        opponent_error: str = ""
        date: str = self.date_entry.get().strip()
        opponent_name: str = self.opponent_name_entry.get().strip()

        try:
            date = datetime.date.fromisoformat(date).isoformat()    # always saved as YYYY-MM-DD
        except ValueError:
            date_error = "Date must be a real date in format YYYY-MM-DD (2005-09-13)!"

        if opponent_name == "":
            opponent_error = "Please enter a team name!"

        self.update_subtitle(self.date_subtitle, DATE_SUBTITLE, date_error)
        self.update_subtitle(self.opponent_subtitle, OPPONENT_SUBTITLE, opponent_error)
        if not date_error and not opponent_error:
            self.app.init_game(date, opponent_name)

    def update_subtitle(self, subtitle: customtkinter.CTkLabel, normal_text: str, error: str) -> None:
        """Show the error in place of the subtitle, or the normal subtitle if there's no error."""
        if error:
            subtitle.configure(text=error, text_color="red", font=self.app.error_font)
        else:
            text_color: Any = customtkinter.ThemeManager.theme["CTkLabel"]["text_color"]
            subtitle.configure(text=normal_text, text_color=text_color, font=self.app.auto_font)

    def load_game_handler(self, master: customtkinter.CTkFrame) -> None:
        load_game_window: customtkinter.CTkToplevel = customtkinter.CTkToplevel(
            master=master
        )
        load_game_window.title("Load game")
        load_game_window.geometry("400x500")

        # will have more here that chooses a saved game from DB or something,
        # not sure how to implement yet

    def create_new_game_option(self, master: customtkinter.CTkFrame) -> None:
        self.new_game_option_frame: customtkinter.CTkFrame = customtkinter.CTkFrame(
            master=master
        )
        self.new_game_option_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        self.new_game_option_frame.grid_columnconfigure(0, weight=1)
        self.new_game_option_frame.grid_rowconfigure(1, weight=1)

        self.new_game_title: None = customtkinter.CTkLabel(
            master=self.new_game_option_frame,
            text="NEW GAME",
            font=self.app.value_font
        ).grid(row=0, column=0, padx=10, pady=(20, 0))

        self.create_date_id_opponent_fields(self.new_game_option_frame)

        self.new_game_button: customtkinter.CTkButton = customtkinter.CTkButton(
            master=self.new_game_option_frame,
            font=self.app.value_font,
            text="Go!",
            command=lambda: self.new_game_handler()
        )
        self.new_game_button.grid(row=2, column=0, padx=10, pady=(0, 20))

    def create_load_game_option(self, master: customtkinter.CTkFrame) -> None:
        self.load_game_option_frame: customtkinter.CTkFrame = customtkinter.CTkFrame(
            master=master
        )
        self.load_game_option_frame.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")

        self.load_game_button: customtkinter.CTkButton = customtkinter.CTkButton(
            master=master,
            text="Load from previous game...",
            command=lambda: self.load_game_handler(self.load_game_option_frame)
        )
        self.load_game_button.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")

    def create_date_id_opponent_fields(self, master: customtkinter.CTkFrame) -> None:
        self.date_time_frame: customtkinter.CTkFrame = customtkinter.CTkFrame(
            master,
            fg_color="transparent"
        )
        self.date_time_frame.grid(row=1, column=0, padx=20, pady=20, sticky="nsew")
        self.date_time_frame.grid_columnconfigure(0, weight=1)
        # empty spacer rows 0 and 3 split the extra height -> groups sit centered
        self.date_time_frame.grid_rowconfigure((0, 4), weight=1)

        # --- date group ---
        date_group: customtkinter.CTkFrame = customtkinter.CTkFrame(
            self.date_time_frame,
            fg_color="transparent"
        )
        date_group.grid(row=1, column=0, padx=20, sticky="ew")
        date_group.grid_columnconfigure(0, weight=0)
        date_group.grid_columnconfigure(1, weight=1)

        customtkinter.CTkLabel(
            date_group,
            text="Date ",
            font=self.app.value_font
        ).grid(row=0, column=0, sticky="w")

        # new_game_handler() swaps this for an error message if the date is bad
        self.date_subtitle: customtkinter.CTkLabel = customtkinter.CTkLabel(
            date_group,
            text=DATE_SUBTITLE,
            font=self.app.auto_font
        )
        self.date_subtitle.grid(row=0, column=1, padx=0, sticky="w")

        self.date_entry: customtkinter.CTkEntry = customtkinter.CTkEntry(
            date_group,
            font=self.app.value_font
        )
        self.date_entry.insert(0, datetime.date.today().isoformat())
        self.date_entry.grid(row=1, column=0, pady=(4, 0), sticky="ew", columnspan=2)

        # --- game id group ---
        id_group: customtkinter.CTkFrame = customtkinter.CTkFrame(
            self.date_time_frame,
            fg_color="transparent"
        )
        id_group.grid(row=2, column=0, padx=20, pady=(60, 0), sticky="ew")   # <- the gap
        id_group.grid_columnconfigure(0, weight=0)
        id_group.grid_columnconfigure(1, weight=1)

        customtkinter.CTkLabel(
            id_group,
            text="Game ID ",
            font=self.app.value_font
        ).grid(row=0, column=0, padx=0, sticky="w")

        self.game_id_entry: customtkinter.CTkEntry = customtkinter.CTkEntry(
            id_group,
            font=self.app.value_font
        )
        self.game_id_entry.insert(0, "(Auto)")
        self.game_id_entry.configure(state="disabled")   # read-only; DB assigns it
        self.game_id_entry.grid(row=1, column=0, columnspan=2, pady=(4, 0), sticky="ew")

        # --- opponent group ---
        opponent_group: customtkinter.CTkFrame = customtkinter.CTkFrame(
            self.date_time_frame,
            fg_color="transparent"
        )
        opponent_group.grid(row=3, column=0, padx=20, pady=(60, 0), sticky="ew")
        opponent_group.grid_columnconfigure(0, weight=0)
        opponent_group.grid_columnconfigure(1, weight=1)

        customtkinter.CTkLabel(
            opponent_group,
            text="Opponent Team Name ",
            font=self.app.value_font
        ).grid(row=0, column=0, padx=0, sticky="w")

        self.opponent_subtitle: customtkinter.CTkLabel = customtkinter.CTkLabel(
            opponent_group,
            text=OPPONENT_SUBTITLE,
            font=self.app.auto_font
        )
        self.opponent_subtitle.grid(row=0, column=1, padx=0, sticky="w")

        self.opponent_name_entry: customtkinter.CTkEntry = customtkinter.CTkEntry(
            opponent_group,
            font=self.app.value_font
        )
        self.opponent_name_entry.grid(row=1, column=0, pady=(4, 0), sticky="ew", columnspan=2)

        


