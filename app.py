"""Flask web application for deploying Sudoku Studio on Render."""

from statistics import median
from time import perf_counter
import random

from flask import Flask, jsonify, render_template, request

from cube_solver import (
    count_cube_solutions,
    demo_puzzle,
    generate_cube_puzzle,
    is_valid_cube,
    solve_alldifferent_gac,
    solve_cube,
    solve_dlx,
    solve_forward_checking,
)
from solver import generate_puzzle, is_valid_grid, solve_sudoku

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0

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
DIFFICULTY_BLANKS = {"easy": 35, "medium": 45, "hard": 52}
MAX_TRACE_STEPS = 5000


class LimitedTrace(list):
    """List-like solver trace that prevents oversized API responses."""

    def __init__(self, limit):
        super().__init__()
        self.limit = limit
        self.truncated = False

    def append(self, item):
        if len(self) < self.limit:
            super().append(item)
        else:
            self.truncated = True


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/cube")
def cube_lab():
    """Serve the interactive 3D Sudoku constraint viewer."""
    return render_template("cube.html")


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/api/example")
def example():
    return jsonify(puzzle=EXAMPLE_PUZZLE)


@app.get("/api/cube/example")
def cube_example():
    """Return a high-clue 3D sample puzzle for the cube viewer."""
    return jsonify(puzzle=demo_puzzle())


@app.post("/api/cube/generate")
def generate_cube_route():
    """Generate a random 3D puzzle and certify that it has a unique solution."""
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify(error="Send an optional difficulty: easy, medium, or hard."), 400
    difficulty = data.get("difficulty", "medium")
    if difficulty not in {"easy", "medium", "hard"}:
        return jsonify(error="Difficulty must be easy, medium, or hard."), 400
    puzzle, blanks = generate_cube_puzzle(difficulty)
    return jsonify(puzzle=puzzle, difficulty=difficulty, blanks=blanks, unique=True)


@app.post("/api/cube/solve")
def solve_cube_route():
    """Solve a flat 729-cell cube with the requested exact algorithm."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Send the cube as JSON with a flat 729-value 'puzzle' array."), 400

    puzzle = data.get("puzzle")
    if not is_valid_cube(puzzle):
        return jsonify(
            error="Invalid cube. Provide 729 values from 0 to 9 with no duplicate clues in any line or box.",
            events=[{"type": "rejected", "algorithm": "validation"}],
        ), 400

    algorithm_id = data.get("algorithm", "ac3_mrv")
    algorithm_specs = {
        "ac3_mrv": ("AC-3 + MRV", solve_cube),
        "forward_checking": ("Forward checking + MRV/LCV", solve_forward_checking),
        "alldifferent_gac": ("AllDifferent GAC + MRV", solve_alldifferent_gac),
        "dlx": ("Dancing Links (Algorithm X)", solve_dlx),
    }
    if algorithm_id not in algorithm_specs:
        return jsonify(error="Algorithm must be ac3_mrv, forward_checking, alldifferent_gac, or dlx."), 400

    algorithm_name, solver = algorithm_specs[algorithm_id]
    started = perf_counter()
    solution, events, stats = solver(puzzle)
    solution_count = count_cube_solutions(puzzle, limit=2) if solution is not None else 0
    elapsed_seconds = round(perf_counter() - started, 6)
    return jsonify(
        solved=solution is not None,
        algorithm=algorithm_id,
        algorithm_name=algorithm_name,
        unique=solution_count == 1,
        solution_count=solution_count,
        solution=solution,
        elapsed_seconds=elapsed_seconds,
        events=events,
        stats=stats,
        message=(
            "Cube solved with a unique completion."
            if solution is not None and solution_count == 1
            else "Cube solved, but the clues allow multiple completions."
            if solution is not None
            else "These clues are valid, but the cube has no solution."
        ),
    )


@app.post("/api/cube/compare")
def compare_cube_algorithms():
    """Run exact solver variants on the same cube and report median metrics."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Send the cube as JSON with a flat 729-value 'puzzle' array."), 400
    puzzle = data.get("puzzle")
    if not is_valid_cube(puzzle):
        return jsonify(error="Invalid cube. Check dimensions, values, and duplicate clues."), 400
    return jsonify(_benchmark_cube_set([puzzle], trials=5))


