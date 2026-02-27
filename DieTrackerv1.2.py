import sys
import csv
import datetime
import threading
import os

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton, QLineEdit,
    QVBoxLayout, QGridLayout, QFrame, QHBoxLayout, QStackedWidget
)
from PySide6.QtCore import Qt, QTimer

# Global version string computed from the filename
VERSION_STR = os.path.basename(__file__).replace("dietracker", "").replace(".py", "")


# Main menu page with big, gray buttons for Tracker and Analysis
class MainMenuWidget(QWidget):
    def __init__(self, switch_to_tracker, switch_to_analysis, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet("background-color: black;")

        layout = QVBoxLayout(self)

        # Title label
        title_label = QLabel(f"{VERSION_STR} ELIJAH ARULANDU")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("font: bold 24pt 'Courier'; color: yellow;")
        layout.addWidget(title_label)

        # Main menu label
        main_menu_label = QLabel("Main Menu")
        main_menu_label.setAlignment(Qt.AlignCenter)
        main_menu_label.setStyleSheet("font: bold 60pt 'Courier'; color: white;")
        layout.addWidget(main_menu_label)

        # Big, gray Tracker button
        btn_tracker = QPushButton("Tracker")
        btn_tracker.setStyleSheet(
            "background-color: gray; color: white; font: bold 24pt 'Courier'; padding: 20px;"
        )
        btn_tracker.clicked.connect(switch_to_tracker)
        layout.addWidget(btn_tracker, 0, Qt.AlignCenter)

        # Big, gray Analysis button
        btn_analysis = QPushButton("Analysis")
        btn_analysis.setStyleSheet(
            "background-color: gray; color: white; font: bold 24pt 'Courier'; padding: 20px;"
        )
        btn_analysis.clicked.connect(switch_to_analysis)
        layout.addWidget(btn_analysis, 0, Qt.AlignCenter)


# Analysis page
class AnalysisWidget(QWidget):
    def __init__(self, switch_to_main, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background-color: black;")
        layout = QVBoxLayout(self)

        analysis_label = QLabel("Analysis")
        analysis_label.setStyleSheet("font: bold 24pt 'Courier'; color: white;")
        analysis_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(analysis_label)
        layout.addStretch()

        btn_main_menu = QPushButton("Main Menu")
        btn_main_menu.setStyleSheet("background-color: gray; color: white; font: 12pt 'Courier';")
        btn_main_menu.clicked.connect(switch_to_main)
        layout.addWidget(btn_main_menu, 0, Qt.AlignCenter)
        layout.addStretch()


# Tracker page (manages match tracking and statistics)
class TrackerWidget(QWidget):
    def __init__(self, switch_to_main):
        super().__init__()
        self.setWindowTitle(f"Die Tracker {VERSION_STR} ELIJAH ARULANDU")
        self.resize(1200, 900)

        # Current play selections and game file info
        self.selections = {
            "Throwing Player": "",
            "Throw Class": "",
            "Throw Result": "",
            "Defending Player": "",
            "Defending Class": "",
            "Defending Result": "",
            "FIFA": ""
        }
        self.game_filename = None

        # Store all move data in memory
        self.play_data = []  # Each move (a list of data) is appended here

        # Timers for temporary messages
        self.label_two_color_timer = None
        self.label_two_color_original_style = ""
        self.label_rainbow_timer = None
        self.label_rainbow_original_style = ""
        self.rainbow_colors = [
            "#FF0000", "#FF7F00", "#FFFF00", "#00FF00", "#0000FF", "#4B0082", "#8F00FF"
        ]

        # Date/time display
        self.datetime_label = QLabel()
        self.datetime_label.setStyleSheet("font: 10pt 'Courier'; color: white;")
        self.datetime_timer = QTimer()
        self.datetime_timer.timeout.connect(self.update_datetime)
        self.datetime_timer.start(1000)

        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet("background-color: black;")

        # Player and team data
        self.player_names = {}
        self.player_stats = {
            i: {
                "name": f"Player{i}",
                "throws": 0,
                "hits": 0,
                "misses": 0.0,
                "catches": 0.0,
                "tableHits": 0,
                "lineHits": 0,
                "score": 0,
                "aura": 0,
                "fifa_attempts": 0,
                "fifa_success": 0
            }
            for i in range(1, 5)
        }
        # Team "score" fields removed; we'll compute sums on the fly:
        self.team_stats = {
            1: {"name": "Team 1", "players": [1, 2]},
            2: {"name": "Team 2", "players": [3, 4]}
        }
        self.team_name_edits = {}

        # Main layout and styling
        self.main_layout = QVBoxLayout(self)
        top_bar = QHBoxLayout()
        top_bar.addWidget(self.datetime_label, 0, Qt.AlignLeft)
        self.app_title_label = QLabel(f"{VERSION_STR} ELIJAH ARULANDU")
        self.app_title_label.setStyleSheet("font: bold 18pt 'Courier'; color: yellow;")
        self.app_title_label.setAlignment(Qt.AlignCenter)
        top_bar.addStretch(1)
        top_bar.addWidget(self.app_title_label, 0, Qt.AlignCenter)
        top_bar.addStretch(1)
        self.main_layout.addLayout(top_bar)

        # Status and temporary message labels
        self.status_label = QLabel("")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.temp_msg_label = QLabel("")
        self.temp_msg_label.setStyleSheet("font: 12pt 'Courier';")

        # Build UI sections
        self.setup_name_inputs()
        self.main_layout.addWidget(self.temp_msg_label, alignment=Qt.AlignCenter)
        self.main_layout.addWidget(self.status_label)
        self.setup_action_buttons(switch_to_main)

        self.stats_label = QLabel("")
        self.stats_label.setAlignment(Qt.AlignCenter)
        self.stats_label.setStyleSheet("font: 10pt 'Courier';")
        self.main_layout.addWidget(self.stats_label)
        self.update_stats_display()

        self.setStyleSheet("""
            QWidget { background-color: black; color: white; font-family: 'Courier'; }
            QLineEdit { background-color: white; color: black; }
            QPushButton { font: bold 10pt 'Courier'; border: 3px solid #333; padding: 6px; }
            QLabel { font: 10pt 'Courier'; }
        """)

    def update_datetime(self):
        self.datetime_label.setText(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def setup_name_inputs(self):
        grid = QGridLayout()
        # Player names
        for i in range(1, 5):
            lbl = QLabel(f"Player {i} Name:")
            lbl.setAlignment(Qt.AlignCenter)
            edit = QLineEdit(f"Player{i}")
            self.player_names[i] = edit
            self.player_stats[i]["name"] = f"Player{i}"
            edit.textChanged.connect(lambda text, num=i: self.update_player_name(num, text))
            grid.addWidget(lbl, 0, i - 1)
            grid.addWidget(edit, 1, i - 1)
        # Team names, match title, and arena
        lbl_t1 = QLabel("Team 1 Name:")
        lbl_t1.setAlignment(Qt.AlignCenter)
        t1_edit = QLineEdit("Team 1")
        self.team_name_edits[1] = t1_edit
        t1_edit.textChanged.connect(lambda txt: self.update_team_name(1, txt))
        grid.addWidget(lbl_t1, 2, 0)
        grid.addWidget(t1_edit, 3, 0)

        lbl_match = QLabel("Match Title:")
        lbl_match.setAlignment(Qt.AlignCenter)
        self.match_edit = QLineEdit("Finals")
        grid.addWidget(lbl_match, 2, 1)
        grid.addWidget(self.match_edit, 3, 1)

        lbl_arena = QLabel("Arena:")
        lbl_arena.setAlignment(Qt.AlignCenter)
        self.arena_edit = QLineEdit("The Grand Dome")
        grid.addWidget(lbl_arena, 2, 2)
        grid.addWidget(self.arena_edit, 3, 2)

        lbl_t2 = QLabel("Team 2 Name:")
        lbl_t2.setAlignment(Qt.AlignCenter)
        t2_edit = QLineEdit("Team 2")
        self.team_name_edits[2] = t2_edit
        t2_edit.textChanged.connect(lambda txt: self.update_team_name(2, txt))
        grid.addWidget(lbl_t2, 2, 3)
        grid.addWidget(t2_edit, 3, 3)

        start_match_button = QPushButton("Start Match")
        start_match_button.setStyleSheet("background-color: green; color: black;")
        start_match_button.clicked.connect(self.start_match)
        grid.addWidget(start_match_button, 4, 0, 1, 2)

        # The CSV button now writes all stored moves from self.play_data to file
        csv_button = QPushButton("Create CSV File")
        csv_button.clicked.connect(self.create_csv_file)
        grid.addWidget(csv_button, 4, 2, 1, 2)

        self.main_layout.addLayout(grid)

    def start_match(self):
        # Build and display a match start message
        t1 = self.team_stats[1]['name']
        t2 = self.team_stats[2]['name']
        p1 = self.player_stats[1]['name']
        p2 = self.player_stats[2]['name']
        p3 = self.player_stats[3]['name']
        p4 = self.player_stats[4]['name']
        arena_name = self.arena_edit.text()
        match_title = self.match_edit.text()
        msg = (f"{p1} and {p2} as Team {t1} Versus "
               f"{p3} and {p4} as Team {t2} at the legendary {arena_name} Arena "
               f"for the {match_title} Match")
        print(msg)
        self.show_temp_message_two_colors(msg, duration=10000, interval=500)

    def show_temp_message_two_colors(self, msg, duration=10000, interval=500):
        if self.label_two_color_timer:
            self.label_two_color_timer.stop()
            self.temp_msg_label.setStyleSheet(self.label_two_color_original_style)
        self.label_two_color_original_style = self.temp_msg_label.styleSheet()
        self.temp_msg_label.setText(msg)
        color1, color2 = "white", "yellow"
        color_state = {"toggle": True}
        self.label_two_color_timer = QTimer()
        self.label_two_color_timer.setInterval(interval)
        self.label_two_color_timer.timeout.connect(
            lambda: (
                self.temp_msg_label.setStyleSheet(
                    f"font: 12pt 'Courier'; color: {color1 if color_state['toggle'] else color2};"
                ),
                color_state.update({"toggle": not color_state["toggle"]})
            )
        )
        self.label_two_color_timer.start()
        QTimer.singleShot(duration, self.stop_two_color_cycle_for_label)

    def stop_two_color_cycle_for_label(self):
        if self.label_two_color_timer:
            self.label_two_color_timer.stop()
            self.label_two_color_timer = None
        self.temp_msg_label.setText("")
        self.temp_msg_label.setStyleSheet(self.label_two_color_original_style)

    def setup_action_buttons(self, switch_to_main):
        grid = QGridLayout()
        grid.setVerticalSpacing(10)
        grid.setHorizontalSpacing(10)
        headers = [
            ("Throwing Player", 0),
            ("Throw Class", 1),
            ("Throw Result", 2),
            ("Defending Player", 3),
            ("Defending Class", 4),
            ("Defending Result", 5),
            ("FIFA", 6),
            ("PRINT/CLEAR", 7),
        ]
        header_style = "font: bold 12pt 'Courier';"
        for text, col in headers:
            lbl = QLabel(text)
            lbl.setStyleSheet(header_style)
            lbl.setAlignment(Qt.AlignCenter)
            grid.addWidget(lbl, 0, col)

        # Throwing Player buttons
        for i in range(1, 5):
            btn = QPushButton(self.player_names[i].text())
            self.player_names[i].textChanged.connect(lambda txt, b=btn: b.setText(txt))
            btn.clicked.connect(lambda _, num=i: self.log_action("Throwing Player", f"{self.player_names[num].text()} {num}"))
            grid.addWidget(btn, i, 0)

        # Throw Class buttons
        hit_btn = QPushButton("Hit")
        hit_btn.setStyleSheet("background-color: green; color: black; font: bold 10pt 'Courier';")
        hit_btn.clicked.connect(lambda: self.log_action("Throw Class", "Hit"))
        grid.addWidget(hit_btn, 1, 1)
        nohit_btn = QPushButton("No Hit")
        nohit_btn.setStyleSheet("background-color: red; color: black; font: bold 10pt 'Courier';")
        nohit_btn.clicked.connect(lambda: self.log_action("Throw Class", "No Hit"))
        grid.addWidget(nohit_btn, 10, 1)

        # Throw Result buttons with auto‑class selection
        positive_throw_results = {"Caught", "Table", "Line", "Point +1", "Edge +1", "Goal +2", "Cup +2", "Sink +5"}
        negative_throw_results = {"Short", "Long", "Side"}
        throw_results = [
            ("Caught", 1), ("Table", 2), ("Line", 3), ("Point +1", 4),
            ("Edge +1", 5), ("Goal +2", 6), ("Cup +2", 7), ("Sink +5", 8),
            ("Short", 10), ("Long", 11), ("Side", 12),
        ]
        for label, row_ in throw_results:
            btn = QPushButton(label)
            btn.clicked.connect(lambda _, l=label, pos=positive_throw_results, neg=negative_throw_results:
                                  self.handle_throw_result(l, pos, neg))
            grid.addWidget(btn, row_, 2)

        # Defending Player buttons
        for i in range(1, 5):
            btn = QPushButton(self.player_names[i].text())
            self.player_names[i].textChanged.connect(lambda txt, b=btn: b.setText(txt))
            btn.clicked.connect(lambda _, num=i: self.log_action("Defending Player", f"{self.player_names[num].text()} {num}"))
            grid.addWidget(btn, i, 3)
        # TEAM button for Defending Player
        team_btn = QPushButton("TEAM")
        team_btn.setStyleSheet("border: 3px solid #333; background-color: red; color: black;")
        team_btn.clicked.connect(lambda: self.log_action("Defending Player", "TEAM"))
        grid.addWidget(team_btn, 5, 3)

        # Defending Class buttons
        catch_btn = QPushButton("Catch")
        catch_btn.setStyleSheet("background-color: green; color: black; font: bold 10pt 'Courier';")
        catch_btn.clicked.connect(lambda: self.log_action("Defending Class", "Catch"))
        grid.addWidget(catch_btn, 1, 4)
        nocatch_btn = QPushButton("No Catch")
        nocatch_btn.setStyleSheet("background-color: red; color: black; font: bold 10pt 'Courier';")
        nocatch_btn.clicked.connect(lambda: self.log_action("Defending Class", "Fail"))
        grid.addWidget(nocatch_btn, 4, 4)

        # Defending Result buttons with auto‑class selection
        positive_defending_results = {"Aura", "No Aura"}
        negative_defending_results = {"Drop", "Miss", "2hands"}
        defending_results = [
            ("Aura", 1, "border: 3px solid blue; background-color: blue; color: black;"),
            ("No Aura", 2, ""),
            ("Drop", 4, ""),
            ("Miss", 5, ""),
            ("2hands", 6, ""),
        ]
        for label, row_, style in defending_results:
            btn = QPushButton(label)
            if style:
                btn.setStyleSheet(style)
            btn.clicked.connect(lambda _, l=label, pos=positive_defending_results, neg=negative_defending_results:
                                  self.handle_defending_result(l, pos, neg))
            grid.addWidget(btn, row_, 5)

        # --- FIFA buttons ---
        fifa_buttons = [
            ("Catch", 1, "border: 3px solid #333; background-color: green; color: black;"),
            ("Catch +1", 2, "border: 3px solid #333; background-color: green; color: black;"),
            ("Kick", 3, "border: 3px solid #333; background-color: green; color: black;"),
            ("No Catch", 4, "border: 3px solid #333; background-color: red; color: black;"),
            ("Bad Kick", 5, "border: 3px solid #333; background-color: red; color: black;"),
            ("No Fifa Attempted", 6, "border: 3px solid #333;")
        ]
        for label, row_, style in fifa_buttons:
            btn = QPushButton(label)
            if style:
                btn.setStyleSheet(style)
            btn.clicked.connect(lambda _, l=label: self.log_action("FIFA", l))
            grid.addWidget(btn, row_, 6)

        # PRINT/CLEAR and navigation buttons
        print_btn = QPushButton("PRINT")
        print_btn.setStyleSheet("background-color: yellow; color: black;")
        print_btn.clicked.connect(self.print_statement)
        grid.addWidget(print_btn, 1, 7)
        clear_btn = QPushButton("CLEAR")
        clear_btn.setStyleSheet("background-color: orange; color: black;")
        clear_btn.clicked.connect(self.clear_selections)
        grid.addWidget(clear_btn, 2, 7)
        main_menu_btn = QPushButton("Main Menu")
        main_menu_btn.setStyleSheet("background-color: gray; color: white;")
        main_menu_btn.clicked.connect(switch_to_main)
        grid.addWidget(main_menu_btn, 3, 7)

        # Team win buttons
        self.team1_win_button = QPushButton(f"{self.team_stats[1]['name']} WIN")
        self.team1_win_button.setStyleSheet("background-color: blue; color: white; border: 3px solid red;")
        self.team_name_edits[1].textChanged.connect(lambda txt: self.team1_win_button.setText(f"{txt} WIN"))
        self.team1_win_button.clicked.connect(lambda: self.team_win_clicked(self.team_stats[1]['name']))
        grid.addWidget(self.team1_win_button, 7, 7)

        self.team2_win_button = QPushButton(f"{self.team_stats[2]['name']} WIN")
        self.team2_win_button.setStyleSheet("background-color: blue; color: white; border: 3px solid red;")
        self.team_name_edits[2].textChanged.connect(lambda txt: self.team2_win_button.setText(f"{txt} WIN"))
        self.team2_win_button.clicked.connect(lambda: self.team_win_clicked(self.team_stats[2]['name']))
        grid.addWidget(self.team2_win_button, 8, 7)

        self.final_data_button = QPushButton("Print Final Player Data")
        self.final_data_button.setStyleSheet("background-color: gray; color: white;")
        grid.addWidget(self.final_data_button, 10, 7)

        wrapper = QFrame()
        wrapper.setLayout(grid)
        self.main_layout.addWidget(wrapper)

    def handle_throw_result(self, result_label, pos_set, neg_set):
        if not self.selections.get("Throw Class"):
            if result_label in pos_set:
                self.log_action("Throw Class", "Hit")
            elif result_label in neg_set:
                self.log_action("Throw Class", "No Hit")
        self.log_action("Throw Result", result_label)

    def handle_defending_result(self, result_label, pos_set, neg_set):
        if not self.selections.get("Defending Class"):
            if result_label in pos_set:
                self.log_action("Defending Class", "Catch")
            elif result_label in neg_set:
                self.log_action("Defending Class", "Fail")
        self.log_action("Defending Result", result_label)

    def team_win_clicked(self, team_name):
        msg = f"{team_name} WINS!"
        self.show_temp_message_with_rainbow(msg, duration=30000, interval=500)

    def show_temp_message_with_rainbow(self, msg, duration=30000, interval=500):
        if self.label_rainbow_timer:
            self.label_rainbow_timer.stop()
            self.temp_msg_label.setStyleSheet(self.label_rainbow_original_style)
        self.label_rainbow_original_style = self.temp_msg_label.styleSheet()
        self.temp_msg_label.setText(msg)
        self.label_rainbow_timer = QTimer()
        self.label_rainbow_timer.setInterval(interval)
        color_index = {"idx": 0}
        self.label_rainbow_timer.timeout.connect(lambda: (
            self.temp_msg_label.setStyleSheet(f"font: 12pt 'Courier'; color: {self.rainbow_colors[color_index['idx']]};"),
            color_index.update({"idx": (color_index["idx"] + 1) % len(self.rainbow_colors)})
        ))
        self.label_rainbow_timer.start()
        QTimer.singleShot(duration, self.stop_rainbow_cycle_for_label)

    def stop_rainbow_cycle_for_label(self):
        if self.label_rainbow_timer:
            self.label_rainbow_timer.stop()
            self.label_rainbow_timer = None
        self.temp_msg_label.setStyleSheet(self.label_rainbow_original_style)
        self.temp_msg_label.setText("")

    def update_player_name(self, player_num, new_name):
        self.player_stats[player_num]["name"] = new_name
        self.update_stats_display()

    def update_team_name(self, team_id, new_name):
        self.team_stats[team_id]["name"] = new_name
        self.update_stats_display()

    def log_action(self, category, action):
        self.selections[category] = action
        self.update_status()

    def update_status(self):
        items = [f"{k}: {v}" for k, v in self.selections.items() if v]
        self.status_label.setText(" | ".join(items))

    def show_temp_message(self, msg, delay=500):
        self.temp_msg_label.setText(msg)
        QTimer.singleShot(delay, lambda: self.temp_msg_label.setText(""))

    def create_csv_file(self):
        """Write all stored moves (self.play_data) to a CSV file."""
        if not self.play_data:
            self.show_temp_message("No move data to write.", delay=2000)
            return
        now = datetime.datetime.now()
        date_str = now.strftime("%d_%m_%Y")
        time_str = now.strftime("%H-%M")
        p1 = self.player_names[1].text().replace(" ", "")
        p2 = self.player_names[2].text().replace(" ", "")
        p3 = self.player_names[3].text().replace(" ", "")
        p4 = self.player_names[4].text().replace(" ", "")
        self.game_filename = f"{p1}{p2}{p3}{p4}_{date_str}_{time_str}.csv"
        with open(self.game_filename, "w", newline="") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow([
                "Throwing Player", "Throw Class", "Throw Result",
                "Defending Player", "Defending Class", "Defending Result",
                "FIFA"
            ])
            for row in self.play_data:
                writer.writerow(row)
        self.show_temp_message(f"CSV file created: {self.game_filename}", delay=5000)

    def print_statement(self):
        thrower = self.selections["Throwing Player"] or "X"
        throw_class = self.selections["Throw Class"] or "X"
        throw_result = self.selections["Throw Result"] or "X"
        defender = self.selections["Defending Player"] or "X"
        def_class = self.selections["Defending Class"] or "X"
        def_result = self.selections["Defending Result"] or "X"
        fifa = self.selections["FIFA"] or "X"
        output = (f"Thrower {thrower}, {throw_class}, {throw_result}, "
                  f"Defender {defender}, {def_class}, {def_result}, {fifa}")
        print(output)
        self.show_temp_message("Play: " + output, delay=5000)
        
        # Update FIFA stats before recording the move.
        self.update_fifa_stats(fifa)
        # Store the move data in memory
        data = [thrower, throw_class, throw_result, defender, def_class, def_result, fifa]
        self.play_data.append(data)
        self.update_stats_for_play(thrower, throw_class, throw_result, defender, def_class, def_result)
        for k in self.selections:
            self.selections[k] = ""
        self.update_status()
        self.update_stats_display()

    def clear_selections(self):
        for k in self.selections:
            self.selections[k] = ""
        self.update_status()

    def update_stats_for_play(self, thrower_str, throw_class, throw_result,
                              defender_str, def_class, def_result):
        thrower_id = self.get_player_id_from_string(thrower_str)
        if thrower_id:
            self.player_stats[thrower_id]["throws"] += 1
            if throw_class == "Hit":
                self.player_stats[thrower_id]["hits"] += 1
            if throw_result == "Table":
                self.player_stats[thrower_id]["tableHits"] += 1
            elif throw_result == "Line":
                self.player_stats[thrower_id]["lineHits"] += 1
            # Award points to player only (team points will be summed automatically)
            points_map = {"Point +1": 1, "Edge +1": 1, "Goal +2": 2, "Cup +2": 2, "Sink +5": 5}
            if throw_result in points_map:
                amt = points_map[throw_result]
                self.player_stats[thrower_id]["score"] += amt

        # If "TEAM" was chosen for defender, spread partial stats
        if defender_str == "TEAM" and thrower_id:
            defending_team = 2 if thrower_id in [1, 2] else 1
            caught = (def_class == "Catch")
            missed = (def_class == "Fail") or (def_result in ["Drop", "Miss", "2hands"])
            if def_result == "Aura":
                for p in self.team_stats[defending_team]["players"]:
                    self.player_stats[p]["aura"] += 0.5
            for p in self.team_stats[defending_team]["players"]:
                if caught:
                    self.player_stats[p]["catches"] += 0.5
                elif missed:
                    self.player_stats[p]["misses"] += 0.5
        else:
            defender_id = self.get_player_id_from_string(defender_str)
            if defender_id:
                if def_result == "Aura":
                    self.player_stats[defender_id]["aura"] += 1
                caught = (def_class == "Catch")
                missed = (def_class == "Fail") or (def_result in ["Drop", "Miss", "2hands"])
                if caught:
                    self.player_stats[defender_id]["catches"] += 1
                elif missed:
                    self.player_stats[defender_id]["misses"] += 1
                fifa_action = self.selections.get("FIFA", "X")
                if fifa_action in ("Catch", "Catch +1", "No Catch"):
                    if fifa_action in ("Catch", "Catch +1"):
                        self.player_stats[defender_id]["catches"] += 1
                    else:
                        self.player_stats[defender_id]["misses"] += 1

    def get_player_id_from_string(self, s):
        if s in ["X", "TEAM"]:
            return None
        parts = s.split()
        if len(parts) < 2:
            return None
        try:
            pid = int(parts[-1])
            return pid if pid in self.player_stats else None
        except ValueError:
            return None

    def update_fifa_stats(self, fifa_action):
        """
        Update individual FIFA statistics for the defending player.
        For "Kick" or "Bad Kick" an attempt is recorded.
        For "Catch +1", we add +1 to the player's score
        (unless you want special conditions).
        """
        defender = self.selections.get("Defending Player", "")
        defender_id = self.get_player_id_from_string(defender)
        if defender_id and fifa_action not in ("No Fifa Attempted", "X"):
            if fifa_action in ("Kick", "Bad Kick"):
                self.player_stats[defender_id]["fifa_attempts"] += 1
                if fifa_action == "Kick":
                    self.player_stats[defender_id]["fifa_success"] += 1
            elif fifa_action == "Catch +1":
                if self.selections.get("Throw Result", "") != "Table":
                    self.player_stats[defender_id]["score"] += 1

    def update_stats_display(self):
        lines = []
        # Team 1 stats (compute team score as sum of players' scores)
        t1_name = self.team_stats[1]["name"]
        t1_score = sum(self.player_stats[p]["score"] for p in self.team_stats[1]["players"])
        t1_hits, t1_throws = self.get_team_total_hits_and_throws(1)
        t1_hit_pct = (t1_hits / t1_throws * 100) if t1_throws else 0
        lines.append(f"{t1_name}: Score = {t1_score}, Team Hits: {t1_hits} ({t1_hit_pct:.1f}%)")
        for pid in self.team_stats[1]["players"]:
            lines.append(self.format_player_stats(pid))
        lines.append("")

        # Team 2 stats (compute team score as sum of players' scores)
        t2_name = self.team_stats[2]["name"]
        t2_score = sum(self.player_stats[p]["score"] for p in self.team_stats[2]["players"])
        t2_hits, t2_throws = self.get_team_total_hits_and_throws(2)
        t2_hit_pct = (t2_hits / t2_throws * 100) if t2_throws else 0
        lines.append(f"{t2_name}: Score = {t2_score}, Team Hits: {t2_hits} ({t2_hit_pct:.1f}%)")
        for pid in self.team_stats[2]["players"]:
            lines.append(self.format_player_stats(pid))

        self.stats_label.setText("\n".join(lines))

    def get_team_total_hits_and_throws(self, team_id):
        pids = self.team_stats[team_id]["players"]
        total_hits = sum(self.player_stats[p]["hits"] for p in pids)
        total_throws = sum(self.player_stats[p]["throws"] for p in pids)
        return total_hits, total_throws

    def format_player_stats(self, pid):
        ps = self.player_stats[pid]
        name = ps["name"]
        throws = ps["throws"]
        hits = ps["hits"]
        blunders = ps["misses"]
        catches = ps["catches"]
        score = ps["score"]
        aura = ps["aura"]
        fifa_attempts = ps.get("fifa_attempts", 0)
        fifa_success = ps.get("fifa_success", 0)

        fifa_pct = (fifa_success / fifa_attempts * 100) if fifa_attempts else 0
        hit_pct = (hits / throws * 100) if throws else 0
        total_def = catches + blunders
        catch_pct = (catches / total_def * 100) if total_def else 0

        # For fractional values like 0.5, show 0.5; otherwise int
        b_str = f"{blunders:.1f}" if (blunders % 1 != 0) else str(int(blunders))
        c_str = f"{catches:.1f}" if (catches % 1 != 0) else str(int(catches))
        a_str = f"{aura:.1f}" if isinstance(aura, float) and aura % 1 != 0 else str(aura)

        return (f"{name} ({pid}) | Score: {score} | Throws: {throws} | Hits: {hits} ({hit_pct:.1f}%) | "
                f"Blunders: {b_str} | Catches: {c_str} ({catch_pct:.1f}%) | "
                f"FIFA: {fifa_success}/{fifa_attempts} ({fifa_pct:.1f}%) | Aura: {a_str}")


# Main window using a stacked widget for navigation
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Die Tracker Menu")
        self.stacked_widget = QStackedWidget()
        self.setCentralWidget(self.stacked_widget)

        main_menu = MainMenuWidget(
            switch_to_tracker=self.show_tracker,
            switch_to_analysis=self.show_analysis
        )
        self.tracker = TrackerWidget(switch_to_main=self.show_main_menu)
        self.analysis = AnalysisWidget(switch_to_main=self.show_main_menu)
        self.stacked_widget.addWidget(main_menu)    # index 0
        self.stacked_widget.addWidget(self.tracker)   # index 1
        self.stacked_widget.addWidget(self.analysis)  # index 2

        self.show_main_menu()

    def show_main_menu(self):
        self.stacked_widget.setCurrentIndex(0)

    def show_tracker(self):
        self.stacked_widget.setCurrentIndex(1)

    def show_analysis(self):
        self.stacked_widget.setCurrentIndex(2)


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
