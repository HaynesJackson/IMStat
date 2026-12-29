import customtkinter
from pathlib import Path
from PIL import Image
import os
from tkinter import messagebox
from typing import TYPE_CHECKING, Any, Callable, Optional
import random

from game import MIN_STARTERS, POSITIONS
from placeholder_names import PLACEHOLDER_NAMES

if TYPE_CHECKING:
    from app import App
    from game import Game
    from player import Player

PROJ_DIR: Path = Path(__file__).resolve().parent.parent
ASSETS_DIR: Path = PROJ_DIR / "assets"
NO_POSITION: str = "--"             # shown for players saved before position existed
SELECTED_COLOR: str = "#FFD700"     # border of the player you clicked in the starting five section
ROW_COLS: dict[int, int] = {1: 90, 2: 80, 3: 70, 4: 90, 5: 110}     # column: min width in px (tune to taste)
HEIGHTS: dict[str, int] = {f"{i // 12}'{i % 12}\"": i for i in range(5 * 12, 7 * 12 + 1)}   # label -> inches, 5'0" to 7'0"
CLASSES: dict[str, str] = {"Freshman": "FR", "Sophomore": "SO", "Junior": "JR", "Senior": "SR"}   # label -> DB grade
MISSING_COLOR: str = "red"          # jersey box is empty
NOT_NUMBER_COLOR: str = "orange"    # jersey box has something that isn't a number
SHORT_HANDED_COLOR: str = "#C77700"    # start button when a slot is still empty
PICK_STARTERS_TEXT: str = f"Pick {MIN_STARTERS} or {len(POSITIONS)} starters!"


def jersey_error_color(player: "Player") -> Optional[str]:
    """The color for what's wrong with this player's jersey, or None if it's fine."""
    jersey: str = player.jersey.strip()
    if jersey == "":
        return MISSING_COLOR
    if not jersey.isdigit():
        return NOT_NUMBER_COLOR

    return None


def class_to_grade(class_name: str) -> str:
    """Translate a class dropdown pick to its DB code, e.g. "Freshman" -> "FR"."""
    if class_name not in CLASSES:
        raise ValueError(f"unknown class: {class_name}")

    return CLASSES[class_name]


