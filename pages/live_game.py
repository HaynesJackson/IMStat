import customtkinter
from pathlib import Path
from PIL import Image
import os
from tkinter import messagebox
from typing import TYPE_CHECKING, Any, Callable, Optional
import random

from game import POSITIONS
from pages.game_setup import NameLabel, SELECTED_COLOR
from placeholder_names import PLACEHOLDER_NAMES

if TYPE_CHECKING:
    from app import App
    from game import Game
    from player import Player

PROJ_DIR: Path = Path(__file__).resolve().parent.parent
ASSETS_DIR: Path = PROJ_DIR / "assets"
NO_POSITION: str = "--"             # shown for players saved before position existed
STAT_COLS: dict[int, int] = {1: 60, 2: 60, 3: 60}    # on court P, R, A columns: min width in px
BOX_COLS: dict[int, int] = {1: 45, 2: 45, 3: 45, 4: 45, 5: 45, 6: 62, 7: 62, 8: 62}    # box score stat columns: min width in px
SUB_COLS: dict[int, int] = {1: 80, 2: 80}            # sub window number and position columns: min width in px

ACTION_DICT: dict[str, dict[str, int]] = {
    "made_2": {"points": 2, "fg2m": 1, "fg2a": 1},
    "missed_2": {"fg2a": 1},
    "made_3": {"points": 3, "fg3m": 1, "fg3a": 1},
    "missed_3": {"fg3a": 1},
    "made_ft": {"points": 1, "ftm" : 1, "fta": 1},
    "missed_ft": {"fta": 1},
    "assist": {"assists": 1},
    "rebound": {"rebounds": 1},
    "steal": {"steals": 1},
    "block": {"blocks": 1},
    "turnover": {"turnovers": 1},
    "foul": {"fouls": 1}
}


def configure_row_columns(frame: customtkinter.CTkFrame, cols: dict[int, int]) -> None:
    """Give a header and its rows the same column widths so they line up."""
    frame.grid_columnconfigure(0, weight=1)              # name column stretches
    for col, width in cols.items():
        frame.grid_columnconfigure(col, minsize=width)


class CourtRow(customtkinter.CTkFrame):
    """One of the five spots on the court. Built once, then show_player() changes who is in it."""
    def __init__(self, parent: customtkinter.CTkFrame, page: "LiveGamePage", slot: str) -> None:
        super().__init__(parent, border_width=2, border_color="black")
        self.page: "LiveGamePage" = page
        self.slot: str = slot
        configure_row_columns(self, STAT_COLS)

        self.name_label: NameLabel = NameLabel(self, name="(empty)", font=page.app.player_name_font)
        self.name_label.grid(row=0, column=0, padx=(15, 5), pady=12, sticky="ew")

        self.points_label: customtkinter.CTkLabel = self.create_stat_label(column=1)
        self.rebounds_label: customtkinter.CTkLabel = self.create_stat_label(column=2)
        self.assists_label: customtkinter.CTkLabel = self.create_stat_label(column=3)

        for widget in (self, self.name_label, self.points_label, self.rebounds_label, self.assists_label):
            widget.bind("<Button-1>", self.on_click)

    def create_stat_label(self, column: int) -> customtkinter.CTkLabel:
        label: customtkinter.CTkLabel = customtkinter.CTkLabel(self, text="0", font=self.page.app.player_other_font)
        label.grid(row=0, column=column, padx=5, pady=12)
        return label

    def show_player(self, player: Optional["Player"], selected: bool) -> None:
        self.name_label.set_name("(empty)" if player is None else f"{player.short_name} #{player.jersey.strip()}")
        self.configure(
            border_width=4 if selected else 2,
            border_color=SELECTED_COLOR if selected else "black"
        )
        stats = player.stats if player is not None else {}
        self.points_label.configure(
            text=stats.get("points", 0)
        )
        self.rebounds_label.configure(
            text=stats.get("rebounds", 0)
        )
        self.assists_label.configure(
            text=stats.get("assists", 0)
        )
    def on_click(self, event) -> None:
        self.page.on_court_click(self.slot)