def _benchmark_cube_set(puzzles: list[list[int]], trials: int) -> dict:
    """Interleave exact solver benchmarks across a fixed list of cube puzzles."""
    algorithm_specs = (
        ("ac3_mrv", "AC-3 + MRV", solve_cube),
        ("forward_checking", "Forward checking + MRV/LCV", solve_forward_checking),
        ("alldifferent_gac", "AllDifferent GAC + MRV", solve_alldifferent_gac),
        ("dlx", "Dancing Links (Algorithm X)", solve_dlx),
    )
    records = {
        algorithm_id: {"timings": [], "stats": [], "correct": []}
        for algorithm_id, _name, _solver in algorithm_specs
    }
    order_rng = random.Random(20261204)

    for puzzle in puzzles:
        for _algorithm_id, _name, solver in algorithm_specs:
            solver(puzzle, record_events=False)
        for _trial in range(trials):
            order = list(algorithm_specs)
            order_rng.shuffle(order)
            for algorithm_id, _name, solver in order:
                started = perf_counter()
                solution, _events, stats = solver(puzzle, record_events=False)
                records[algorithm_id]["timings"].append((perf_counter() - started) * 1000)
                records[algorithm_id]["stats"].append(stats)
                records[algorithm_id]["correct"].append(
                    solution is not None
                    and is_valid_cube(solution)
                    and all(not clue or solution[cell] == clue for cell, clue in enumerate(puzzle))
                )

    results = []
    for algorithm_id, name, _solver in algorithm_specs:
        timings = records[algorithm_id]["timings"]
        stats_runs = records[algorithm_id]["stats"]
        results.append({
            "id": algorithm_id,
            "name": name,
            "median_ms": round(median(timings), 4),
            "min_ms": round(min(timings), 4),
            "max_ms": round(max(timings), 4),
            "search_nodes": int(median([run["search_nodes"] for run in stats_runs])),
            "decisions": int(median([run["decisions"] for run in stats_runs])),
            "backtracks": int(median([run["backtracks"] for run in stats_runs])),
            "values_removed": None if algorithm_id == "dlx" else int(median([run["values_removed"] for run in stats_runs])),
            "correct": all(records[algorithm_id]["correct"]),
        })
    baseline = next(result["median_ms"] for result in results if result["id"] == "ac3_mrv")
    for result in results:
        result["speedup_vs_ac3"] = round(baseline / max(result["median_ms"], 0.0001), 2)
    return {
        "algorithms": results,
        "puzzle_count": len(puzzles),
        "trials_per_puzzle": trials,
        "warmup_runs_per_puzzle": 1,
        "metric_note": f"Median and min–max over {trials} interleaved runs for each of {len(puzzles)} puzzles, after one warm-up per solver per puzzle. Timing includes solver setup, excludes HTTP and UI rendering.",
    }


@app.post("/api/cube/benchmark-suite")
def benchmark_cube_suite():
    """Run a reproducible easy/medium/hard 3D benchmark suite."""
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify(error="Send an optional JSON object."), 400
    puzzles = [
        generate_cube_puzzle("easy", seed=20261204)[0],
        generate_cube_puzzle("medium", seed=20261205)[0],
        generate_cube_puzzle("hard", seed=20261206)[0],
    ]
    result = _benchmark_cube_set(puzzles, trials=3)
    result["suite"] = ["easy", "medium", "hard"]
    return jsonify(result)


@app.post("/api/solve")
def solve():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Send the puzzle as JSON with a 9×9 'puzzle' array."), 400

    puzzle = data.get("puzzle")
    if not is_valid_grid(puzzle):
        return jsonify(
            error=(
                "Invalid puzzle. Enter a 9×9 grid using digits 1–9 and 0 for blanks; "
                "numbers must not repeat in any row, column, or 3×3 box."
            ),
            steps=["Rejected: the starting grid has invalid dimensions, values, or duplicate clues."],
        ), 400

    starting_grid = [row[:] for row in puzzle]
    working_grid = [row[:] for row in puzzle]
    steps = LimitedTrace(MAX_TRACE_STEPS)
    started = perf_counter()
    solved = solve_sudoku(working_grid, trace=steps)
    elapsed_seconds = round(perf_counter() - started, 4)

    response_steps = list(steps)
    if steps.truncated:
        response_steps.append("Trace truncated after 5,000 events to keep the response size manageable.")

    return jsonify(
        solved=solved,
        puzzle=starting_grid,
        solution=working_grid if solved else None,
        elapsed_seconds=elapsed_seconds,
        steps=response_steps,
        message="Puzzle solved." if solved else "These clues are valid, but the puzzle has no solution.",
    )


@app.post("/api/generate")
def generate():
    data = request.get_json(silent=True)
    if data is None:
        data = {}
    if not isinstance(data, dict):
        return jsonify(error="Send a JSON object with a difficulty value."), 400

    difficulty = data.get("difficulty", "medium")
    if difficulty not in DIFFICULTY_BLANKS:
        return jsonify(error="Difficulty must be easy, medium, or hard."), 400

    puzzle = generate_puzzle(DIFFICULTY_BLANKS[difficulty])
    return jsonify(puzzle=puzzle, difficulty=difficulty)


@app.errorhandler(413)
def request_too_large(_error):
    return jsonify(error="Request too large."), 413


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
