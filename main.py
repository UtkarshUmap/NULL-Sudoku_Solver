import tkinter as tk
import time
from tkinter import messagebox
from tkinter import ttk
from datetime import datetime
from history_store import HISTORY_FILE, add_history_entry, clear_history, load_history
from solver import generate_puzzle, is_valid_grid, solve_sudoku

BG = "#f3f6fb"
CARD = "#ffffff"
NAVY = "#172b4d"
MUTED = "#64748b"
ACCENT = "#3659e3"
GREEN = "#138a68"
RED = "#c2414b"
GRID_LINE = "#d7dfeb"
BOX_LINE = "#8fa2bd"
CELL_SIZE = 52

# A standard example puzzle. Zero means an empty cell.
EXAMPLE_PUZZLE = [
    [0, 3, 0, 0, 7, 0, 0, 0, 0],
    [6, 0, 0, 1, 9, 5, 0, 0, 0],
    [0, 9, 8, 0, 0, 0, 0, 6, 0],
    [8, 0, 0, 0, 6, 0, 0, 0, 3],
    [4, 0, 0, 8, 0, 3, 0, 0, 1],
    [7, 0, 0, 0, 2, 0, 0, 0, 6],
    [0, 6, 0, 0, 0, 0, 2, 8, 0],
    [0, 0, 0, 4, 1, 9, 0, 0, 5],
    [0, 0, 0, 0, 8, 0, 0, 7, 9],
]


class SudokuApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Sudoku Studio | Smart Solver")
        self.root.configure(bg=BG)
        self.root.resizable(True, True)
        self.root.minsize(720, 780)
        self.entries = []
        self.given_cells = set()
        self._build_styles()

        page = tk.Frame(root, bg=BG, padx=30, pady=22)
        page.pack(fill="both", expand=True)

        header = tk.Frame(page, bg=BG)
        header.pack(fill="x", pady=(0, 18))
        tk.Label(header, text="SUDOKU STUDIO", bg=BG, fg=ACCENT,
                 font=("Arial", 9, "bold")).pack(anchor="w")
        tk.Label(header, text="A clearer way to solve.", bg=BG, fg=NAVY,
                 font=("Arial", 25, "bold")).pack(anchor="w", pady=(3, 2))
        tk.Label(header, text="Enter your puzzle, load an example, or generate a fresh one.",
                 bg=BG, fg=MUTED, font=("Arial", 10)).pack(anchor="w")

        card = tk.Frame(page, bg=CARD, padx=22, pady=18,
                        highlightbackground="#e2e8f0", highlightthickness=1)
        card.pack(fill="both", expand=True)

        board_heading = tk.Frame(card, bg=CARD)
        board_heading.pack(fill="x", pady=(0, 12))
        tk.Label(board_heading, text="YOUR PUZZLE", bg=CARD, fg=NAVY,
                 font=("Arial", 10, "bold")).pack(side="left")
        tk.Label(board_heading, text="Use 1–9 · leave empty cells blank", bg=CARD,
                 fg=MUTED, font=("Arial", 9)).pack(side="right")

        board_frame = tk.Frame(card, bg=BOX_LINE, padx=2, pady=2)
        board_frame.pack()

        for row in range(9):
            entry_row = []
            for col in range(9):
                cell_bg = "#f7f9fd" if (row // 3 + col // 3) % 2 == 0 else "#ffffff"
                entry = tk.Entry(
                    board_frame, width=2, justify="center", font=("Arial", 17),
                    relief="flat", bd=0, bg=cell_bg, fg=NAVY,
                    insertbackground=ACCENT, highlightthickness=1,
                    highlightbackground=BOX_LINE if row % 3 == 0 or col % 3 == 0 else GRID_LINE,
                    highlightcolor=ACCENT
                )
                entry.grid(row=row, column=col, padx=(1 if col % 3 == 0 else 0),
                           pady=(1 if row % 3 == 0 else 0), ipadx=6, ipady=8)
                entry.bind("<KeyRelease>", lambda event, e=entry: self.limit_input(e))
                entry.bind("<FocusIn>", lambda event, e=entry: e.select_range(0, tk.END))
                entry_row.append(entry)
            self.entries.append(entry_row)

        toolbar = tk.Frame(card, bg=CARD)
        toolbar.pack(fill="x", pady=(18, 8))
        self._button(toolbar, "Solve puzzle", self.solve, ACCENT, "white").pack(side="left", fill="x", expand=True, padx=(0, 6))
        self._button(toolbar, "Generate", self.generate, GREEN, "white").pack(side="left", fill="x", expand=True, padx=6)
        self._button(toolbar, "Example", self.load_example, "#e9eef8", NAVY).pack(side="left", fill="x", expand=True, padx=6)
        self._button(toolbar, "Clear", self.clear, "#f1f5f9", NAVY).pack(side="left", fill="x", expand=True, padx=(6, 0))

        history_row = tk.Frame(card, bg=CARD)
        history_row.pack(fill="x", pady=(2, 8))
        self._button(history_row, "View solve history", self.show_history,
                 "#e9eef8", NAVY).pack(side="left")
        tk.Label(history_row, text="Saved locally on this device · up to 200 attempts",
             bg=CARD, fg=MUTED, font=("Arial", 9)).pack(side="left", padx=10)

        options = tk.Frame(card, bg=CARD)
        options.pack(fill="x", pady=(4, 8))
        tk.Label(options, text="Difficulty", bg=CARD, fg=MUTED,
                 font=("Arial", 9, "bold")).pack(side="left")
        self.difficulty = ttk.Combobox(options, state="readonly", width=13,
                                       values=("Easy · 35 blanks", "Medium · 45 blanks", "Hard · 52 blanks"))
        self.difficulty.current(1)
        self.difficulty.pack(side="left", padx=(10, 0))
        tk.Label(options, text="Generated puzzles have a unique solution.", bg=CARD,
                 fg=MUTED, font=("Arial", 9)).pack(side="right")

        self.status = tk.Label(card, text="Ready · enter a puzzle or choose an action above.",
                               bg=CARD, fg=MUTED, font=("Arial", 9), anchor="w")
        self.status.pack(fill="x", pady=(8, 0))

        self.load_example()

    def _build_styles(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TCombobox", padding=5, fieldbackground="#f8fafc")

    @staticmethod
    def _button(parent, text, command, background, foreground):
        return tk.Button(parent, text=text, command=command, bg=background,
                         fg=foreground, activebackground=background,
                         activeforeground=foreground, relief="flat", bd=0,
                         cursor="hand2", font=("Arial", 10, "bold"), padx=10, pady=11)

    def limit_input(self, entry):
        value = entry.get()
        cleaned = "".join(ch for ch in value if ch in "123456789")
        if len(cleaned) > 1:
            cleaned = cleaned[-1]
        if value != cleaned:
            entry.delete(0, tk.END)
            entry.insert(0, cleaned)

    def read_grid(self):
        grid = []
        for row in range(9):
            values = []
            for col in range(9):
                value = self.entries[row][col].get().strip()
                values.append(int(value) if value else 0)
            grid.append(values)
        return grid

    def show_grid(self, grid):
        for row in range(9):
            for col in range(9):
                entry = self.entries[row][col]
                entry.delete(0, tk.END)
                if grid[row][col] != 0:
                    entry.insert(0, str(grid[row][col]))
                entry.config(fg=ACCENT if (row, col) in self.given_cells else NAVY)

    def validate_user_grid(self, grid):
        if not is_valid_grid(grid):
            self.status.config(text="Invalid puzzle · check for duplicate values or malformed cells.", fg=RED)
            messagebox.showerror(
                "Invalid puzzle",
                "The board must be a 9×9 grid containing only digits 1–9 and blanks, "
                "with no repeated digit in any row, column, or 3×3 box.",
            )
            return False
        return True

    def _save_solve_attempt(self, puzzle, result, elapsed_seconds, solution=None, steps=None):
        try:
            add_history_entry(puzzle, result, elapsed_seconds, solution, steps=steps)
        except OSError:
            current_status = self.status.cget("text")
            self.status.config(text=f"{current_status} · history could not be saved", fg=RED)

    def solve(self):
        grid = self.read_grid()
        puzzle = [row[:] for row in grid]
        started = time.perf_counter()
        if not self.validate_user_grid(grid):
            self._save_solve_attempt(
                puzzle, "Invalid input", 0,
                steps=["Rejected: duplicate clues or malformed values were found."],
            )
            return

        self.given_cells = {(r, c) for r in range(9) for c in range(9) if grid[r][c] != 0}
        steps = []
        if solve_sudoku(grid, trace=steps):
            self.show_grid(grid)
            self.status.config(text="Solved successfully · original clues are highlighted in blue.", fg=GREEN)
            self._save_solve_attempt(puzzle, "Solved", time.perf_counter() - started, grid, steps)
        else:
            self.status.config(text="No solution exists for the entered clues.", fg=RED)
            self._save_solve_attempt(
                puzzle, "No solution", time.perf_counter() - started, steps=steps
            )
            messagebox.showinfo("No solution", "This puzzle has no solution. Check the clues and try again.")

    def show_history(self):
        records = load_history()
        window = tk.Toplevel(self.root)
        window.title("Solve History | Sudoku Studio")
        window.configure(bg=BG)
        window.geometry("900x560")
        window.minsize(760, 460)
        window.transient(self.root)

        outer = tk.Frame(window, bg=BG, padx=20, pady=18)
        outer.pack(fill="both", expand=True)
        tk.Label(outer, text="SOLVE HISTORY", bg=BG, fg=ACCENT,
                 font=("Arial", 9, "bold")).pack(anchor="w")
        tk.Label(outer, text="Your recent attempts", bg=BG, fg=NAVY,
                 font=("Arial", 21, "bold")).pack(anchor="w", pady=(2, 12))

        content = tk.Frame(outer, bg=CARD, padx=12, pady=12,
                           highlightbackground="#e2e8f0", highlightthickness=1)
        content.pack(fill="both", expand=True)
        left = tk.Frame(content, bg=CARD)
        left.pack(side="left", fill="y")
        tk.Label(left, text="ATTEMPTS", bg=CARD, fg=MUTED,
                 font=("Arial", 9, "bold")).pack(anchor="w", pady=(0, 6))
        list_frame = tk.Frame(left, bg=CARD)
        list_frame.pack(fill="y", expand=True)
        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")
        history_list = tk.Listbox(
            list_frame, width=34, height=18, font=("Arial", 10),
            bg="#f8fafc", fg=NAVY, selectbackground=ACCENT,
            selectforeground="white", relief="flat", activestyle="none",
            yscrollcommand=scrollbar.set
        )
        history_list.pack(side="left", fill="y", expand=True)
        scrollbar.config(command=history_list.yview)

        right = tk.Frame(content, bg=CARD, padx=(14, 0))
        right.pack(side="left", fill="both", expand=True)
        tk.Label(right, text="ATTEMPT DETAILS", bg=CARD, fg=MUTED,
                 font=("Arial", 9, "bold")).pack(anchor="w", pady=(0, 6))
        detail_frame = tk.Frame(right, bg=CARD)
        detail_frame.pack(fill="both", expand=True)
        detail_scrollbar = tk.Scrollbar(detail_frame)
        detail_scrollbar.pack(side="right", fill="y")
        detail = tk.Text(detail_frame, wrap="word", font=("Courier New", 10),
                 bg="#f8fafc", fg=NAVY, relief="flat", padx=12, pady=10,
                 state="disabled", yscrollcommand=detail_scrollbar.set)
        detail.pack(side="left", fill="both", expand=True)
        detail_scrollbar.config(command=detail.yview)

        button_row = tk.Frame(outer, bg=BG)
        button_row.pack(fill="x", pady=(10, 0))
        load_button = self._button(button_row, "Load selected puzzle", lambda: None,
                                   ACCENT, "white")
        load_button.pack(side="left")
        clear_button = self._button(button_row, "Clear history", lambda: None,
                                    "#fcebed", RED)
        clear_button.pack(side="right")

        def format_grid(grid):
            if not isinstance(grid, list) or len(grid) != 9:
                return "(No grid saved)"
            return "\n".join(
                " ".join(str(value) if value else "·" for value in row[:3])
                + " | "
                + " ".join(str(value) if value else "·" for value in row[3:6])
                + " | "
                + " ".join(str(value) if value else "·" for value in row[6:9])
                + ("\n------+-------+------" if row_index in (2, 5) else "")
                for row_index, row in enumerate(grid)
                if isinstance(row, list) and len(row) == 9
            )

        def selected_record():
            selection = history_list.curselection()
            return records[selection[0]] if selection and selection[0] < len(records) else None

        def show_selected(_event=None):
            record = selected_record()
            detail.config(state="normal")
            detail.delete("1.0", tk.END)
            if record is None:
                detail.insert(
                    tk.END,
                    "No saved puzzle history was found.\n\n"
                    "Solve a puzzle using the Solve puzzle button; attempts are saved automatically.\n\n"
                    f"History file location:\n{HISTORY_FILE}",
                )
            else:
                raw_timestamp = record.get("timestamp", "Unknown time")
                try:
                    timestamp = datetime.fromisoformat(raw_timestamp).astimezone().strftime("%b %d, %Y  %I:%M:%S %p")
                except (TypeError, ValueError):
                    timestamp = str(raw_timestamp)
                detail.insert(
                    tk.END,
                    f"Result: {record.get('result', 'Unknown')}\n"
                    f"Date:   {timestamp}\n"
                    f"Time:   {record.get('elapsed_seconds', 0)} seconds\n\n"
                    f"STARTING PUZZLE\n{format_grid(record.get('puzzle'))}\n",
                )
                solution = record.get("solution")
                if solution is not None:
                    detail.insert(tk.END, f"\nSOLUTION\n{format_grid(solution)}\n")
                steps = record.get("steps")
                detail.insert(tk.END, "\nALGORITHM STEPS\n")
                if isinstance(steps, list) and steps:
                    detail.insert(
                        tk.END,
                        "\n".join(f"{index:>4}. {step}" for index, step in enumerate(steps, 1)),
                    )
                else:
                    detail.insert(
                        tk.END,
                        "No step trace exists for this saved attempt. It may have been "
                        "recorded by an older app version; solve the puzzle again to capture steps.",
                    )
            detail.config(state="disabled")
            load_button.config(state="normal" if record and isinstance(record.get("puzzle"), list) else "disabled")

        def refresh_history():
            nonlocal records
            records = load_history()
            history_list.delete(0, tk.END)
            for record in records:
                raw_timestamp = record.get("timestamp", "")
                try:
                    label_timestamp = datetime.fromisoformat(raw_timestamp).astimezone().strftime("%b %d, %Y %I:%M %p")
                except (TypeError, ValueError):
                    label_timestamp = str(raw_timestamp) or "Unknown time"
                history_list.insert(tk.END, f"{label_timestamp}  ·  {record.get('result', 'Unknown')}")
            if not records:
                history_list.insert(tk.END, "No saved attempts yet")
                history_list.itemconfig(0, foreground=MUTED)
            if records:
                history_list.selection_set(0)
            show_selected()

        def load_selected_puzzle():
            record = selected_record()
            puzzle = record.get("puzzle") if record else None
            if isinstance(puzzle, list) and is_valid_grid(puzzle):
                self.given_cells = {(r, c) for r in range(9) for c in range(9) if puzzle[r][c] != 0}
                self.show_grid(puzzle)
                self.status.config(text="Puzzle loaded from solve history.", fg=ACCENT)
                window.destroy()

        def delete_history():
            if records and messagebox.askyesno("Clear history", "Delete all saved solve attempts?", parent=window):
                clear_history()
                refresh_history()

        load_button.config(command=load_selected_puzzle)
        clear_button.config(command=delete_history)
        history_list.bind("<<ListboxSelect>>", show_selected)
        history_list.bind("<Double-Button-1>", lambda _event: load_selected_puzzle())
        refresh_history()

    def generate(self):
        if not self.validate_user_grid(self.read_grid()):
            return
        blanks = {"Easy · 35 blanks": 35, "Medium · 45 blanks": 45,
                  "Hard · 52 blanks": 52}[self.difficulty.get()]
        self.status.config(text="Generating a unique puzzle…", fg=MUTED)
        self.root.update_idletasks()
        puzzle = generate_puzzle(blanks)
        self.given_cells = {(r, c) for r in range(9) for c in range(9) if puzzle[r][c] != 0}
        self.show_grid(puzzle)
        self.status.config(text=f"Random {self.difficulty.get().split(' · ')[0].lower()} puzzle ready · unique solution.", fg=GREEN)

    def clear(self):
        self.given_cells.clear()
        for row in self.entries:
            for entry in row:
                entry.delete(0, tk.END)
                entry.config(fg=NAVY)
        self.status.config(text="Board cleared · enter your puzzle or generate one.", fg=MUTED)

    def load_example(self):
        self.given_cells = {(r, c) for r in range(9) for c in range(9) if EXAMPLE_PUZZLE[r][c] != 0}
        self.show_grid(EXAMPLE_PUZZLE)
        self.status.config(text="Example puzzle loaded · press Solve when ready.", fg=MUTED)


if __name__ == "__main__":
    root = tk.Tk()
    app = SudokuApp(root)
    root.mainloop()