class BoxScoreRow(customtkinter.CTkFrame):
    """One player's line in the box score."""
    def __init__(self, parent: customtkinter.CTkFrame, app: "App", player: "Player") -> None:
        super().__init__(parent, border_width=2, border_color="black")
        self.app: "App" = app
        self.player: "Player" = player
        configure_row_columns(self, BOX_COLS)
        
        NameLabel(
            self,
            name=f"{player.short_name} #{player.jersey.strip()}",
            font=app.player_other_font
        ).grid(row=0, column=0, padx=(15, 5), pady=6, sticky="ew")
        
        # refresh() fills these in
        self.points_label: customtkinter.CTkLabel = self.create_stat_label("0", column=1)
        self.rebounds_label: customtkinter.CTkLabel = self.create_stat_label("0", column=2)
        self.assists_label: customtkinter.CTkLabel = self.create_stat_label("0", column=3)
        self.blocks_label: customtkinter.CTkLabel = self.create_stat_label("0", column=4)
        self.steals_label: customtkinter.CTkLabel = self.create_stat_label("0", column=5)
        self.fg_label: customtkinter.CTkLabel = self.create_stat_label("0/0", column=6)
        self.fg3_label: customtkinter.CTkLabel = self.create_stat_label("0/0", column=7)
        self.ft_label: customtkinter.CTkLabel = self.create_stat_label("0/0", column=8)
        
        self.stat_labels: dict[str, customtkinter.CTkLabel] = {
            "points": self.points_label,
            "rebounds": self.rebounds_label,
            "assists": self.assists_label,
            "blocks": self.blocks_label,
            "steals": self.steals_label
        }
        
    def create_stat_label(self, text: str, column: int) -> customtkinter.CTkLabel:
        label: customtkinter.CTkLabel = customtkinter.CTkLabel(self, text=text, width=0, font=self.app.player_other_font)
        label.grid(row=0, column=column, pady=6)
        return label
    
    def refresh(self):
        stats = self.player.stats
        
        for stat, label in self.stat_labels.items():
            label.configure(text=stats[stat])
        
        self.fg_label.configure(text=f"{stats['fg2m'] + stats['fg3m']}/{stats['fg2a'] + stats['fg3a']}")
        self.fg3_label.configure(text=f"{stats['fg3m']}/{stats['fg3a']}")
        self.ft_label.configure(text=f"{stats['ftm']}/{stats['fta']}")

class SubRow(customtkinter.CTkFrame):
    """One bench player in the sub window."""
    def __init__(
        self,
        parent: customtkinter.CTkFrame,
        app: "App",
        player: "Player",
        on_pick: Callable[["Player"], None]
    ) -> None:
        super().__init__(parent, border_width=2, border_color="black")
        configure_row_columns(self, SUB_COLS)

        name: NameLabel = NameLabel(self, name=player.full_name, font=app.player_name_font)
        name.grid(row=0, column=0, padx=(15, 5), pady=8, sticky="ew")

        number: customtkinter.CTkLabel = customtkinter.CTkLabel(
            self,
            text=player.jersey.strip(),
            font=app.player_other_font
        )
        number.grid(row=0, column=1, padx=5, pady=8)

        position: customtkinter.CTkLabel = customtkinter.CTkLabel(
            self,
            text=player.position or NO_POSITION,
            font=app.player_other_font
        )
        position.grid(row=0, column=2, padx=5, pady=8)

        for widget in (self, name, number, position):
            widget.bind("<Button-1>", lambda event: on_pick(player))


class SubWindow(customtkinter.CTkToplevel):
    """Lists the bench. Clicking a player subs them in and closes the window."""
    def __init__(
        self,
        parent: customtkinter.CTkFrame,
        app: "App",
        subs: list["Player"],
        on_picked: Callable[["Player"], None]
    ) -> None:
        super().__init__(parent)
        self.on_picked: Callable[["Player"], None] = on_picked    # what to call with the player they chose
        self.title("Sub")
        self.geometry("520x720")
        self.transient(parent.winfo_toplevel())   # stay on top of the main window, no separate taskbar entry
        self.after(100, self.grab_set)
        self.grid_columnconfigure(0, weight=1)

        header: customtkinter.CTkFrame = customtkinter.CTkFrame(self, border_width=4, border_color="black")
        header.grid(row=0, column=0, sticky="ew", padx=15, pady=(15, 8))
        configure_row_columns(header, SUB_COLS)
        for col, text in enumerate(("NAME", "#", "POS")):
            customtkinter.CTkLabel(
                header,
                text=text,
                font=app.player_name_font
            ).grid(row=0, column=col, padx=(15, 5) if col == 0 else 5, pady=10, sticky="w" if col == 0 else "")

        for i, player in enumerate(subs, start=1):
            SubRow(self, app, player, on_pick=self.pick).grid(row=i, column=0, sticky="ew", padx=15, pady=(0, 6))

    def pick(self, player: "Player") -> None:
        self.destroy()
        self.on_picked(player)


