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

### Backtracking

The program selects an empty cell and tries a number that follows the Sudoku rules. It then moves to another empty cell and repeats the process.

If a number leads to a situation where the puzzle cannot continue, the program removes that number and tries a different one. This is called backtracking.

### Minimum Remaining Values (MRV)

MRV is used to decide which empty cell should be selected next.

The program checks the possible numbers for empty cells and selects the cell with the fewest choices. This helps the solver work on the most restricted cells first.

For example, if one cell has two possible numbers and another has five, MRV selects the cell with two choices.

### Forward Checking

After placing a number, the program checks the empty cells in the same row, column and 3×3 box.

If any affected cell has no possible number left, the current choice is not useful. The program removes that choice and tries another one.

## 6. Working of the Project

The project has two main Python files.

### `main.py`

This file creates the Sudoku window using Tkinter. It displays the 9×9 grid and provides three buttons:

- **Solve:** Starts the solving process.
- **Clear:** Removes all numbers from the grid.
- **Load Example:** Loads a sample Sudoku puzzle.

It also checks the entered puzzle for repeated numbers before calling the solver.

### `solver.py`

This file contains the main solving logic. It finds possible numbers for empty cells, selects a cell using MRV, checks the result using forward checking and uses backtracking when a choice does not work.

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

MRV and forward checking reduce unnecessary searching in many puzzles, but the worst-case time complexity is still exponential.

## 10. Conclusion

This project shows how a Sudoku puzzle can be solved using Artificial Intelligence techniques. Backtracking tries different possible values, MRV helps choose a better empty cell, and forward checking helps detect wrong choices early.

The Tkinter interface makes it possible to enter a Sudoku puzzle and solve it without using the terminal. Through this project, I learned how CSP and search techniques can be used to solve a practical problem.