class AddPlayerDialog(customtkinter.CTkToplevel):
    def __init__(
        self,
        parent: customtkinter.CTkFrame,
        app: "App",
        on_saved: Callable[[], None]
    ) -> None:
        super().__init__(parent)
        self.app: "App" = app
        self.geometry("400x720")
        self.on_saved: Callable[[], None] = on_saved        # what to call after a successful save
        self.title("Add player")
        self.transient(parent.winfo_toplevel())   # stay on top of the main window, no separate taskbar entry
        self.after(100, self.grab_set)            
        self.build_form()
        self.grid_columnconfigure(0, weight=1)
        
    def build_form(self) -> None:
        main_section: customtkinter.CTkFrame = customtkinter.CTkFrame(
            master=self,
            fg_color="transparent"
        )
        main_section.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        main_section.columnconfigure(0, weight=1)
        main_section.rowconfigure((0, 1, 2, 3, 4, 5), weight=1)
        
        # empty until save() has an error to show
        self.error_label: customtkinter.CTkLabel = customtkinter.CTkLabel(
            main_section,
            text="",
            text_color="red",
            font=self.app.auto_font
        )
        self.error_label.grid(row=0, column=0, padx=20, sticky="ew")

        # --- name group ---
        name_group: customtkinter.CTkFrame = customtkinter.CTkFrame(
            main_section,
            fg_color="transparent"
        )
        name_group.grid(row=1, column=0, padx=20, pady=(12, 0), sticky="ew")
        name_group.grid_columnconfigure(0, weight=0)
        name_group.grid_columnconfigure(1, weight=1)

        # placeholders are the two halves of one joke name
        first_placeholder, _, last_placeholder = random.choice(PLACEHOLDER_NAMES).partition(" ")

        customtkinter.CTkLabel(
            name_group,
            text="First Name ",
            font=self.app.value_font
        ).grid(row=0, column=0, sticky="w")

        customtkinter.CTkLabel(
            name_group,
            text="(Required)",
            font=self.app.auto_font
        ).grid(row=0, column=1, padx=0, sticky="w")

        self.first_name_entry: customtkinter.CTkEntry = customtkinter.CTkEntry(
            name_group,
            font=self.app.player_other_font,
            placeholder_text=first_placeholder,
            placeholder_text_color="grey"
        )
        self.first_name_entry.grid(row=1, column=0, pady=(4, 0), sticky="ew", columnspan=2)

        customtkinter.CTkLabel(
            name_group,
            text="Last Name ",
            font=self.app.value_font
        ).grid(row=2, column=0, pady=(12, 0), sticky="w")

        customtkinter.CTkLabel(
            name_group,
            text="(Optional)",
            font=self.app.auto_font
        ).grid(row=2, column=1, padx=0, pady=(12, 0), sticky="w")

        self.last_name_entry: customtkinter.CTkEntry = customtkinter.CTkEntry(
            name_group,
            font=self.app.player_other_font,
            placeholder_text=last_placeholder,
            placeholder_text_color="grey"
        )
        self.last_name_entry.grid(row=3, column=0, pady=(4, 0), sticky="ew", columnspan=2)

        # --- height group ---
        height_group: customtkinter.CTkFrame = customtkinter.CTkFrame(
            main_section,
            fg_color="transparent"
        )
        height_group.grid(row=2, column=0, padx=20, pady=(60, 0), sticky="ew")   # <- the gap
        height_group.grid_columnconfigure(0, weight=0)
        height_group.grid_columnconfigure(1, weight=1)

        customtkinter.CTkLabel(
            height_group,
            text="Height ",
            font=self.app.value_font
        ).grid(row=0, column=0, padx=0, sticky="w")

        customtkinter.CTkLabel(
            height_group,
            text="(Height of new player)",
            font=self.app.auto_font
        ).grid(row=0, column=1, padx=0, sticky="w")

        self.height_entry: customtkinter.CTkOptionMenu = customtkinter.CTkOptionMenu(
            height_group,
            values=list(HEIGHTS),
            font=self.app.value_font,
        )
        self.height_entry.set("5'10\"")
        self.height_entry.grid(row=1, column=0, columnspan=2, pady=(4, 0), sticky="ew")

        # --- class group ---
        class_group: customtkinter.CTkFrame = customtkinter.CTkFrame(
            main_section,
            fg_color="transparent"
        )
        class_group.grid(row=3, column=0, padx=20, pady=(60, 0), sticky="ew")
        class_group.grid_columnconfigure(0, weight=0)
        class_group.grid_columnconfigure(1, weight=1)

        customtkinter.CTkLabel(
            class_group,
            text="Player Class ",
            font=self.app.value_font
        ).grid(row=0, column=0, padx=0, sticky="w")

        customtkinter.CTkLabel(
            class_group,
            text="(Class of new player)",
            font=self.app.auto_font
        ).grid(row=0, column=1, padx=0, sticky="w")

        self.class_entry: customtkinter.CTkOptionMenu = customtkinter.CTkOptionMenu(
            class_group,
            values=list(CLASSES),
            font=self.app.value_font,
        )
        self.class_entry.set("Freshman")
        self.class_entry.grid(row=1, column=0, columnspan=2, pady=(4, 0), sticky="ew")

        # --- position group ---
        position_group: customtkinter.CTkFrame = customtkinter.CTkFrame(
            main_section,
            fg_color="transparent"
        )
        position_group.grid(row=4, column=0, padx=20, pady=(60, 0), sticky="ew")
        position_group.grid_columnconfigure(0, weight=0)
        position_group.grid_columnconfigure(1, weight=1)

        customtkinter.CTkLabel(
            position_group,
            text="Position ",
            font=self.app.value_font
        ).grid(row=0, column=0, padx=0, sticky="w")

        customtkinter.CTkLabel(
            position_group,
            text="(Usual position of new player)",
            font=self.app.auto_font
        ).grid(row=0, column=1, padx=0, sticky="w")

        self.position_entry: customtkinter.CTkOptionMenu = customtkinter.CTkOptionMenu(
            position_group,
            values=POSITIONS,
            font=self.app.value_font,
        )
        self.position_entry.set(POSITIONS[0])
        self.position_entry.grid(row=1, column=0, columnspan=2, pady=(4, 0), sticky="ew")

        self.save_player_button: customtkinter.CTkButton = customtkinter.CTkButton(
            master=main_section,
            font=self.app.value_font,
            text="Save!",
            command=lambda: self.save()
        )
        self.save_player_button.grid(row=5, column=0, padx=10, pady=40)
        
    def save(self) -> None:
        first_name: str = self.first_name_entry.get().strip()
        last_name: str = self.last_name_entry.get().strip()
        self.error_label.configure(text="")     # clear the error from the last try
        
        if first_name == "":
            self.error_label.configure(text="Please enter a first name!")
            return
            
        new_player: Optional[int] = self.app.add_player(
            first_name=first_name,
            last_name=last_name or None,
            grade=class_to_grade(self.class_entry.get()),
            height=HEIGHTS[self.height_entry.get()],
            position=self.position_entry.get()
        )
        if new_player is None:
            self.error_label.configure(text="Player couldn't be added, please try again.")
            return

        self.on_saved()
        self.destroy()

