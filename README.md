# Sudoku Studio

Sudoku Studio is an AI-powered Sudoku application for entering, solving, and generating 9×9 puzzles. It provides both a desktop interface and a browser-based interface, using the same Python solver underneath.

The browser app also includes a **3D Sudoku Cube Lab** at `/cube`, modeling 729 cells with 243 line and 243 planar-box constraints.

## What the project does

- Lets users enter their own Sudoku clues, load an example, or generate a random puzzle.
- Checks the starting grid and rejects malformed values or repeated clues in any row, column, or 3×3 box.
- Solves valid puzzles and reports when a consistent solution cannot be found.
- Generates Easy, Medium, and Hard puzzles, each with a unique solution.
- Saves solve history, including the original puzzle, result, solution, elapsed time, and a trace of the solver's decisions. The browser version keeps history in browser storage; the desktop version stores it locally.

## How the AI solver works

Sudoku is represented as a **Constraint Satisfaction Problem (CSP)**: each empty cell is a variable, its possible digits are its domain, and row, column, and box rules are constraints. The solver uses:

1. **AC-3 arc consistency** to repeatedly prune candidates that have no supporting value in a row, column, or box peer. Singleton domains are propagated as forced assignments.
2. **Minimum Remaining Values (MRV)** to select the empty cell with the fewest remaining candidates when propagation cannot finish the puzzle.
3. **Backtracking** to undo a choice and try another candidate when a dead end is reached.

The saved solve trace makes these choices and backtracks reviewable in the history view.

## Interfaces

- **Web app:** Flask-based browser interface, with responsive layout, editable puzzle grid, solver, generator, and browser-local solve history. Use this version for hosting as a web application.
- **Desktop app:** Tkinter interface for solving puzzles in a local desktop window.
- **3D Cube Lab:** Three.js cube viewer with X/Y/Z slices, flat Sudoku layers, peer/candidate inspection, direct coordinate clue entry, uniqueness-checked puzzle generation, recorded solve playback, and a research-mode comparison of four exact solvers.

In the 3D lab, choose **Generate puzzle** and a difficulty, add or remove clues from a selected flat-view cell or by entering X/Y/Z coordinates, then choose **Solve puzzle** to record a replay. Generated difficulties currently target 80, 160, and 240 empty cells; every removed clue is checked to preserve a unique solution.

Use **Compare this puzzle** in Research Mode to benchmark AC-3 + MRV, forward checking + MRV/LCV, matching-based AllDifferent GAC + MRV, and Dancing Links / Algorithm X on the exact same clues. The page warms each solver, interleaves five timed trials, and reports median/range, speed-up against AC-3, search nodes, decisions, backtracks, candidate removals, and solution validity. **Run easy / medium / hard suite** benchmarks the four solvers across a seeded, reproducible three-puzzle set, with one warm-up and three timed trials per puzzle. Search counters have algorithm-specific definitions, so compare them alongside correctness and runtime; results vary by puzzle and machine. These are experimental comparisons, not a claim that one method is universally fastest.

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
- `cube_solver.py` — 3D cube constraints, four exact solving approaches, uniqueness counting, and randomized puzzle generation.
- `app.py` — Flask web application and JSON endpoints.
- `templates/` and `static/` — Browser interface and styling.
- `main.py` — Tkinter desktop application.
- `history_store.py` — Local history persistence for the desktop app.
- `report.md` — Project report.
