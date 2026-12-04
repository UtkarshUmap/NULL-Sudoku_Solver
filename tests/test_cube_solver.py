import unittest

from cube_solver import (
    BOXES,
    GROUPS,
    LINES,
    PEERS,
    EVENT_LIMIT,
    _emit,
    _group_has_matching,
    count_cube_solutions,
    demo_puzzle,
    generate_cube_puzzle,
    is_valid_cube,
    solve_alldifferent_gac,
    solve_dlx,
    solve_cube,
    solve_forward_checking,
    solved_cube,
)


class CubeSolverTests(unittest.TestCase):
    def test_event_limit_marks_truncated_replays_once(self):
        events = [{"type": "candidate_removed"}] * EVENT_LIMIT

        _emit(events, {"type": "place"})
        _emit(events, {"type": "place"})

        self.assertEqual(len(events), EVENT_LIMIT + 1)
        self.assertEqual(events[-1], {"type": "truncated", "limit": EVENT_LIMIT})

    def test_constraint_model_matches_cube_rules(self):
        self.assertEqual(len(LINES), 243)
        self.assertEqual(len(BOXES), 243)
        self.assertEqual(len(GROUPS), 486)
        self.assertTrue(all(len(peers) == 36 for peers in PEERS))

    def test_constructed_solution_satisfies_every_group(self):
        solution = solved_cube()
        self.assertTrue(is_valid_cube(solution))
        self.assertTrue(all({solution[cell] for cell in group} == set(range(1, 10)) for group in GROUPS))

    def test_demo_puzzle_has_one_solution_and_emits_replay_events(self):
        puzzle = demo_puzzle()
        self.assertTrue(is_valid_cube(puzzle))
        self.assertEqual(count_cube_solutions(puzzle, limit=2), 1)

        solution, events, stats = solve_cube(puzzle)

        self.assertEqual(solution, solved_cube())
        self.assertGreater(len(events), 0)
        self.assertIn("candidate_removed", {event["type"] for event in events})
        self.assertIn("place", {event["type"] for event in events})
        self.assertEqual(stats["backtracks"], 0)

    def test_solve_endpoint_runs_each_selected_algorithm(self):
        from app import app

        client = app.test_client()
        for algorithm in ("ac3_mrv", "forward_checking", "alldifferent_gac", "dlx"):
            with self.subTest(algorithm=algorithm):
                response = client.post("/api/cube/solve", json={"puzzle": demo_puzzle(), "algorithm": algorithm})
                self.assertEqual(response.status_code, 200)
                result = response.get_json()
                self.assertTrue(result["solved"])
                self.assertEqual(result["algorithm"], algorithm)
                self.assertTrue(result["algorithm_name"])
                self.assertTrue(is_valid_cube(result["solution"]))
                self.assertTrue(result["events"])

        invalid = client.post("/api/cube/solve", json={"puzzle": demo_puzzle(), "algorithm": "unknown"})
        self.assertEqual(invalid.status_code, 400)

    def test_duplicate_peer_clue_is_rejected(self):
        puzzle = solved_cube()
        puzzle[1] = puzzle[0]
        self.assertFalse(is_valid_cube(puzzle))
        self.assertEqual(count_cube_solutions(puzzle, limit=2), 0)

    def test_generated_puzzle_has_requested_blanks_and_unique_solution(self):
        puzzle, blanks = generate_cube_puzzle("easy", seed=1729)
        repeated_puzzle, repeated_blanks = generate_cube_puzzle("easy", seed=1729)
        self.assertEqual(blanks, 80)
        self.assertEqual(repeated_blanks, blanks)
        self.assertEqual(repeated_puzzle, puzzle)
        self.assertEqual(puzzle.count(0), blanks)
        self.assertTrue(is_valid_cube(puzzle))
        self.assertEqual(count_cube_solutions(puzzle, limit=2), 1)

    def test_all_research_algorithms_solve_same_cube(self):
        puzzle = demo_puzzle()
        for solver in (solve_cube, solve_forward_checking, solve_alldifferent_gac, solve_dlx):
            with self.subTest(solver=solver.__name__):
                solution, _events, stats = solver(puzzle, record_events=False)
                self.assertIsNotNone(solution)
                self.assertTrue(is_valid_cube(solution))
                self.assertTrue(all(not clue or solution[cell] == clue for cell, clue in enumerate(puzzle)))
                self.assertGreater(stats["search_nodes"], 0)

    def test_comparison_endpoint_reports_four_correct_algorithms(self):
        from app import app

        client = app.test_client()
        response = client.post("/api/cube/compare", json={"puzzle": demo_puzzle()})
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["trials_per_puzzle"], 5)
        self.assertEqual(len(result["algorithms"]), 4)
        self.assertTrue(all(algorithm["correct"] for algorithm in result["algorithms"]))
        self.assertTrue(all(algorithm["min_ms"] <= algorithm["median_ms"] <= algorithm["max_ms"] for algorithm in result["algorithms"]))
        dlx = next(algorithm for algorithm in result["algorithms"] if algorithm["id"] == "dlx")
        self.assertIsNone(dlx["values_removed"])

    def test_all_different_gac_prunes_unsupported_hall_candidates(self):
        domains = [{digit for digit in range(1, 10)} for _ in range(729)]
        group = LINES[0]
        domains[group[0]] = {1, 2}
        domains[group[1]] = {1, 2}
        domains[group[2]] = {1, 2, 3}
        self.assertFalse(_group_has_matching(group, domains, group[2], 1))
        self.assertFalse(_group_has_matching(group, domains, group[2], 2))
        self.assertTrue(_group_has_matching(group, domains, group[2], 3))

    def test_reproducible_benchmark_suite_reports_three_difficulties(self):
        from app import app

        client = app.test_client()
        first = client.post("/api/cube/benchmark-suite", json={})
        self.assertEqual(first.status_code, 200)
        result = first.get_json()
        self.assertEqual(result["suite"], ["easy", "medium", "hard"])
        self.assertEqual(result["puzzle_count"], 3)
        self.assertEqual(result["trials_per_puzzle"], 3)
        self.assertEqual(len(result["algorithms"]), 4)
        self.assertTrue(all(algorithm["correct"] for algorithm in result["algorithms"]))


if __name__ == "__main__":
    unittest.main()
