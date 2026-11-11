# Sudoku Studio

Sudoku Studio is an AI-powered Sudoku application for entering, solving, and generating 9×9 puzzles. It provides both a desktop interface and a browser-based interface, using the same Python solver underneath.

## What the project does

- Lets users enter their own Sudoku clues, load an example, or generate a random puzzle.
- Checks the starting grid and rejects malformed values or repeated clues in any row, column, or 3×3 box.
- Solves valid puzzles and reports when a consistent solution cannot be found.
- Generates Easy, Medium, and Hard puzzles, each with a unique solution.
- Saves solve history, including the original puzzle, result, solution, elapsed time, and a trace of the solver's decisions. The browser version keeps history in browser storage; the desktop version stores it locally.

## How the AI solver works

Sudoku is represented as a **Constraint Satisfaction Problem (CSP)**: each empty cell is a variable, its possible digits are its domain, and row, column, and box rules are constraints. The solver uses:

1. **Minimum Remaining Values (MRV)** to select the empty cell with the fewest legal candidates.
2. **Forward checking** to detect choices that leave a related cell with no legal value.
3. **Backtracking** to undo a choice and try another candidate when a dead end is reached.

The saved solve trace makes these choices and backtracks reviewable in the history view.

## Interfaces

- **Web app:** Flask-based browser interface, with responsive layout, editable puzzle grid, solver, generator, and browser-local solve history. Use this version for hosting as a web application.
- **Desktop app:** Tkinter interface for solving puzzles in a local desktop window.

## Run locally

From the project directory, start the desktop app with `python3 main.py` (Tkinter is required). To run the browser app, install dependencies with `pip install -r requirements.txt`, then start it with `flask --app app run` and open the local address shown in the terminal.

## Project team

**Team name: NULL**

| Team member | ID |
|---|---|
| Umap Utkarsh | B24CS049 |
| Ankit Yadav | B24CS005 |
| Anshul Singh | B24CS006 |
| Ayush Trar | B24ME008 |

## Main project files

- `solver.py` — Sudoku validation, CSP search, puzzle generation, and trace collection.
- `app.py` — Flask web application and JSON endpoints.
- `templates/` and `static/` — Browser interface and styling.
- `main.py` — Tkinter desktop application.
- `history_store.py` — Local history persistence for the desktop app.
- `report.md` — Project report.
