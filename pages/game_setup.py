import customtkinter
from pathlib import Path
from PIL import Image
import os
from tkinter import messagebox
from typing import TYPE_CHECKING
import random

from placeholder_names import PLACEHOLDER_NAMES

if TYPE_CHECKING:
    from app import App

PROJ_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = PROJ_DIR / "assets"
ROW_COLS = {1: 90, 2: 80, 3: 90, 4: 110}     # column: min width in px (tune to taste)
HEIGHTS = {f"{i // 12}'{i % 12}\"": i for i in range(5 * 12, 7 * 12 + 1)}   # label -> inches, 5'0" to 7'0"
CLASSES = {"Freshman": "FR", "Sophomore": "SO", "Junior": "JR", "Senior": "SR"}   # label -> DB grade


def class_to_grade(class_name: str) -> str:
    """Translate a class dropdown pick to its DB code, e.g. "Freshman" -> "FR"."""
    if class_name not in CLASSES:
        raise ValueError(f"unknown class: {class_name}")
    return CLASSES[class_name]


class AddPlayerDialog(customtkinter.CTkToplevel):
    def __init__(self, parent, app: "App", on_saved):
        super().__init__(parent)
        self.app = app
        self.geometry("400x500")
        self.on_saved = on_saved        # what to call after a successful save
        self.title("Add player")
        self.transient(parent.winfo_toplevel())   # stay on top of the main window, no separate taskbar entry
        self.after(100, self.grab_set)            
        self.build_form()
        self.grid_columnconfigure(0, weight=1)
        
    def build_form(self):
        main_section = customtkinter.CTkFrame(master=self, fg_color="transparent")
        main_section.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        main_section.columnconfigure(0, weight=1)
        main_section.rowconfigure((0, 1, 2, 3, 4), weight=1)
        
        # empty until save() has an error to show
        self.error_label = customtkinter.CTkLabel(main_section, text="", text_color="red", font=self.app.auto_font)
        self.error_label.grid(row=0, column=0, padx=20, sticky="ew")

        name_group = customtkinter.CTkFrame(main_section, fg_color="transparent")
        name_group.grid(row=1, column=0, padx=20, pady=(12, 0), sticky="ew")
        name_group.grid_columnconfigure(0, weight=0)
        name_group.grid_columnconfigure(1, weight=1)

        self.name_title = customtkinter.CTkLabel(name_group, text_color_disabled="red", text="Name ", font=self.app.value_font)
        self.name_title.grid(row=0, column=0, sticky="w")

        self.name_subtitle = customtkinter.CTkLabel(name_group, text="(Name of new player)", font=self.app.auto_font)
        self.name_subtitle.grid(row=0, column=1, padx=0, sticky="w")


        self.name_entry = customtkinter.CTkEntry(name_group, font=self.app.value_font, placeholder_text=random.choice(PLACEHOLDER_NAMES), placeholder_text_color="grey")
        self.name_entry.grid(row=1, column=0, pady=(4, 0), sticky="ew", columnspan=2)

        # --- height group ---
        height_group = customtkinter.CTkFrame(main_section, fg_color="transparent")
        height_group.grid(row=2, column=0, padx=20, pady=(60, 0), sticky="ew")   # <- the gap
        height_group.grid_columnconfigure(0, weight=0)
        height_group.grid_columnconfigure(1, weight=1)

        customtkinter.CTkLabel(height_group, text="Height ", font=self.app.value_font).grid(
            row=0, column=0, padx=0, sticky="w")

        customtkinter.CTkLabel(height_group, text="(Height of new player)", font=self.app.auto_font).grid(row=0, column=1, padx=0, sticky="w")

        self.height_entry = customtkinter.CTkOptionMenu(
            height_group,
            values=list(HEIGHTS),
            font=self.app.value_font,
        )
        self.height_entry.set("5'10\"")
        self.height_entry.grid(row=1, column=0, columnspan=2, pady=(4, 0), sticky="ew")

        # --- class group ---
        class_group = customtkinter.CTkFrame(main_section, fg_color="transparent")
        class_group.grid(row=3, column=0, padx=20, pady=(60, 0), sticky="ew")
        class_group.grid_columnconfigure(0, weight=0)
        class_group.grid_columnconfigure(1, weight=1)

        customtkinter.CTkLabel(class_group, text="Player Class ", font=self.app.value_font).grid(
            row=0, column=0, padx=0, sticky="w")

        customtkinter.CTkLabel(class_group, text="(Class of new player)", font=self.app.auto_font).grid(row=0, column=1, padx=0, sticky="w")

        self.class_entry = customtkinter.CTkOptionMenu(
            class_group,
            values=list(CLASSES),
            font=self.app.value_font,
        )
        self.class_entry.set("Freshman")
        self.class_entry.grid(row=1, column=0, columnspan=2, pady=(4, 0), sticky="ew")


        self.save_player_button = customtkinter.CTkButton(master=main_section, font=self.app.value_font, text="Save!", command=lambda: self.save())
        self.save_player_button.grid(row=4, column=0, padx=10, pady=40)
        
    def save(self):
        name = self.name_entry.get()
        self.error_label.configure(text="")     # clear the error from the last try
        
        if name == "":
            self.error_label.configure(text="Please enter a name!")
            return
            
        new_player = self.app.add_player(
            name=self.name_entry.get(),
            grade=class_to_grade(self.class_entry.get()),
            height=HEIGHTS[self.height_entry.get()]
        )
        if new_player is None:
            self.error_label.configure(text="Player couldn't be added, please try again.")
            return

        self.on_saved()
        self.destroy()