class LiveGamePage(customtkinter.CTkFrame):
    def __init__(self, parent: customtkinter.CTkFrame, app: "App") -> None:
        super().__init__(parent)
        self.app: "App" = app
        self._tick_id: Optional[str] = None    # pending scoreboard_tick(), None = not ticking
        self.selected_slot: Optional[str] = None    # spot on the court that was clicked, None = nothing selected
        self.selected_action: Optional[str] = None  # action waiting for a player. Never set at the same time as selected_slot
        self.action_buttons: dict[str, customtkinter.CTkButton] = {}
        self.sub_window: Optional[SubWindow] = None
                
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
        topbar.grid_columnconfigure((0, 2), weight=1)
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

        live_game: None = customtkinter.CTkLabel(
            topbar, 
            text="Live-Game", 
            anchor="w", 
            compound="left", 
            font=self.app.value_font
            ).grid(row=0, column=1, pady=10, padx=10, sticky="w")

        self.end_game: customtkinter.CTkButton = customtkinter.CTkButton(
            topbar,
            text="END GAME",
            width=80,
            font=self.app.player_other_font,
            command=...    # stop game handler
        )
        self.end_game.grid(row=0, column=2, padx=20, pady=10, sticky="e")
        
    def create_main_section(self) -> None:
            main_section: customtkinter.CTkFrame = customtkinter.CTkFrame(
                self,
                height=600,
                fg_color="transparent"
            )
            main_section.grid(row=1, column=0, padx=0, pady=0, sticky="nsew")
            main_section.columnconfigure(0, weight=1)
            main_section.rowconfigure(0, weight=0, uniform="rows")
            main_section.rowconfigure(1, weight=1)
            
            self.create_scoreboard(master=main_section)
            
            game_section: customtkinter.CTkFrame = customtkinter.CTkFrame(main_section, fg_color="transparent")
            game_section.grid(row=1, column=0, sticky="nsew")
            game_section.columnconfigure((0, 1), weight=1, uniform="split")
            game_section.rowconfigure(0, weight=1)
            
            # each side splits its height on its own
            left_side: customtkinter.CTkFrame = customtkinter.CTkFrame(game_section, fg_color="transparent")
            left_side.grid(row=0, column=0, sticky="nsew")
            left_side.columnconfigure(0, weight=1)
            left_side.rowconfigure((0, 1), weight=1, uniform="split")
            
            right_side: customtkinter.CTkFrame = customtkinter.CTkFrame(game_section, fg_color="transparent")
            right_side.grid(row=0, column=1, sticky="nsew")
            right_side.columnconfigure(0, weight=1)
            # uniform keeps the split at exactly 2:1, so an outlined action button can't push things around
            right_side.rowconfigure(0, weight=2, uniform="split")
            right_side.rowconfigure(1, weight=1, uniform="split")
            
            self.create_on_court_section(master=left_side)
            self.create_box_score(master=left_side)
            self.create_dashboard_section(master=right_side)
            self.create_opponent_scoring(master=right_side)
            
    def create_box_score(self, master: customtkinter.CTkFrame) -> None:
        box_score_frame: customtkinter.CTkFrame = customtkinter.CTkFrame(master, fg_color="black")
        box_score_frame.grid(row=1, column=0, sticky="nsew", padx=(40, 20), pady=(10, 40))
        box_score_frame.columnconfigure(0, weight=1)
        box_score_frame.rowconfigure(2, weight=1)    # the player list
        
        customtkinter.CTkLabel(
            box_score_frame,
            text="BOX SCORE",
            font=self.app.title_font
        ).grid(row=0, column=0, sticky="w", padx=15, pady=15)
        
        header: customtkinter.CTkFrame = customtkinter.CTkFrame(box_score_frame, border_width=4, border_color="black")
        header.grid(row=1, column=0, sticky="ew", padx=(15, 31), pady=(0, 8))    # extra on the right for the scrollbar
        configure_row_columns(header, BOX_COLS)
        for col, text in enumerate(("PLAYER", "PTS", "REB", "AST", "BLK", "STL", "FG", "3PT", "FT")):
            customtkinter.CTkLabel(
                header,
                text=text,
                width=0,
                font=self.app.player_other_font
            ).grid(row=0, column=col, padx=(15, 5) if col == 0 else 0, pady=8, sticky="w" if col == 0 else "")
        
        self.box_score_list: customtkinter.CTkScrollableFrame = customtkinter.CTkScrollableFrame(
            box_score_frame,
            fg_color="black",
            corner_radius=0
        )
        self.box_score_list.grid(row=2, column=0, sticky="nsew", padx=(15, 15), pady=(0, 15))
        self.box_score_list.grid_columnconfigure(0, weight=1)
        self.box_score_list.bind_all("<MouseWheel>", self.on_box_score_wheel, add="+")
        self.box_rows: dict[int, BoxScoreRow] = {}    # player_id -> their row, filled by build_box_score()
        
    def on_box_score_wheel(self, event) -> None:
        canvas = self.box_score_list._parent_canvas
        # only scroll when the mouse is over the list, and there's more to see
        if str(event.widget).startswith(str(canvas)) and canvas.yview() != (0.0, 1.0):
            canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")
        
    def build_box_score(self) -> None:
        """Make a row for everyone playing tonight, starters and bench."""
        for row in self.box_rows.values():
            row.destroy()
        self.box_rows = {}
        
        for i, player in enumerate(self.game.playing):
            box_row: BoxScoreRow = BoxScoreRow(self.box_score_list, self.app, player)
            box_row.grid(row=i, column=0, sticky="ew", pady=(0, 6))
            self.box_rows[player.player_id] = box_row
            
    def create_opponent_scoring(self, master: customtkinter.CTkFrame) -> None:
        opponent_scoring_frame: customtkinter.CTkFrame = customtkinter.CTkFrame(
            master=master,
            fg_color="black"
        )
        opponent_scoring_frame.grid(row=1, column=0, sticky="nsew", padx=(20, 40), pady=(10, 40))
        opponent_scoring_frame.columnconfigure((0, 1, 2), weight=1, uniform="points")
        opponent_scoring_frame.rowconfigure(1, weight=1)
        
        customtkinter.CTkLabel(
            opponent_scoring_frame,
            text="AWAY",
            font=self.app.title_font
        ).grid(row=0, column=0, columnspan=3, sticky="w", padx=15, pady=15)
        
        self.opp_1_button: customtkinter.CTkButton = self.create_opponent_button(opponent_scoring_frame, "+1", column=0, points=1)
        self.opp_2_button: customtkinter.CTkButton = self.create_opponent_button(opponent_scoring_frame, "+2", column=1, points=2)
        self.opp_3_button: customtkinter.CTkButton = self.create_opponent_button(opponent_scoring_frame, "+3", column=2, points=3)
        
    def create_opponent_button(self, master: customtkinter.CTkFrame, text: str, column: int, points: int) -> customtkinter.CTkButton:
        button: customtkinter.CTkButton = customtkinter.CTkButton(master, text=text, width=80, font=self.app.value_font, command=lambda: self.on_opp_click(points))
        button.grid(row=1, column=column, padx=6, pady=(0, 12), sticky="nsew")
        return button
            
    def create_on_court_section(self, master: customtkinter.CTkFrame) -> None:
        on_court_frame: customtkinter.CTkFrame = customtkinter.CTkFrame(master, fg_color="black")
        on_court_frame.grid(row=0, column=0, sticky="nsew", padx=(40, 20), pady=(40, 10))
        on_court_frame.columnconfigure(0, weight=1)
        
        customtkinter.CTkLabel(
            on_court_frame,
            text="ON COURT",
            font=self.app.title_font
        ).grid(row=0, column=0, sticky="w", padx=15, pady=15)
        
        self.sub_button: customtkinter.CTkButton = customtkinter.CTkButton(
            on_court_frame,
            text="Sub",
            width=100,
            state="disabled",    # refresh_on_court() turns it on once someone is selected
            font=self.app.player_other_font,
            command=self.open_sub_window
        )
        self.sub_button.grid(row=0, column=1, sticky="e", padx=15, pady=15)
        
        header: customtkinter.CTkFrame = customtkinter.CTkFrame(on_court_frame, border_width=4, border_color="black")
        header.grid(row=1, column=0, columnspan=2, sticky="ew", padx=15, pady=(0, 8))
        configure_row_columns(header, STAT_COLS)
        for col, text in enumerate(("PLAYER", "PTS", "REB", "AST")):
            customtkinter.CTkLabel(
                header,
                text=text,
                font=self.app.player_name_font
            ).grid(row=0, column=col, padx=(15, 15) if col == 0 else (5, 10), pady=10, sticky="w" if col == 0 else "")
        
        self.court_rows: dict[str, CourtRow] = {}
        for i, slot in enumerate(POSITIONS):
            court_row: CourtRow = CourtRow(on_court_frame, self, slot)
            court_row.grid(row=i + 2, column=0, columnspan=2, sticky="ew", padx=15, pady=(0, 6))
            self.court_rows[slot] = court_row
        
    def create_dashboard_section(self, master: customtkinter.CTkFrame) -> None:
        dashboard: customtkinter.CTkFrame = customtkinter.CTkFrame(master, fg_color="black")
        dashboard.grid(row=0, column=0, sticky="nsew", padx=(20, 40), pady=(40, 10))
        dashboard.columnconfigure((0, 1), weight=1, uniform="actions")
        dashboard.rowconfigure((1, 2, 4, 5, 6, 7), weight=1, uniform="actions")    # every row but the headers
        
        self.create_dashboard_header(dashboard, text="FG", row=0)
        self.undo_button: customtkinter.CTkButton = customtkinter.CTkButton(
            dashboard,
            text="Undo",
            width=100,
            state="disabled",    # refresh_actions() turns it on once there's something to undo
            font=self.app.player_other_font,
            command=self.undo_last_action
        )
        self.undo_button.grid(row=0, column=1, sticky="e", padx=10, pady=15)
        
        self.made_2_button: customtkinter.CTkButton = self.create_action_button(dashboard, "2PT Made", "made_2", row=1, column=0)
        self.missed_2_button: customtkinter.CTkButton = self.create_action_button(dashboard, "2PT Missed", "missed_2", row=1, column=1)
        self.made_3_button: customtkinter.CTkButton = self.create_action_button(dashboard, "3PT Made", "made_3", row=2, column=0)
        self.missed_3_button: customtkinter.CTkButton = self.create_action_button(dashboard, "3PT Missed", "missed_3", row=2, column=1)
        
        self.create_dashboard_header(dashboard, text="FT", row=3)

        self.made_ft_button: customtkinter.CTkButton = self.create_action_button(dashboard, "FT Made", "made_ft", row=4, column=0)
        self.missed_ft_button: customtkinter.CTkButton = self.create_action_button(dashboard, "FT Missed", "missed_ft", row=4, column=1)
        
        self.assist_button: customtkinter.CTkButton = self.create_action_button(dashboard, "Assist", "assist", row=5, column=0)
        self.rebound_button: customtkinter.CTkButton = self.create_action_button(dashboard, "Rebound", "rebound", row=5, column=1)
        self.steal_button: customtkinter.CTkButton = self.create_action_button(dashboard, "Steal", "steal", row=6, column=0)
        self.block_button: customtkinter.CTkButton = self.create_action_button(dashboard, "Block", "block", row=6, column=1)
        self.turnover_button: customtkinter.CTkButton = self.create_action_button(dashboard, "Turnover", "turnover", row=7, column=0)
        self.foul_button: customtkinter.CTkButton = self.create_action_button(dashboard, "Foul", "foul", row=7, column=1)
        
    def create_dashboard_header(self, master: customtkinter.CTkFrame, text: str, row: int) -> None:
        customtkinter.CTkLabel(
            master,
            text=text,
            font=self.app.title_font
        ).grid(row=row, column=0, columnspan=2, padx=15, pady=(15, 5))
        
    def create_action_button(
        self,
        master: customtkinter.CTkFrame,
        text: str,
        action: str,
        row: int,
        column: int
    ) -> customtkinter.CTkButton:
        button: customtkinter.CTkButton = customtkinter.CTkButton(
            master,
            text=text,
            font=self.app.value_font,
            border_color=SELECTED_COLOR,    # only shows when refresh_actions() gives it a width
            command=lambda: self.on_action_click(action)
        )
        button.grid(row=row, column=column, padx=10, pady=6, sticky="nsew")
        self.action_buttons[action] = button
        return button
        
    @property
    def selected_player(self) -> Optional["Player"]:
        """Who is selected on the court, None if nobody is or the spot is empty."""
        return None if self.selected_slot is None else self.game.on_court[self.selected_slot]
        
    def refresh_on_court(self) -> None:
        """Update the on court rows and the sub button to match the current game."""
        for slot, player in self.game.on_court.items():
            self.court_rows[slot].show_player(player, selected=slot == self.selected_slot)
        
        can_sub: bool = self.selected_slot is not None and len(self.game.subs) > 0
        self.sub_button.configure(state="normal" if can_sub else "disabled")
        
    def refresh_actions(self) -> None:
        """Outline the action that is waiting for a player, and update the undo button."""
        for action, button in self.action_buttons.items():
            button.configure(border_width=4 if action == self.selected_action else 0)
        
        self.undo_button.configure(state="normal" if self.game.actions else "disabled")
        
    def refresh_box_score(self) -> None:
        for row in self.box_rows.values():
            row.refresh()
        
    def on_court_click(self, slot: str) -> None:
        """Finish the waiting action with this player, or select this spot if there isn't one.
        
        Clicking a selected spot again deselects it, clicking another one moves the selection.
        """
        if self.selected_action is not None:
            player: Optional["Player"] = self.game.on_court[slot]
            if player is not None:    # an empty spot can't do anything, keep waiting
                self.finish_action(player, self.selected_action)
            return
        
        self.selected_slot = None if slot == self.selected_slot else slot
        self.refresh_on_court()
        
    def on_action_click(self, action: str) -> None:
        """Do this action for the selected player, or wait for a player if there isn't one.
        
        Clicking a waiting action again cancels it, clicking another one switches to it.
        """
        if self.selected_player is not None:
            self.finish_action(self.selected_player, action)
            return
        
        self.selected_action = None if action == self.selected_action else action
        self.selected_slot = None    # an empty spot might be selected
        self.refresh_on_court()
        self.refresh_actions()
        
    def finish_action(self, player: "Player", action: str) -> None:
        """Both a player and an action were picked, in either order."""
        self.selected_slot = None
        self.selected_action = None
        if self.record_action(player, action, 1):
            self.game.actions.append((player, action))
        self.refresh_on_court()
        self.refresh_actions()
        self.refresh_box_score()
        
    def on_opp_click(self, points: int) -> None:
        self.record_opp_score(points)
        self.game.actions.append((None, points))
        self.refresh_actions()
        
    def undo_last_action(self) -> None:
        """Take back the newest action. Can be clicked again to keep going back."""
        player, action = self.game.actions[-1]
        if player is None:
            self.record_opp_score(-action)
            self.game.actions.pop()
        elif self.record_action(player, action, -1):
            self.game.actions.pop()
        self.refresh_on_court()
        self.refresh_actions()
        self.refresh_box_score()
        
    def record_action(self, player: "Player", action: str, sign: int) -> bool:
        """Save the stat and update our score. action is a key of action_buttons, like "made_2" or "foul".
    
        sign is 1 to record it or -1 to undo it, so multiply every amount by it (points: 3 * sign).
        """
        action_dict = ACTION_DICT[action]
        
        if not self.app.record_stat(
                player=player,
                stats={stat: amt * sign for stat, amt in ACTION_DICT[action].items()}
            ): return False
        else:
            self.game.our_score += (action_dict.get("points", 0) * sign)
            self.app.update_score()
            return True
    
    def record_opp_score(self, points):
        self.game.opp_score = max(self.game.opp_score + points, 0)
        self.app.update_score()
        
    def open_sub_window(self) -> None:
        if self.sub_window is not None and self.sub_window.winfo_exists():    # double click, already open
            return
        
        slot: str = self.selected_slot
        self.sub_window = SubWindow(
            self,
            self.app,
            subs=sorted(self.game.subs, key=lambda player: player.full_name.lower()),
            on_picked=lambda player: self.sub_in(slot, player)
        )
        
    def sub_in(self, slot: str, player: "Player") -> None:
        self.game.sub_in(slot, player)
        self.selected_slot = None
        self.refresh_on_court()
        
    def on_show(self) -> None:
        self.selected_slot = None    # don't carry a selection over from another game
        self.selected_action = None
        self.build_box_score()
        self.refresh_on_court()
        self.refresh_actions()
        self.refresh_box_score()
        if self._tick_id is None:    # don't start a second loop
            self.scoreboard_tick()

    def on_hide(self) -> None:
        if self._tick_id is not None:
            self.after_cancel(self._tick_id)
            self._tick_id = None

    def scoreboard_tick(self) -> None:
        """Updates scoreboard with a 200ms delay"""
        if self.game is not None:
            mins, secs = divmod(int(self.game.elapsed()), 60)
            self.clock_label.configure(text=f"{mins:02d}:{secs:02d}")
            
            self.our_score_label.configure(text=f"{self.game.our_score:02d}")
            self.opp_score_label.configure(text=f"{self.game.opp_score:02d}")
            
        self._tick_id = self.after(200, self.scoreboard_tick)
            
    def create_scoreboard(self, master) -> None:
        scoreboard: customtkinter.CTkFrame = customtkinter.CTkFrame(
            master=master,
            fg_color="grey"
        )
        scoreboard.grid(row=0, column=0, padx=0, pady=0, sticky="ew")
        scoreboard.columnconfigure((0, 1, 2, 3, 4, 5, 6), weight=1, uniform="cols")
        
        self.home_label: customtkinter.CTkLabel = customtkinter.CTkLabel(
            master=scoreboard,
            text="HOME",
            fg_color="black",
            text_color="white",
            font=self.app.scoreboard_letter_font
        )
        self.home_label.grid(row=0, column=0, padx=(10, 5), pady=0, sticky="e")
        
        self.our_score_label: customtkinter.CTkLabel = customtkinter.CTkLabel(
            master=scoreboard,
            text="00",
            fg_color="black",
            text_color="orange",
            font=self.app.scoreboard_number_font
        )
        self.our_score_label.grid(row=0, column=1, padx=(5, 5), pady=0, sticky="w")
        
        self.play_button: customtkinter.CTkButton = customtkinter.CTkButton(
            master=scoreboard,
            text="▶",
            fg_color="white",
            text_color="black",
            border_color="black",
            border_width=2,
            command=lambda: self.game.start_clock()
        )
        self.play_button.grid(row=0, column=2, padx=5, pady=0)     
           
        self.clock_label: customtkinter.CTkLabel = customtkinter.CTkLabel(
            master=scoreboard,
            text="00:00",
            font=self.app.scoreboard_number_font,
            fg_color="black" # will need to be changed, styling is bad lol
        )
        self.clock_label.grid(row=0, column=3, padx=10, pady=0)
        
        self.pause_button: customtkinter.CTkButton = customtkinter.CTkButton(
            master=scoreboard,
            text="⏸︎",
            fg_color="white",
            text_color="black",
            border_color="black",
            border_width=2,
            command=lambda: self.game.stop_clock()
        )
        self.pause_button.grid(row=0, column=4, padx=5, pady=0)
        
        self.opp_score_label: customtkinter.CTkLabel = customtkinter.CTkLabel(
            master=scoreboard,
            text="00",
            fg_color="black",
            text_color="orange",
            font=self.app.scoreboard_number_font
        )
        self.opp_score_label.grid(row=0, column=5, padx=(5, 5), pady=0, sticky="e")
        
        self.away_label: customtkinter.CTkLabel = customtkinter.CTkLabel(
            master=scoreboard,
            text="AWAY",
            fg_color="black",
            text_color="white",
            font=self.app.scoreboard_letter_font
        )
        self.away_label.grid(row=0, column=6, padx=(5, 10), pady=0, sticky="w")
        
        
        
        
        
        
        
    @property
    def game(self) -> "Game":
        return self.app.current_game