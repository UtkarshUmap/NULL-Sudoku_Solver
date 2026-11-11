# Sudoku Solver

Sudoku Studio is a desktop Sudoku solver with a polished Tkinter interface. Enter your own clues, load the example, or generate a randomized puzzle with a unique solution.

## Project Team

**Team name:** NULL

| Team member | ID |
|---|---|
| Umap Utkarsh | B24CS049 |
| Ankit Yadav | B24CS005 |
| Anshul Singh | B24CS006 |
| Ayush Trar | B24ME008 |

The project uses AI search methods:
- Backtracking
- Constraint Satisfaction Problem (CSP)
- Minimum Remaining Values (MRV)
- Forward Checking

## What you need

- Python 3
- Tkinter (used to create the window and Sudoku board)

You do not need to install any extra Python packages.

If you are using Ubuntu and Tkinter is not installed, run:

```bash
sudo apt update
sudo apt install python3-tk
```

## How to run

1. Download and extract the project ZIP file.
2. Open the extracted folder in VS Code or a terminal.
3. Run this command on Windows:

```bash
python main.py
```

On Ubuntu or Linux, run:

```bash
python3 main.py
```

## How to use the program

1. The example puzzle is loaded when the program opens. Edit the grid directly, or click **Clear** to start with an empty board.
2. Enter digits from 1 to 9; leave unknown cells blank. Repeated clues in a row, column, or 3×3 box are rejected when you solve or generate.
3. Click **Solve puzzle** to solve your clues. The original clues remain highlighted in blue.
4. Choose Easy, Medium, or Hard, then click **Generate** for a random puzzle with a unique solution.
5. Click **Example** to restore the sample puzzle or **Clear** to empty the board.
6. Click **View solve history** to review previous attempts, starting puzzles, results, solving times, solutions, and the algorithm's step-by-step MRV, candidate, forward-checking, and backtracking decisions. Select an entry to load its starting puzzle back onto the board.

Solve history is stored locally in `~/.sudoku_studio/solve_history.json` (up to 200 attempts). Use **Clear history** in the history window to remove it. Older saved attempts from before step tracing was added remain viewable, but need to be solved again to create a step trace.

If the clues are valid but inconsistent, the program displays a no-solution message.

## Project files

- `main.py` contains the Sudoku window and buttons.
- `solver.py` contains the code that solves the puzzle.
- `report.md` contains the project report.
- The project uses only Python's standard library; Tkinter must be installed for the desktop UI.

## How the solver works

The solver looks for an empty cell and finds the numbers that can legally fit there. MRV chooses the empty cell with the fewest possible numbers. The solver tries a value and uses forward checking to see whether that choice creates a problem. If it does, backtracking removes the value and tries another one.

This process continues until the puzzle is solved or the program has tried all possible choices.
