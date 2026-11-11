import random

SIZE = 9
DIGITS = set(range(1, SIZE + 1))


def get_candidates(grid, row, col):
    """Return legal values for an empty cell."""
    used = set(grid[row])
    used.update(grid[r][col] for r in range(SIZE))

    box_row = (row // 3) * 3
    box_col = (col // 3) * 3
    for r in range(box_row, box_row + 3):
        for c in range(box_col, box_col + 3):
            used.add(grid[r][c])

    used.discard(0)
    return DIGITS - used


def find_mrv_cell(grid):
    """Choose an empty cell with the fewest legal candidates."""
    best = None
    best_candidates = None

    for row in range(SIZE):
        for col in range(SIZE):
            if grid[row][col] == 0:
                candidates = get_candidates(grid, row, col)
                if not candidates:
                    return row, col, set()
                if best is None or len(candidates) < len(best_candidates):
                    best = (row, col)
                    best_candidates = candidates
                    if len(candidates) == 1:
                        return row, col, candidates

    if best is None:
        return None
    return best[0], best[1], best_candidates


def forward_check(grid, row, col):
    """Reject an assignment if it leaves a peer with no candidates."""
    affected = set()
    affected.update((row, c) for c in range(SIZE) if grid[row][c] == 0)
    affected.update((r, col) for r in range(SIZE) if grid[r][col] == 0)

    box_row = (row // 3) * 3
    box_col = (col // 3) * 3
    affected.update(
        (r, c)
        for r in range(box_row, box_row + 3)
        for c in range(box_col, box_col + 3)
        if grid[r][c] == 0
    )

    return all(get_candidates(grid, r, c) for r, c in affected)


def _search(grid, randomize=False, trace=None):
    choice = find_mrv_cell(grid)
    if choice is None:
        if trace is not None:
            trace.append("Puzzle complete: every cell is filled without conflicts.")
        return True

    row, col, candidates = choice
    if trace is not None:
        if candidates:
            candidate_text = ", ".join(str(value) for value in sorted(candidates))
            trace.append(
                f"MRV selected row {row + 1}, column {col + 1}; "
                f"candidates: {candidate_text}."
            )
        else:
            trace.append(
                f"Dead end at row {row + 1}, column {col + 1}: no candidates remain."
            )

    values = list(candidates)
    if randomize:
        random.shuffle(values)
    else:
        values.sort()

    for value in values:
        if trace is not None:
            trace.append(f"Try {value} at row {row + 1}, column {col + 1}.")
        grid[row][col] = value
        if not forward_check(grid, row, col):
            if trace is not None:
                trace.append(
                    f"Forward checking failed for {value} at row {row + 1}, "
                    f"column {col + 1}; a peer has no legal candidates."
                )
        elif _search(grid, randomize, trace):
            return True

        grid[row][col] = 0
        if trace is not None:
            trace.append(f"Backtrack: remove {value} from row {row + 1}, column {col + 1}.")

    return False


def solve_sudoku(grid, trace=None):
    """Solve a valid Sudoku in place; return False for invalid or unsolvable grids."""
    if not is_valid_grid(grid):
        if trace is not None:
            trace.append("Rejected: the starting grid is invalid.")
        return False
    return _search(grid, trace=trace)


def _count_solutions(grid, limit):
    choice = find_mrv_cell(grid)
    if choice is None:
        return 1

    row, col, candidates = choice
    count = 0
    for value in candidates:
        grid[row][col] = value
        count += _count_solutions(grid, limit - count)
        grid[row][col] = 0
        if count >= limit:
            break
    return count


def count_solutions(grid, limit=2):
    """Count solutions up to ``limit`` (2 distinguishes unique from ambiguous)."""
    if type(limit) is not int or limit < 1 or not is_valid_grid(grid):
        return 0
    return _count_solutions([row[:] for row in grid], limit)


def generate_puzzle(target_empty=45):
    """Return a randomized puzzle with a unique solution and up to target_empty blanks."""
    if type(target_empty) is not int or not 0 <= target_empty <= 64:
        raise ValueError("target_empty must be an integer from 0 to 64")

    solution = [[0] * SIZE for _ in range(SIZE)]
    _search(solution, randomize=True)
    puzzle = [row[:] for row in solution]

    cells = [(row, col) for row in range(SIZE) for col in range(SIZE)]
    random.shuffle(cells)
    removed = 0
    for row, col in cells:
        if removed >= target_empty:
            break
        value = puzzle[row][col]
        puzzle[row][col] = 0
        if count_solutions(puzzle, limit=2) == 1:
            removed += 1
        else:
            puzzle[row][col] = value

    return puzzle


def is_valid_grid(grid):
    """Check grid shape, value range, and row/column/box constraints."""
    if not isinstance(grid, list) or len(grid) != SIZE:
        return False
    if any(not isinstance(row, list) or len(row) != SIZE for row in grid):
        return False

    if any(
        type(value) is not int or (value != 0 and value not in DIGITS)
        for row in grid
        for value in row
    ):
        return False

    for row in grid:
        values = [value for value in row if value != 0]
        if len(values) != len(set(values)):
            return False

    for col in range(SIZE):
        values = [grid[row][col] for row in range(SIZE) if grid[row][col] != 0]
        if len(values) != len(set(values)):
            return False

    for box_row in range(0, SIZE, 3):
        for box_col in range(0, SIZE, 3):
            values = [
                grid[row][col]
                for row in range(box_row, box_row + 3)
                for col in range(box_col, box_col + 3)
                if grid[row][col] != 0
            ]
            if len(values) != len(set(values)):
                return False

    return True