class NameLabel(customtkinter.CTkLabel):
    """A label that shortens its name with ... when there isn't room. Grid it with sticky="ew"."""
    def __init__(self, parent: customtkinter.CTkFrame, name: str, **kwargs: Any) -> None:
        super().__init__(parent, text=name, anchor="w", **kwargs)
        self.full_name: str = name
        self.bind("<Configure>", self.fit)    # runs whenever the label changes size

    def set_name(self, name: str) -> None:
        if name != self.full_name:
            self.full_name = name
            self.fit()

    def fit(self, event=None) -> None:
        text: str = self.full_name
        if self.winfo_width() > 1:    # it's 1 until the label is on screen
            font: customtkinter.CTkFont = self.cget("font")
            room: float = self.winfo_width() / self._get_widget_scaling() - 4
            kept: int = len(text)
            while kept > 1 and font.measure(text) > room:
                kept -= 1
                text = self.full_name[:kept].rstrip() + "..."

        if text != self.cget("text"):
            self.configure(text=text)

class TonightRow(customtkinter.CTkFrame):
    """One starting slot or bench spot. Built once, then show_player() changes who is in it.

    Reusing rows instead of destroying and remaking them is what keeps clicks from flickering.
    """
    def __init__(
        self,
        parent: customtkinter.CTkFrame,
        page: "GameSetupPage",
        slot: Optional[str] = None
    ) -> None:
        super().__init__(parent, border_width=2, border_color="black")
        self.page: "GameSetupPage" = page
        self.slot: Optional[str] = slot               # None = bench row
        self.player: Optional["Player"] = None        # who is showing, None = empty slot
        self.selected: bool = False
        self.jersey_color: Optional[str] = None       # error color on the jersey box, None = no error
        self.grid_columnconfigure(1, weight=1)
        self.bind("<Button-1>", self.on_click)
        
        if slot is not None:
            slot_label: customtkinter.CTkLabel = customtkinter.CTkLabel(
                self,
                text=slot,
                width=40,
                font=page.app.value_font
            )
            slot_label.grid(row=0, column=0, padx=(15, 0), pady=8)
            slot_label.bind("<Button-1>", self.on_click)
        
        self.name_label: NameLabel = NameLabel(
            self,
            name="(empty)",
            text_color="grey",
            font=page.app.player_name_font
        )
        self.name_label.grid(row=0, column=1, padx=(15, 5), pady=8, sticky="ew")
        self.name_label.bind("<Button-1>", self.on_click)
        
        # everything below is hidden until there's a player in the row
        self.position_label: customtkinter.CTkLabel = customtkinter.CTkLabel(
            self,
            text="",
            width=30,
            font=page.app.player_other_font
        )
        self.position_label.grid(row=0, column=2, padx=5, pady=8)
        self.position_label.grid_remove()
        self.position_label.bind("<Button-1>", self.on_click)
        
        self.jersey_label: customtkinter.CTkLabel = customtkinter.CTkLabel(
            self,
            text="Jersey #",
            font=page.app.auto_font
        )
        self.jersey_label.grid(row=0, column=3, padx=(5, 0), pady=8)
        self.jersey_label.grid_remove()
        self.jersey_label.bind("<Button-1>", self.on_click)
        
        self.jersey_entry: customtkinter.CTkEntry = customtkinter.CTkEntry(
            self,
            width=50,
            placeholder_text="#"
        )
        self.jersey_entry.grid(row=0, column=4, padx=(5, 15), pady=8)
        self.jersey_entry.grid_remove()
        self.jersey_entry.bind("<KeyRelease>", self.on_jersey_typed)
        
        self.bench_button: Optional[customtkinter.CTkButton] = None
        if slot is not None:
            self.bench_button = customtkinter.CTkButton(
                self,
                text="Bench",
                width=60,
                command=lambda: page.bench_starter(self.player)
            )
            self.bench_button.grid(row=0, column=5, padx=(5, 15), pady=8)
            self.bench_button.grid_remove()

    def show_player(self, player: Optional["Player"], selected: bool) -> None:
        """Update only the parts that changed, so an untouched row is never redrawn."""
        if selected != self.selected:
            self.selected = selected
            self.configure(
                border_width=4 if selected else 2,
                border_color=SELECTED_COLOR if selected else "black"
            )
        
        self.name_label.set_name("(empty)" if player is None else player.full_name)
        
        position: str = "" if player is None else player.position or NO_POSITION
        if position != self.position_label.cget("text"):
            self.position_label.configure(text=position)
        
        if (player is None) != (self.player is None):
            self.show_controls(player is not None)
        
        self.player = player
        jersey: str = "" if player is None else player.jersey
        if jersey != self.jersey_entry.get():
            self.jersey_entry.delete(0, "end")
            if jersey:
                self.jersey_entry.insert(0, jersey)

    def show_controls(self, has_player: bool) -> None:
        """Show the position, jersey label, jersey box and Bench button for a player, hide them for an empty slot."""
        text_color: Any = customtkinter.ThemeManager.theme["CTkLabel"]["text_color"]
        self.name_label.configure(text_color=text_color if has_player else "grey")
        
        for widget in (self.position_label, self.jersey_label, self.jersey_entry, self.bench_button):
            if widget is None:
                continue
            if has_player:
                widget.grid()
            else:
                widget.grid_remove()

    def on_click(self, event) -> None:
        self.focus_set()    # stop typing in a jersey box, its row might be about to change player
        if self.slot is not None:
            self.page.on_slot_click(self.slot)
        else:
            self.page.on_bench_click(self.player)

    def on_jersey_typed(self, event) -> None:
        if self.player is not None:
            self.player.jersey = self.jersey_entry.get()
            self.page.refresh_jersey_errors()

    def show_jersey_error(self, color: Optional[str]) -> None:
        """Color the jersey box's border, None puts it back to normal."""
        if color != self.jersey_color:
            self.jersey_color = color
            normal: Any = customtkinter.ThemeManager.theme["CTkEntry"]["border_color"]
            self.jersey_entry.configure(border_color=color or normal)

