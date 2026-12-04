import random

SIZE = 9
DIGITS = set(range(1, SIZE + 1))
CELLS = [(row, col) for row in range(SIZE) for col in range(SIZE)]


def _build_peers():
    """Map each cell to the other cells constrained to have a different value."""
    peers = {}
    for row, col in CELLS:
        box_row = (row // 3) * 3
        box_col = (col // 3) * 3
        peers[(row, col)] = (
            {(row, other_col) for other_col in range(SIZE)}
            | {(other_row, col) for other_row in range(SIZE)}
            | {
                (other_row, other_col)
                for other_row in range(box_row, box_row + 3)
                for other_col in range(box_col, box_col + 3)
            }
        ) - {(row, col)}
    return peers


PEERS = _build_peers()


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


def find_mrv_cell(grid, domains=None):
    """Choose an empty cell with the fewest legal candidates."""
    best = None
    best_candidates = None

    for row in range(SIZE):
        for col in range(SIZE):
            if grid[row][col] == 0:
                candidates = (
                    domains[(row, col)]
                    if domains is not None
                    else get_candidates(grid, row, col)
                )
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


def enforce_arc_consistency(grid, trace=None):
    """Run AC-3 over Sudoku's pairwise not-equal constraints.

    Return the remaining candidate domain for each cell, or ``None`` if a
    domain becomes empty. This function expects a structurally valid grid.
    """
    domains = {}
    for row, col in CELLS:
        value = grid[row][col]
        domains[(row, col)] = (
            {value} if value else get_candidates(grid, row, col)
        )
    for cell, candidates in domains.items():
        if not candidates:
            if trace is not None:
                row, col = cell
                trace.append(
                    f"AC-3 contradiction: row {row + 1}, column {col + 1} has no candidates."
                )
            return None

    queue = [(cell, peer) for cell in CELLS for peer in PEERS[cell]]
    while queue:
        cell, peer = queue.pop()
        peer_domain = domains[peer]
        revised = {
            value
            for value in domains[cell]
            if any(value != peer_value for peer_value in peer_domain)
        }
        if revised == domains[cell]:
            continue

        removed = domains[cell] - revised
        domains[cell] = revised
        row, col = cell
        peer_row, peer_col = peer
        if trace is not None:
            removed_text = ", ".join(str(value) for value in sorted(removed))
            trace.append(
                f"AC-3 removed {removed_text} from row {row + 1}, column {col + 1}; "
                f"no supporting value remains in peer row {peer_row + 1}, "
                f"column {peer_col + 1}."
            )
        if not revised:
            if trace is not None:
                trace.append(
                    f"AC-3 contradiction: row {row + 1}, column {col + 1} "
                    "has no candidates."
                )
            return None

        queue.extend((other_peer, cell) for other_peer in PEERS[cell] if other_peer != peer)

    return domains


def _search(grid, randomize=False, trace=None):
    domains = enforce_arc_consistency(grid, trace)
    if domains is None:
        return False

    forced_cells = []
    for row, col in CELLS:
        if grid[row][col] == 0 and len(domains[(row, col)]) == 1:
            value = next(iter(domains[(row, col)]))
            grid[row][col] = value
            forced_cells.append((row, col))
            if trace is not None:
                trace.append(
                    f"AC-3 propagation: row {row + 1}, column {col + 1} "
                    f"has only candidate {value}."
                )

    choice = find_mrv_cell(grid, domains)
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
        if _search(grid, randomize, trace):
            return True

        grid[row][col] = 0
        if trace is not None:
            trace.append(f"Backtrack: remove {value} from row {row + 1}, column {col + 1}.")

    for forced_row, forced_col in forced_cells:
        grid[forced_row][forced_col] = 0
    return False


def solve_sudoku(grid, trace=None):
    """Solve a valid Sudoku in place; return False for invalid or unsolvable grids."""
    if not is_valid_grid(grid):
        if trace is not None:
            trace.append("Rejected: the starting grid is invalid.")
        return False
    return _search(grid, trace=trace)


def _count_solutions(grid, limit):
    domains = enforce_arc_consistency(grid)
    if domains is None:
        return 0

    choice = find_mrv_cell(grid, domains)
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