class GameSetupPage(customtkinter.CTkFrame):
    def __init__(self, parent, app: "App"):
        super().__init__(parent)
        self.app = app
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.create_topbar()
        self.create_main_section()

    def create_topbar(self):
            topbar = customtkinter.CTkFrame(self, height=100, corner_radius=2, fg_color="#D73F09")
            topbar.grid(row=0, column=0, sticky="ew")
            topbar.grid_rowconfigure(0, weight=1)
            topbar.grid_columnconfigure((0, 2), weight=1, uniform="side")
            topbar.grid_columnconfigure(1, weight=0)
    
    
    
            logo = customtkinter.CTkImage(Image.open(os.path.join(ASSETS_DIR, "topbar_icon.png")))
            customtkinter.CTkLabel(
                topbar, 
                text="  IMStat", 
                image=logo, 
                compound="left",
                anchor="w",
                font=self.app.title_font
                ).grid(row=0, column=0, padx=10, pady=(20, 10), sticky="w")
    
            pre_game = customtkinter.CTkLabel(
                topbar, 
                text="Pre-Game", 
                anchor="w", 
                compound="left", 
                font=self.app.value_font
                ).grid(row=0, column=1, pady=10, sticky="w")

    def create_main_section(self):
        main_section = customtkinter.CTkFrame(self, height=600, fg_color="transparent")
        main_section.grid(row=1, column=0, padx=0, pady=0, sticky="nsew")
        main_section.columnconfigure(0, weight=5, uniform="split") # 5/9 window split
        main_section.columnconfigure(1, weight=4, uniform="split") # 4/9
        main_section.rowconfigure(0, weight=1, uniform="rows")
        
        self.create_roster_section(master=main_section)
        self.create_starting_five_section(master=main_section)
        
    def create_roster_section(self, master):
        self.roster_section_frame = customtkinter.CTkFrame(master, fg_color="orange")
        self.roster_section_frame.grid(row=0, column=0, sticky="nsew")
        self.roster_section_frame.rowconfigure(0, weight=0)
        self.roster_section_frame.rowconfigure(1, weight=1)
        self.roster_section_frame.columnconfigure(0, weight=1)
        
        self.roster_header_frame = customtkinter.CTkFrame(self.roster_section_frame, border_width=2, border_color="orange", fg_color="transparent")
        self.roster_header_frame.grid(row=0, column=0, pady=20, columnspan=2, sticky="ew")
        self.roster_header_roster = customtkinter.CTkLabel(
            self.roster_header_frame,
            text="ROSTER ",
            font=self.app.title_font,
            ).grid(row=0, column=0, padx=(20, 4), pady=6, sticky="w")
        self.roster_header_add_player = customtkinter.CTkButton(
            self.roster_header_frame,
            text="Add Player",
            font=self.app.title_font,
            command=lambda: self.add_player_handler()
        ).grid(row=0, column=1, padx=(20, 4), pady=6, sticky="w")
        
        self.player_cards_frame = customtkinter.CTkScrollableFrame(self.roster_section_frame, fg_color="transparent")
        self.player_cards_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=20)
        self.player_cards_frame.columnconfigure(1, weight=1)

    def add_player_handler(self):
        window = AddPlayerDialog(self, self.app, on_saved=self.refresh)
                
    def configure_row_columns(self, frame):
        frame.grid_columnconfigure(0, weight=1)              # name column stretches
        for col, width in ROW_COLS.items():
            frame.grid_columnconfigure(col, minsize=width)   # fixed columns match everywhere
    
    def refresh_roster_cards(self):
        for w in self.player_cards_frame.winfo_children(): w.destroy()
        
        self.playing_checkboxes = {}
        
        header = customtkinter.CTkFrame(master=self.player_cards_frame, border_width=4, border_color="black")
        header.grid(row=0, column=1, sticky="ew", pady=(0, 8), padx=10)
        header_name = customtkinter.CTkLabel(master=header, text="NAME", font=self.app.player_name_font)
        header_name.grid(row=0, column=0, padx=15, pady=10, sticky="w")
        header_height = customtkinter.CTkLabel(master=header, text="HEIGHT", font=self.app.player_name_font)
        header_height.grid(row=0, column=1, padx=5, pady=10, sticky="w")
        header_grade = customtkinter.CTkLabel(master=header, text="CLASS", font=self.app.player_name_font)
        header_grade.grid(row=0, column=2, padx=5, pady=10, sticky="w")
        header_play = customtkinter.CTkLabel(master=header, text="PLAY?", font=self.app.player_name_font)
        header_play.grid(row=0, column=3, padx=(5, 20), pady=10, sticky="w")
        
        self.configure_row_columns(header)
        
        for row_index, player in enumerate(self.app.get_all_players()):
            
            card: customtkinter.CTkFrame = self.create_roster_card(self.player_cards_frame, player)
            card.grid(row=row_index + 1, column=1, sticky="ew", pady=(0, 8), padx=10)

    def create_roster_card(self, master, player):
        card = customtkinter.CTkFrame(master, border_width=2, border_color="black")
        card.columnconfigure(0, weight=1)
        
        name = customtkinter.CTkLabel(card, text=player["name"], font=self.app.player_name_font)
        name.grid(row=0, column=0, padx=15, pady=10, sticky="w")
        
        feet, inches = divmod(int(player["height"]), 12)
        height = customtkinter.CTkLabel(card, text=f"{feet}'{inches}\"", font=self.app.player_other_font)
        height.grid(row=0, column=1, padx=5, pady=10, sticky="w")
        
        grade = customtkinter.CTkLabel(card, text=player["grade"], font=self.app.player_other_font)
        grade.grid(row=0, column=2, padx=(5, 20), pady=10, sticky="w")
        
        pid = player["player_id"]
        checkbox = customtkinter.CTkCheckBox(card, text="", width=0,
                                            command=lambda pid=pid: self.toggle_starter(pid))
        checkbox.grid(row=0, column=3, padx=(0, 15), pady=10)
        self.playing_checkboxes[pid] = checkbox

        remove_button = customtkinter.CTkButton(card, text="Remove", width=80, fg_color="#B3261E", hover_color="#8C1D18",
                                                command=lambda: self.remove_player_handler(player, card))
        remove_button.grid(row=0, column=4, padx=(0, 15), pady=10)
        
        self.configure_row_columns(card)
        
        
        return card
        

    def remove_player_handler(self, player, card):
        if not messagebox.askyesno("Remove player", f"Remove {player['name']} from the roster?", parent=self):
            return

        if not self.app.remove_player_from_roster(player["player_id"]):
            messagebox.showerror("Remove player", f"{player['name']} couldn't be removed. Players with saved game stats can't be deleted.", parent=self)
            return

        # only drop this card, a full refresh would uncheck everyone's PLAY? box
        del self.playing_checkboxes[player["player_id"]]
        card.destroy()

    def toggle_starter(self, pid):
        if self.playing_checkboxes[pid].get() == 1:
            print(f"added player: {pid} to current game roster")
        else: print(f"removed player: {pid} from current game roster")
        
    def create_starting_five_section(self, master):
        self.starting_five_frame = customtkinter.CTkFrame(master, fg_color="red")
        self.starting_five_frame.grid(row=0, column=1, sticky="nsew", padx=40, pady=40)
        
    def refresh(self):
        self.all_players = self.app.get_all_players()
        self.refresh_roster_cards()

    def on_show(self):
        self.refresh()
        