class GameSetupPage(customtkinter.CTkFrame):
    def __init__(self, parent: customtkinter.CTkFrame, app: "App") -> None:
        super().__init__(parent)
        self.app: "App" = app
        self.selected_player: Optional["Player"] = None    # player waiting to be placed or swapped
        self.show_jersey_errors: bool = False             # turned on by a failed Start, so boxes aren't red right away
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.create_topbar()
        self.create_main_section()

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
    
            pre_game: None = customtkinter.CTkLabel(
                topbar, 
                text="Pre-Game", 
                anchor="w", 
                compound="left", 
                font=self.app.value_font
                ).grid(row=0, column=1, pady=10, sticky="w")

            self.back_button: customtkinter.CTkButton = customtkinter.CTkButton(
                topbar,
                text="Back",
                width=80,
                font=self.app.player_other_font,
                command=self.app.back_to_welcome    # also deletes the game made by the Go! button
            )
            self.back_button.grid(row=0, column=2, padx=20, pady=10, sticky="e")

    def create_main_section(self) -> None:
        main_section: customtkinter.CTkFrame = customtkinter.CTkFrame(
            self,
            height=600,
            fg_color="transparent"
        )
        main_section.grid(row=1, column=0, padx=0, pady=0, sticky="nsew")
        main_section.columnconfigure(0, weight=5, uniform="split") # 5/9 window split
        main_section.columnconfigure(1, weight=4, uniform="split") # 4/9
        main_section.rowconfigure(0, weight=1, uniform="rows")
        
        self.create_roster_section(master=main_section)
        self.create_starting_five_section(master=main_section)
        
    def create_roster_section(self, master: customtkinter.CTkFrame) -> None:
        self.roster_section_frame: customtkinter.CTkFrame = customtkinter.CTkFrame(
            master,
            fg_color="orange"
        )
        self.roster_section_frame.grid(row=0, column=0, sticky="nsew")
        self.roster_section_frame.rowconfigure(0, weight=0)
        self.roster_section_frame.rowconfigure(1, weight=1)
        self.roster_section_frame.columnconfigure(0, weight=1)
        
        self.roster_header_frame: customtkinter.CTkFrame = customtkinter.CTkFrame(
            self.roster_section_frame,
            border_width=2,
            border_color="orange",
            fg_color="transparent"
        )
        self.roster_header_frame.grid(row=0, column=0, pady=20, columnspan=2, sticky="ew")

        self.roster_header_roster: None = customtkinter.CTkLabel(
            self.roster_header_frame,
            text="ROSTER ",
            font=self.app.title_font,
            ).grid(row=0, column=0, padx=(20, 4), pady=6, sticky="w")

        self.roster_header_add_player: None = customtkinter.CTkButton(
            self.roster_header_frame,
            text="New Player",
            font=self.app.title_font,
            command=lambda: self.add_player_handler()
        ).grid(row=0, column=1, padx=(20, 4), pady=6, sticky="w")
        
        self.player_cards_frame: customtkinter.CTkScrollableFrame = customtkinter.CTkScrollableFrame(
            self.roster_section_frame,
            fg_color="transparent"
        )
        self.player_cards_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=20)
        self.player_cards_frame.columnconfigure(1, weight=1)
        self.player_cards_frame.bind_all("<MouseWheel>", self.on_cards_wheel, add="+")

    def on_cards_wheel(self, event) -> None:
        # only scroll when the mouse is over the cards list
        widget = event.widget
        while widget is not None:
            if widget == self.player_cards_frame:
                break
            widget = widget.master
        else:
            return
        canvas = self.player_cards_frame._parent_canvas
        canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")

    def add_player_handler(self) -> None:
        window: AddPlayerDialog = AddPlayerDialog(self, self.app, on_saved=self.refresh)
                
    def configure_row_columns(self, frame: customtkinter.CTkFrame) -> None:
        frame.grid_columnconfigure(0, weight=1)              # name column stretches
        for col, width in ROW_COLS.items():
            frame.grid_columnconfigure(col, minsize=width)   # fixed columns match everywhere
    
    def refresh_roster(self) -> None:
        for w in self.player_cards_frame.winfo_children(): w.destroy()
        
        self.playing_checkboxes: dict[int, customtkinter.CTkCheckBox] = {}
        
        header: customtkinter.CTkFrame = customtkinter.CTkFrame(
            master=self.player_cards_frame,
            border_width=4,
            border_color="black"
        )
        header.grid(row=0, column=1, sticky="ew", pady=(0, 8), padx=10)

        header_name: customtkinter.CTkLabel = customtkinter.CTkLabel(
            master=header,
            text="NAME",
            font=self.app.player_name_font
        )
        header_name.grid(row=0, column=0, padx=15, pady=10, sticky="w")

        header_height: customtkinter.CTkLabel = customtkinter.CTkLabel(
            master=header,
            text="HEIGHT",
            font=self.app.player_name_font
        )
        header_height.grid(row=0, column=1, padx=5, pady=10, sticky="w")

        header_grade: customtkinter.CTkLabel = customtkinter.CTkLabel(
            master=header,
            text="CLASS",
            font=self.app.player_name_font
        )
        header_grade.grid(row=0, column=2, padx=5, pady=10, sticky="w")

        header_position: customtkinter.CTkLabel = customtkinter.CTkLabel(
            master=header,
            text="POS",
            font=self.app.player_name_font
        )
        header_position.grid(row=0, column=3, padx=5, pady=10, sticky="w")

        header_play: customtkinter.CTkLabel = customtkinter.CTkLabel(
            master=header,
            text="PLAY?",
            font=self.app.player_name_font
        )
        header_play.grid(row=0, column=4, padx=5, pady=10, sticky="w")
        
        header_empty: customtkinter.CTkLabel = customtkinter.CTkLabel(
            master=header,
            text="",
        )
        header_empty.grid(row=0, column=5, padx=(5, 20), pady=10, sticky="w")
        
        self.configure_row_columns(header)
        
        for row_index, player in enumerate(self.all_players):
            card: customtkinter.CTkFrame = self.create_roster_card(self.player_cards_frame, player)
            card.grid(row=row_index + 1, column=1, sticky="ew", pady=(0, 8), padx=10)
            
    def refresh_starting(self) -> None:
        """Update the starting five and bench rows to match the current game."""
        bench: list["Player"] = sorted(self.game.bench, key=lambda player: player.full_name.lower())
        filled: int = self.game.starter_count
        
        self.starting_title.configure(text=f"STARTING FIVE  {filled}/{len(POSITIONS)}")
        
        for slot, player in self.game.starters.items():
            self.fill_row(self.slot_rows[slot], player)
        
        # only make a new bench row when there are more players than rows
        while len(self.bench_rows) < len(bench):
            self.bench_rows.append(TonightRow(self.starting_five_frame, self))
        
        first_bench_row: int = len(POSITIONS) + 2    # after both titles and the slots
        for i, bench_row in enumerate(self.bench_rows):
            if i < len(bench):
                self.fill_row(bench_row, bench[i])
                if not bench_row.winfo_manager():
                    bench_row.grid(row=first_bench_row + i, column=0, sticky="ew", padx=15, pady=(0, 6))
            elif bench_row.winfo_manager():
                bench_row.grid_forget()    # hidden, kept for the next time it's needed
        
        self.start_button.grid(row=first_bench_row + len(bench), column=0, sticky="w", padx=15, pady=15)
        
        if self.game.started:
            self.start_button.configure(fg_color="grey", text="Started!", state="disabled")
        elif filled == len(POSITIONS):
            self.start_button.configure(fg_color="green", text="Start!", state="normal")
        elif self.game.can_start:
            self.start_button.configure(fg_color=SHORT_HANDED_COLOR, text=f"Start {filled}v{len(POSITIONS)}!", state="normal")
        else: self.start_button.configure (
                                    text=PICK_STARTERS_TEXT,
                                    state="disabled",
                                    fg_color="grey",
                                    )
        self.error_frame.grid(row=first_bench_row + len(bench) + 1, column=0, sticky="w", padx=15)
        self.show_error(self.error_label, "")
        self.refresh_jersey_errors()

    def show_error(self, label: customtkinter.CTkLabel, text: str) -> None:
        """Show an error at the bottom, or hide it if text is empty."""
        label.configure(text=text)
        if text:
            label.grid()
        else:
            label.grid_remove()

    def refresh_jersey_errors(self) -> None:
        """Color the jersey boxes that have a problem, and explain only the colors in use."""
        colors: set[str] = set()
        for row in [*self.slot_rows.values(), *self.bench_rows]:
            color: Optional[str] = None
            if self.show_jersey_errors and row.player is not None and row.winfo_manager():    # hidden rows don't count
                color = jersey_error_color(row.player)
            row.show_jersey_error(color)
            if color is not None:
                colors.add(color)

        self.show_error(self.missing_label, "Red = missing jersey number" if MISSING_COLOR in colors else "")
        self.show_error(self.not_number_label, "Orange = jersey isn't a number" if NOT_NUMBER_COLOR in colors else "")
        
    def fill_row(self, row: TonightRow, player: Optional["Player"]) -> None:
        row.show_player(
            player=player,
            selected=player is not None and player is self.selected_player
        )
        
    def create_roster_card(
                            self,
                            master: customtkinter.CTkScrollableFrame,
                            player: "Player"
                        ) -> customtkinter.CTkFrame:
        
        card: customtkinter.CTkFrame = customtkinter.CTkFrame(
            master,
            border_width=2,
            border_color="black"
        )
        card.columnconfigure(0, weight=1)
        
        name: NameLabel = NameLabel(
            card,
            name=player.full_name,
            font=self.app.player_name_font
        )
        name.grid(row=0, column=0, padx=(15, 5), pady=10, sticky="ew")
        
        feet, inches = divmod(int(player.height), 12)

        height: customtkinter.CTkLabel = customtkinter.CTkLabel(
            card,
            text=f"{feet}'{inches}\"",
            font=self.app.player_other_font
        )
        height.grid(row=0, column=1, padx=5, pady=10, sticky="w")
        
        grade: customtkinter.CTkLabel = customtkinter.CTkLabel(
            card,
            text=player.grade,
            font=self.app.player_other_font
        )
        grade.grid(row=0, column=2, padx=(5, 20), pady=10, sticky="w")
        
        position: customtkinter.CTkLabel = customtkinter.CTkLabel(
            card,
            text=player.position or NO_POSITION,
            font=self.app.player_other_font
        )
        position.grid(row=0, column=3, padx=5, pady=10, sticky="w")

        checkbox: customtkinter.CTkCheckBox = customtkinter.CTkCheckBox(
            card,
            text="",
            width=0,
            command=lambda: self.toggle_playing(player)
        )
        checkbox.grid(row=0, column=4, padx=(0, 15), pady=10)
        if player in self.game.playing: 
            checkbox.select() # keep checkbox state after adding to game

        self.playing_checkboxes[player.player_id] = checkbox

        remove_button: customtkinter.CTkButton = customtkinter.CTkButton(
            card,
            text="Remove",
            width=80,
            fg_color="#B3261E",
            hover_color="#8C1D18",
            command=lambda: self.remove_player_handler(player, card)
        )
        remove_button.grid(row=0, column=5, padx=(0, 15), pady=10)
        
        self.configure_row_columns(card)
        
        return card
        

    def remove_player_handler(self, player: "Player", card: customtkinter.CTkFrame) -> None:
        if not messagebox.askyesno(
            "Remove player",
            f"Remove {player.full_name} from the roster?",
            parent=self
        ):
            return

        if not self.app.remove_player_from_roster(player.player_id):
            messagebox.showerror(
                "Remove player",
                f"{player.full_name} couldn't be removed. Players with saved game stats can't be deleted.",
                parent=self
            )
            return
        del self.playing_checkboxes[player.player_id]
        self.drop_from_tonight(player)
        self.refresh_starting()
        card.destroy()

    def toggle_playing(self, player: "Player") -> None:
        if self.playing_checkboxes[player.player_id].get() == 1:
            if len(self.game.playing) >= 15:
                messagebox.showerror(
                    "Playing cap",
                    f"Unable to add {player.full_name}, tonight's roster is full!",
                    parent=self
                )
                self.playing_checkboxes[player.player_id].deselect()
                return
            self.game.add_player(player)
        else: self.drop_from_tonight(player)
        self.refresh_starting()
        
    def drop_from_tonight(self, player: "Player") -> None:
        self.game.remove_player(player)
        if self.selected_player is player:
            self.selected_player = None
        
    def on_bench_click(self, player: "Player") -> None:
        """Select a bench player, or swap them in if a starter is already selected."""
        selected_slot: Optional[str] = None
        if self.selected_player is not None:
            selected_slot = self.game.get_slot(self.selected_player)
        
        if selected_slot is not None:
            self.game.place_starter(selected_slot, player)
            self.selected_player = None
        elif self.selected_player is player:
            self.selected_player = None    # clicking the same player again deselects them
        else:
            self.selected_player = player
        
        self.refresh_starting()
        
    def on_slot_click(self, slot: str) -> None:
        """Put the selected player in this slot, or select whoever is in it."""
        occupant: Optional["Player"] = self.game.starters[slot]
        
        if self.selected_player is None:
            self.selected_player = occupant    # stays None if the slot is empty
        elif self.selected_player is occupant:
            self.selected_player = None        # clicking the same player again deselects them
        else:
            self.game.place_starter(slot, self.selected_player)
            self.selected_player = None
        
        self.refresh_starting()
        
    def bench_starter(self, player: "Player") -> None:
        self.game.remove_starter(player)
        self.selected_player = None
        self.refresh_starting()
        
    def create_starting_five_section(self, master: customtkinter.CTkFrame) -> None:
        self.starting_five_frame: customtkinter.CTkFrame = customtkinter.CTkFrame(
            master,
            fg_color="black"
        )
        self.starting_five_frame.grid(row=0, column=1, sticky="nsew", padx=40, pady=40)
        self.starting_five_frame.columnconfigure(0, weight=1)
        
        self.starting_title: customtkinter.CTkLabel = customtkinter.CTkLabel(
            self.starting_five_frame,
            text="STARTING FIVE",
            font=self.app.title_font
        )
        self.starting_title.grid(row=0, column=0, sticky="w", padx=15, pady=(15, 5))
        
        self.slot_rows: dict[str, TonightRow] = {}
        for i, slot in enumerate(POSITIONS):
            slot_row: TonightRow = TonightRow(self.starting_five_frame, self, slot)
            slot_row.grid(row=i + 1, column=0, sticky="ew", padx=15, pady=(0, 6))
            self.slot_rows[slot] = slot_row
        
        customtkinter.CTkLabel(
            self.starting_five_frame,
            text="BENCH",
            font=self.app.title_font
        ).grid(row=len(POSITIONS) + 1, column=0, sticky="w", padx=15, pady=(0, 6))
        
        self.bench_rows: list[TonightRow] = []    # filled in by refresh_starting()
        self.start_button: customtkinter.CTkButton = customtkinter.CTkButton(
                            self.starting_five_frame,
                            text=PICK_STARTERS_TEXT,
                            state="disabled",
                            fg_color="grey",
                            font=self.app.player_other_font,
                            command=lambda: self.start_game_handler()
            )            
        self.error_frame: customtkinter.CTkFrame = customtkinter.CTkFrame(
            self.starting_five_frame,
            fg_color="transparent"
        )
        self.error_label: customtkinter.CTkLabel = self.create_error_label(0, "red")
        self.missing_label: customtkinter.CTkLabel = self.create_error_label(1, MISSING_COLOR)
        self.not_number_label: customtkinter.CTkLabel = self.create_error_label(2, NOT_NUMBER_COLOR)

    def create_error_label(self, row: int, color: str) -> customtkinter.CTkLabel:
        label: customtkinter.CTkLabel = customtkinter.CTkLabel(
            self.error_frame,
            text="",
            text_color=color,
            font=self.app.auto_font
        )
        label.grid(row=row, column=0, sticky="w")
        label.grid_remove()    # hidden until show_error() gives it text
        return label
        
    def start_game_handler(self) -> None:
        self.show_jersey_errors = True
        self.refresh_starting()    # also clears the error from the last try
        
        if not self.game.can_start:
            self.show_error(self.error_label, f"Need at least {MIN_STARTERS} starters, can't start!")
        elif all(jersey_error_color(player) is None for player in self.game.playing):
            if self.game.starter_count < len(POSITIONS) and not self.confirm_short_handed():
                return
            if self.app.begin_game():
                self.refresh_starting()
            else:
                self.show_error(self.error_label, "Game couldn't be started, please try again.")

    def confirm_short_handed(self) -> bool:
        """Warn that a starting slot is empty. Returns True if they want to start anyway."""
        filled: int = self.game.starter_count
        empty: str = ", ".join(slot for slot, player in self.game.starters.items() if player is None)
        message: str = f"You only have {filled} starters (no {empty}), so you'll be playing {filled}v{len(POSITIONS)}."
        bench_count: int = len(self.game.bench)
        if bench_count > 0:    # probably forgot to fill the slot
            message += f"\n\nYou still have {bench_count} on the bench who could start."

        return messagebox.askyesno(
            "Starting short-handed",
            f"{message}\n\nStart anyway?",
            icon="warning",
            default="no",
            parent=self
        )

    def refresh(self) -> None:
        # anyone already playing tonight keeps the same Player object, so their slot and jersey stick
        self.all_players: list["Player"] = [
            self.game.get_player(player.player_id) or player
            for player in self.app.get_all_players()
        ]
        self.refresh_roster()
        self.refresh_starting()
        
            

    def on_show(self) -> None:
        self.selected_player = None    # don't carry a selection over from another game
        self.show_jersey_errors = False
        self.refresh()
    
    @property
    def game(self) -> "Game":
        return self.app.current_game