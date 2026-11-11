"""Flask web application for deploying Sudoku Studio on Render."""

from time import perf_counter

from flask import Flask, jsonify, render_template, request

from solver import generate_puzzle, is_valid_grid, solve_sudoku

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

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


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/api/example")
def example():
    return jsonify(puzzle=EXAMPLE_PUZZLE)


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
