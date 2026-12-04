# Sudoku Solver — Project Report

## Team Details

**Team name:** NULL

| Team member | ID |
|---|---|
| Umap Utkarsh | B24CS049 |
| Ankit Yadav | B24CS005 |
| Anshul Singh | B24CS006 |
| Ayush Trar | B24ME008 |

## 1. Introduction

Sudoku is a number puzzle played on a 9×9 grid. The grid is divided into smaller 3×3 boxes. The aim is to fill all empty cells with numbers from 1 to 9.

A number should not be repeated in the same row, column or 3×3 box.

In this project, I have made a Sudoku Solver using Python. The user can enter a puzzle in a graphical window and the program tries to solve it automatically. The project uses backtracking and CSP techniques that we have studied in Artificial Intelligence.

## 2. Aim of the Project

The main aim is to solve an incomplete Sudoku puzzle automatically while following all Sudoku rules.

The project also helps to understand how search algorithms and constraint-based problem solving work.

## 3. Technologies Used

- **Python:** Used to write the program and solving logic.
- **Tkinter:** Used to create the graphical user interface.
- **Backtracking:** Used to try possible numbers and return to an earlier choice when needed.
- **CSP:** Used to represent the Sudoku cells, their possible values and the rules they must follow.

No external Python library is needed.

## 4. How Sudoku Is Represented as a CSP

Sudoku can be treated as a Constraint Satisfaction Problem.

- **Variables:** The 81 cells of the Sudoku grid.
- **Domain:** Each empty cell can contain a number from 1 to 9, depending on the numbers already present around it.
- **Constraints:** A number cannot repeat in the same row, column or 3×3 box.

In the program, the number `0` is used to represent an empty cell.

## 5. Algorithms Used

### AC-3 Arc Consistency

Each pair of cells that share a row, column, or 3×3 box has a not-equal constraint. AC-3 processes these arcs and removes a candidate from one cell when the peer has no different supporting value.

If a domain becomes empty, that search path is impossible. When a domain becomes a singleton, the value is propagated as a forced assignment. AC-3 runs again after each search choice; if propagation cannot solve the puzzle, MRV selects a cell and backtracking tries its remaining candidates.

### Minimum Remaining Values (MRV)

When AC-3 cannot finish the puzzle, MRV chooses the empty cell with the fewest remaining candidates. This fail-first strategy focuses on the most restricted cell and can expose a contradiction sooner. For example, a cell with two candidates is selected before one with five.

### Backtracking

The solver tries a candidate for the selected cell and runs AC-3 again. If propagation finds a contradiction, the assignment is undone and the next candidate is tried. This repeated choice-and-undo process is called backtracking.

## 6. Working of the Project

The project has two main Python files.

### `main.py`

This file creates the Sudoku window using Tkinter. It displays the 9×9 grid and provides three buttons:

- **Solve:** Starts the solving process.
- **Clear:** Removes all numbers from the grid.
- **Load Example:** Loads a sample Sudoku puzzle.

It also checks the entered puzzle for repeated numbers before calling the solver.

### `solver.py`

This file contains the main solving logic. It builds candidate domains, enforces arc consistency with AC-3, selects a cell using MRV, and uses backtracking when a choice does not work.

## 7. How to Run the Project

1. Install Python 3 on the computer.
2. Extract the project ZIP file.
3. Open the project folder in VS Code or a terminal.
4. Run `python main.py` on Windows or `python3 main.py` on Ubuntu/Linux.
5. The Sudoku window will open with an example puzzle.
6. Click **Solve** to see the completed puzzle.

On Ubuntu, if Tkinter is missing, install it using:

```bash
sudo apt install python3-tk
```

## 8. Testing

The following cases can be used to check the program:

| Test case | Expected result |
|---|---|
| Click Solve with the example puzzle | The puzzle should be completed |
| Enter a repeated number in a row, column or box | The program should show an invalid puzzle message |
| Clear the board | All cells should become empty |
| Click Load Example | The sample puzzle should appear again |
| Enter a valid puzzle with no solution | The program should show a no-solution message |

## 9. Time and Space Complexity

Let `N` be the number of empty cells.

- **Worst-case time complexity:** `O(9^N)`. In the worst case, each empty cell may have up to nine possible values.
- **Auxiliary space complexity:** `O(N)` for the recursive calls.

AC-3 adds polynomial domain-propagation work at each search node, while MRV and propagation can reduce the search tree. The worst-case search time remains exponential.

## 10. Conclusion

This project shows how a Sudoku puzzle can be solved using Artificial Intelligence techniques. AC-3 propagates Sudoku constraints, MRV helps choose a better empty cell, and backtracking tries alternatives when propagation cannot decide the solution.

The Tkinter interface makes it possible to enter a Sudoku puzzle and solve it without using the terminal. Through this project, I learned how CSP and search techniques can be used to solve a practical problem.
