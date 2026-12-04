"""Constraint model and exact AC-3/MRV solver for the 9×9×9 Sudoku cube."""

from __future__ import annotations

from collections import deque
import random
from typing import Any

SIZE = 9
CELL_COUNT = SIZE**3
DIGITS = set(range(1, SIZE + 1))
CELLS = tuple(range(CELL_COUNT))
EVENT_LIMIT = 20_000


def cell_id(x: int, y: int, z: int) -> int:
    return (x * SIZE + y) * SIZE + z


def cell_coords(cell: int) -> dict[str, int]:
    return {"x": cell // 81, "y": (cell % 81) // 9, "z": cell % 9}


def _build_groups() -> tuple[list[tuple[int, ...]], list[tuple[int, ...]]]:
    """Build the 243 lines and 243 planar 3×3 boxes from the cube rules."""
    lines: list[tuple[int, ...]] = []
    boxes: list[tuple[int, ...]] = []

    for y in range(SIZE):
        for z in range(SIZE):
            lines.append(tuple(cell_id(x, y, z) for x in range(SIZE)))
    for x in range(SIZE):
        for z in range(SIZE):
            lines.append(tuple(cell_id(x, y, z) for y in range(SIZE)))
    for x in range(SIZE):
        for y in range(SIZE):
            lines.append(tuple(cell_id(x, y, z) for z in range(SIZE)))

    for z in range(SIZE):
        for box_x in range(3):
            for box_y in range(3):
                boxes.append(tuple(
                    cell_id(box_x * 3 + offset // 3, box_y * 3 + offset % 3, z)
                    for offset in range(SIZE)
                ))
    for y in range(SIZE):
        for box_x in range(3):
            for box_z in range(3):
                boxes.append(tuple(
                    cell_id(box_x * 3 + offset // 3, y, box_z * 3 + offset % 3)
                    for offset in range(SIZE)
                ))
    for x in range(SIZE):
        for box_y in range(3):
            for box_z in range(3):
                boxes.append(tuple(
                    cell_id(x, box_y * 3 + offset // 3, box_z * 3 + offset % 3)
                    for offset in range(SIZE)
                ))
    return lines, boxes


LINES, BOXES = _build_groups()
GROUPS = LINES + BOXES


def _build_cell_groups() -> tuple[tuple[int, ...], ...]:
    memberships: list[list[int]] = [[] for _ in CELLS]
    for group_id, group in enumerate(GROUPS):
        for cell in group:
            memberships[cell].append(group_id)
    return tuple(tuple(group_ids) for group_ids in memberships)


CELL_GROUP_IDS = _build_cell_groups()


def _build_peers() -> tuple[tuple[int, ...], ...]:
    peers: list[set[int]] = [set() for _ in CELLS]
    for group in GROUPS:
        for cell in group:
            peers[cell].update(member for member in group if member != cell)
    return tuple(tuple(sorted(peer_set)) for peer_set in peers)


PEERS = _build_peers()


def solved_cube() -> list[int]:
    """Return a constructive completion satisfying all 486 groups."""
    result = []
    for x in range(SIZE):
        block_x, inner_x = divmod(x, 3)
        for y in range(SIZE):
            block_y, inner_y = divmod(y, 3)
            for z in range(SIZE):
                block_z, inner_z = divmod(z, 3)
                u = (inner_x + block_y + block_z + inner_z) % 3
                v = (inner_y + inner_z + block_x) % 3
                result.append(3 * u + v + 1)
    return result


def demo_puzzle() -> list[int]:
    """Return a deterministic, valid high-clue puzzle for the visual demo."""
    puzzle = solved_cube()
    for cell in CELLS:
        x, y, z = cell // 81, (cell % 81) // 9, cell % 9
        if (x * 17 + y * 11 + z * 7) % 13 == 0 or (x + 2 * y + 3 * z) % 29 == 0:
            puzzle[cell] = 0
    return puzzle


def generate_cube_puzzle(
    difficulty: str = "medium", seed: int | None = None
) -> tuple[list[int], int]:
    """Generate a randomized puzzle, retaining a clue only when uniqueness remains."""
    target_blanks = {"easy": 80, "medium": 160, "hard": 240}.get(difficulty)
    if target_blanks is None:
        raise ValueError("difficulty must be easy, medium, or hard")

    solution = solved_cube()
    rng = random.Random(seed)

    # Sudoku-preserving axis symmetries: shuffle the three bands, then positions
    # inside each band. Applying them independently keeps every line and box valid.
    def axis_permutation() -> list[int]:
        bands = list(range(3))
        rng.shuffle(bands)
        permutation = []
        for band in bands:
            positions = [0, 1, 2]
            rng.shuffle(positions)
            permutation.extend(band * 3 + position for position in positions)
        return permutation

    x_map, y_map, z_map = axis_permutation(), axis_permutation(), axis_permutation()
    digit_map = list(range(1, SIZE + 1))
    rng.shuffle(digit_map)
    randomized = [0] * CELL_COUNT
    for x in range(SIZE):
        for y in range(SIZE):
            for z in range(SIZE):
                original = solution[cell_id(x_map[x], y_map[y], z_map[z])]
                randomized[cell_id(x, y, z)] = digit_map[original - 1]

    puzzle = randomized[:]
    cells = list(CELLS)
    rng.shuffle(cells)
    blanks = 0
    for cell in cells:
        if blanks >= target_blanks:
            break
        clue = puzzle[cell]
        puzzle[cell] = 0
        if count_cube_solutions(puzzle, limit=2) == 1:
            blanks += 1
        else:
            puzzle[cell] = clue
    return puzzle, blanks


def is_valid_cube(cube: Any) -> bool:
    """Check a flat 729-value cube for shape, range, and clue conflicts."""
    if not isinstance(cube, list) or len(cube) != CELL_COUNT:
        return False
    if any(type(value) is not int or value not in range(SIZE + 1) for value in cube):
        return False
    for group in GROUPS:
        filled = [cube[cell] for cell in group if cube[cell]]
        if len(filled) != len(set(filled)):
            return False
    return True


def _initial_domains(cube: list[int]) -> list[set[int]] | None:
    domains: list[set[int]] = []
    for cell, value in enumerate(cube):
        if value:
            domains.append({value})
            continue
        used = {cube[peer] for peer in PEERS[cell] if cube[peer]}
        candidates = DIGITS - used
        if not candidates:
            return None
        domains.append(candidates)
    return domains


def _emit(events: list[dict[str, Any]] | None, event: dict[str, Any]) -> None:
    if events is None or (events and events[-1].get("type") == "truncated"):
        return
    if len(events) < EVENT_LIMIT:
        events.append(event)
    else:
        events.append({"type": "truncated", "limit": EVENT_LIMIT})


def _propagate(
    domains: list[set[int]],
    events: list[dict[str, Any]] | None = None,
    stats: dict[str, int] | None = None,
) -> bool:
    """Enforce AC-3 for pairwise not-equal peer constraints via singleton arcs."""
    queue = deque((cell, next(iter(domain))) for cell, domain in enumerate(domains) if len(domain) == 1)
    processed: set[tuple[int, int]] = set()
    while queue:
        cell, digit = queue.popleft()
        arc = (cell, digit)
        if arc in processed:
            continue
        processed.add(arc)
        for peer in PEERS[cell]:
            peer_domain = domains[peer]
            if digit not in peer_domain:
                continue
            if len(peer_domain) == 1:
                _emit(events, {"type": "contradiction", "coords": cell_coords(peer), "value": digit})
                return False
            peer_domain.remove(digit)
            if stats is not None:
                stats["values_removed"] += 1
            _emit(events, {
                "type": "candidate_removed",
                "coords": cell_coords(peer),
                "candidate": digit,
                "because": cell_coords(cell),
                "algorithm": "AC-3",
            })
            if len(peer_domain) == 1:
                forced = next(iter(peer_domain))
                queue.append((peer, forced))
                _emit(events, {
                    "type": "place",
                    "coords": cell_coords(peer),
                    "value": forced,
                    "kind": "forced",
                    "algorithm": "AC-3",
                })
    return True


def _search(
    domains: list[set[int]],
    events: list[dict[str, Any]] | None,
    stats: dict[str, int],
) -> list[int] | None:
    stats["search_nodes"] += 1
    if not _propagate(domains, events, stats):
        return None

    unresolved = [cell for cell, domain in enumerate(domains) if len(domain) > 1]
    if not unresolved:
        return [next(iter(domain)) for domain in domains]

    cell = min(unresolved, key=lambda item: (len(domains[item]), -sum(len(domains[peer]) > 1 for peer in PEERS[item])))
    for digit in sorted(domains[cell]):
        branch_start = len(events) if events is not None else 0
        baseline_singletons = {index for index, domain in enumerate(domains) if len(domain) == 1}
        child = [domain.copy() for domain in domains]
        child[cell] = {digit}
        stats["decisions"] += 1
        _emit(events, {
            "type": "place",
            "coords": cell_coords(cell),
            "value": digit,
            "kind": "guess",
            "algorithm": "MRV",
        })
        result = _search(child, events, stats)
        if result is not None:
            return result

        stats["backtracks"] += 1
        if events is not None:
            touched_cells = {
                cell_id(event["coords"]["x"], event["coords"]["y"], event["coords"]["z"])
                for event in events[branch_start:]
                if event.get("type") in {"place", "candidate_removed"} and "coords" in event
            }
            cleared = touched_cells - baseline_singletons
            _emit(events, {
                "type": "backtrack",
                "coords": cell_coords(cell),
                "value": digit,
                "clear": [cell_coords(index) for index in sorted(cleared)],
                "restore": [
                    {"coords": cell_coords(index), "candidates": sorted(domain)}
                    for index, domain in enumerate(domains)
                    if index in touched_cells
                ],
                "algorithm": "backtracking",
            })
    return None


def solve_cube(
    cube: list[int], record_events: bool = True
) -> tuple[list[int] | None, list[dict[str, Any]], dict[str, int]]:
    """Solve a valid cube in place-independent fashion; return solution, events, stats."""
    events: list[dict[str, Any]] | None = [] if record_events else None
    stats = {"search_nodes": 0, "decisions": 0, "backtracks": 0, "values_removed": 0}
    if not is_valid_cube(cube):
        return None, ([{"type": "rejected", "algorithm": "validation"}] if record_events else []), stats
    domains = _initial_domains(cube)
    if domains is None:
        return None, events or [], stats
    for cell, value in enumerate(cube):
        if value:
            continue
        removed = DIGITS - domains[cell]
        stats["values_removed"] += len(removed)
        for candidate in sorted(removed):
            _emit(events, {
                "type": "candidate_removed",
                "coords": cell_coords(cell),
                "candidate": candidate,
                "algorithm": "AC-3",
            })
        if len(domains[cell]) == 1:
            _emit(events, {
                "type": "place",
                "coords": cell_coords(cell),
                "value": next(iter(domains[cell])),
                "kind": "forced",
                "algorithm": "AC-3",
            })
    solution = _search(domains, events, stats)
    return solution, events or [], stats


def solve_forward_checking(
    cube: list[int], record_events: bool = True
) -> tuple[list[int] | None, list[dict[str, Any]], dict[str, int]]:
    """Solve with MRV + least-constraining-value and forward checking only."""
    events: list[dict[str, Any]] | None = [] if record_events else None
    stats = {"search_nodes": 0, "decisions": 0, "backtracks": 0, "values_removed": 0}
    if not is_valid_cube(cube):
        return None, ([{"type": "rejected", "algorithm": "validation"}] if record_events else []), stats

    domains = _initial_domains(cube)
    if domains is None:
        return None, [], stats
    stats["values_removed"] = sum(
        SIZE - len(domains[cell]) for cell in CELLS if cube[cell] == 0
    )
    if events is not None:
        for cell, value in enumerate(cube):
            if value == 0:
                for candidate in sorted(DIGITS - domains[cell]):
                    _emit(events, {"type": "candidate_removed", "coords": cell_coords(cell), "candidate": candidate, "algorithm": "forward-checking"})

    def search(current: list[set[int]]) -> list[int] | None:
        stats["search_nodes"] += 1
        unresolved = [cell for cell, domain in enumerate(current) if len(domain) > 1]
        if not unresolved:
            if any(not domain for domain in current):
                return None
            return [next(iter(domain)) for domain in current]

        cell = min(
            unresolved,
            key=lambda item: (
                len(current[item]),
                -sum(len(current[peer]) > 1 for peer in PEERS[item]),
            ),
        )
        # LCV tries the value that rules out the fewest options in unassigned peers.
        options = sorted(
            current[cell],
            key=lambda digit: sum(digit in current[peer] for peer in PEERS[cell]),
        )
        for digit in options:
            stats["decisions"] += 1
            branch = [domain.copy() for domain in current]
            branch[cell] = {digit}
            _emit(events, {"type": "place", "coords": cell_coords(cell), "value": digit, "kind": "guess", "algorithm": "MRV + LCV"})
            failed = False
            for peer in PEERS[cell]:
                if digit not in branch[peer]:
                    continue
                if len(branch[peer]) == 1:
                    failed = True
                    break
                branch[peer].remove(digit)
                stats["values_removed"] += 1
                _emit(events, {"type": "candidate_removed", "coords": cell_coords(peer), "candidate": digit, "because": cell_coords(cell), "algorithm": "forward-checking"})
                if not branch[peer]:
                    failed = True
                    break
            result = None if failed else search(branch)
            if result is not None:
                return result
            stats["backtracks"] += 1
            _emit(events, {
                "type": "backtrack",
                "coords": cell_coords(cell),
                "value": digit,
                "clear": [cell_coords(index) for index in range(CELL_COUNT) if cube[index] == 0],
                "restore": [
                    {"coords": cell_coords(index), "candidates": sorted(domain)}
                    for index, domain in enumerate(current)
                ],
                "algorithm": "forward-checking",
            })
        return None

    solution = search(domains)
    return solution, events or [], stats


def solve_dlx(
    cube: list[int], record_events: bool = True
) -> tuple[list[int] | None, list[dict[str, Any]], dict[str, int]]:
    """Solve the cube as exact cover using Algorithm X with Dancing Links."""
    stats = {"search_nodes": 0, "decisions": 0, "backtracks": 0, "values_removed": 0, "forced_assignments": 0}
    if not is_valid_cube(cube):
        return None, ([{"type": "rejected", "algorithm": "validation"}] if record_events else []), stats

    column_count = CELL_COUNT + len(GROUPS) * SIZE
    root = 0
    left = list(range(column_count + 1))
    right = list(range(column_count + 1))
    up = list(range(column_count + 1))
    down = list(range(column_count + 1))
    column = [0] * (column_count + 1)
    column_size = [0] * (column_count + 1)
    row_id_for_node = [-1] * (column_count + 1)
    for header in range(1, column_count + 1):
        left[header] = header - 1
        right[header] = header + 1 if header < column_count else root
    right[root] = 1 if column_count else root
    left[root] = column_count

    def add_matrix_row(row_id: int, columns: tuple[int, ...]) -> None:
        first = -1
        for col_id in columns:
            header = col_id + 1
            node = len(left)
            left.append(node)
            right.append(node)
            up.append(up[header])
            down.append(header)
            column.append(header)
            column_size.append(0)
            row_id_for_node.append(row_id)
            down[up[header]] = node
            up[header] = node
            column_size[header] += 1
            if first < 0:
                first = node
            else:
                previous = left[first]
                right[previous] = node
                left[node] = previous
                right[node] = first
                left[first] = node

    for cell in CELLS:
        digits = (cube[cell],) if cube[cell] else range(1, SIZE + 1)
        for digit in digits:
            covered_columns = (cell,) + tuple(
                CELL_COUNT + group_id * SIZE + digit - 1
                for group_id in CELL_GROUP_IDS[cell]
            )
            add_matrix_row(cell * SIZE + digit - 1, covered_columns)

    def cover(header: int) -> None:
        right[left[header]] = right[header]
        left[right[header]] = left[header]
        row = down[header]
        while row != header:
            node = right[row]
            while node != row:
                down[up[node]] = down[node]
                up[down[node]] = up[node]
                column_size[column[node]] -= 1
                node = right[node]
            row = down[row]

    def uncover(header: int) -> None:
        row = up[header]
        while row != header:
            node = left[row]
            while node != row:
                column_size[column[node]] += 1
                down[up[node]] = node
                up[down[node]] = node
                node = left[node]
            row = up[row]
        right[left[header]] = header
        left[right[header]] = header

    selected_rows: list[int] = []

    def search() -> bool:
        stats["search_nodes"] += 1
        if right[root] == root:
            return True
        best = right[root]
        header = right[best]
        while header != root:
            if column_size[header] < column_size[best]:
                best = header
            header = right[header]
        if column_size[best] == 0:
            return False
        cover(best)
        row = down[best]
        while row != best:
            selected_rows.append(row_id_for_node[row])
            if column_size[best] == 1:
                stats["forced_assignments"] += 1
            else:
                stats["decisions"] += 1
            node = right[row]
            while node != row:
                cover(column[node])
                node = right[node]
            if search():
                return True
            node = left[row]
            while node != row:
                uncover(column[node])
                node = left[node]
            selected_rows.pop()
            stats["backtracks"] += 1
            row = down[row]
        uncover(best)
        return False

    found = search()
    solution = [0] * CELL_COUNT if found else None
    events: list[dict[str, Any]] = []
    if solution is not None:
        for row_id in selected_rows:
            cell, digit_index = divmod(row_id, SIZE)
            digit = digit_index + 1
            solution[cell] = digit
            if record_events and cube[cell] == 0:
                events.append({"type": "place", "coords": cell_coords(cell), "value": digit, "kind": "exact-cover", "algorithm": "DLX / Algorithm X"})
    return solution, events, stats


def _group_has_matching(
    group: tuple[int, ...],
    domains: list[set[int]],
    forced_cell: int | None = None,
    forced_digit: int | None = None,
) -> bool:
    """Return whether a 9-cell all-different group admits a perfect matching."""
    matched_cell: dict[int, int] = {}
    if forced_cell is not None and forced_digit is not None:
        if forced_digit not in domains[forced_cell]:
            return False
        matched_cell[forced_digit] = forced_cell

    ordered_cells = sorted(
        (cell for cell in group if cell != forced_cell),
        key=lambda cell: len(domains[cell]),
    )

    def augment(cell: int, seen: set[int]) -> bool:
        for digit in domains[cell]:
            if digit == forced_digit or digit in seen:
                continue
            seen.add(digit)
            previous = matched_cell.get(digit)
            if previous is None or augment(previous, seen):
                matched_cell[digit] = cell
                return True
        return False

    return all(augment(cell, set()) for cell in ordered_cells)


def solve_alldifferent_gac(
    cube: list[int], record_events: bool = True
) -> tuple[list[int] | None, list[dict[str, Any]], dict[str, int]]:
    """Solve using generalized arc consistency on all 486 global constraints.

    A candidate remains in a cell only if that cell/value edge belongs to a
    perfect matching of each incident all-different group (matching-based GAC).
    """
    events: list[dict[str, Any]] | None = [] if record_events else None
    stats = {"search_nodes": 0, "decisions": 0, "backtracks": 0, "values_removed": 0, "propagation_passes": 0}
    if not is_valid_cube(cube):
        return None, ([{"type": "rejected", "algorithm": "validation"}] if record_events else []), stats
    initial = _initial_domains(cube)
    if initial is None:
        return None, [], stats
    for cell, value in enumerate(cube):
        if value:
            continue
        removed = DIGITS - initial[cell]
        stats["values_removed"] += len(removed)
        for digit in sorted(removed):
            _emit(events, {
                "type": "candidate_removed",
                "coords": cell_coords(cell),
                "candidate": digit,
                "algorithm": "AllDifferent GAC",
            })
        if len(initial[cell]) == 1:
            _emit(events, {
                "type": "place",
                "coords": cell_coords(cell),
                "value": next(iter(initial[cell])),
                "kind": "forced",
                "algorithm": "AllDifferent GAC",
            })

    def propagate(domains: list[set[int]]) -> bool:
        changed = True
        while changed:
            changed = False
            stats["propagation_passes"] += 1
            for group_id, group in enumerate(GROUPS):
                for cell in group:
                    candidates = tuple(domains[cell])
                    for digit in candidates:
                        if digit not in domains[cell]:
                            continue
                        if _group_has_matching(group, domains, cell, digit):
                            continue
                        if len(domains[cell]) == 1:
                            _emit(events, {"type": "contradiction", "coords": cell_coords(cell), "value": digit, "algorithm": "AllDifferent GAC"})
                            return False
                        domains[cell].remove(digit)
                        stats["values_removed"] += 1
                        changed = True
                        _emit(events, {
                            "type": "candidate_removed",
                            "coords": cell_coords(cell),
                            "candidate": digit,
                            "constraint": group_id,
                            "algorithm": "AllDifferent GAC",
                        })
                        if not domains[cell]:
                            return False
                        if len(domains[cell]) == 1:
                            _emit(events, {
                                "type": "place",
                                "coords": cell_coords(cell),
                                "value": next(iter(domains[cell])),
                                "kind": "forced",
                                "algorithm": "AllDifferent GAC",
                            })
        return True

    def search(domains: list[set[int]]) -> list[int] | None:
        stats["search_nodes"] += 1
        if not propagate(domains):
            return None
        unresolved = [cell for cell, domain in enumerate(domains) if len(domain) > 1]
        if not unresolved:
            return [next(iter(domain)) for domain in domains]
        cell = min(
            unresolved,
            key=lambda item: (len(domains[item]), -sum(len(domains[peer]) > 1 for peer in PEERS[item])),
        )
        for digit in sorted(domains[cell]):
            child = [domain.copy() for domain in domains]
            child[cell] = {digit}
            stats["decisions"] += 1
            _emit(events, {"type": "place", "coords": cell_coords(cell), "value": digit, "kind": "guess", "algorithm": "AllDifferent GAC + MRV"})
            result = search(child)
            if result is not None:
                return result
            stats["backtracks"] += 1
            _emit(events, {
                "type": "backtrack",
                "coords": cell_coords(cell),
                "value": digit,
                "clear": [cell_coords(index) for index in CELLS if cube[index] == 0],
                "restore": [
                    {"coords": cell_coords(index), "candidates": sorted(domain)}
                    for index, domain in enumerate(domains)
                ],
                "algorithm": "AllDifferent GAC",
            })
        return None

    solution = search(initial)
    return solution, events or [], stats


def _count(domains: list[set[int]], limit: int) -> int:
    if not _propagate(domains):
        return 0
    unresolved = [cell for cell, domain in enumerate(domains) if len(domain) > 1]
    if not unresolved:
        return 1
    cell = min(unresolved, key=lambda item: len(domains[item]))
    total = 0
    for digit in domains[cell]:
        child = [domain.copy() for domain in domains]
        child[cell] = {digit}
        total += _count(child, limit - total)
        if total >= limit:
            break
    return total


def count_cube_solutions(cube: list[int], limit: int = 2) -> int:
    """Count solutions up to ``limit`` (2 distinguishes unique from ambiguous)."""
    if type(limit) is not int or limit < 1 or not is_valid_cube(cube):
        return 0
    domains = _initial_domains(cube)
    return 0 if domains is None else _count(domains, limit)
