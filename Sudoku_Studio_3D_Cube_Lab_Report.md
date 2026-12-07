# Sudoku Studio — 3D Cube Lab Project Report

**Team NULL** · Umap Utkarsh (B24CS049) · Ankit Yadav (B24CS005) · Anshul Singh (B24CS006) · Ayush Trar (B24ME008)

Project snapshot: 4 December 2026.

## Executive summary

Sudoku Studio retains the classic 9×9 app and adds a browser-based 9×9×9 Cube Lab. Users can rotate a 729-cell lattice, inspect X/Y/Z slabs, edit clues, select any of four exact solvers, replay structured deductions, and compare algorithms.

## Model and interaction

The cube contains 729 cells, 243 straight lines and 243 planar 3×3 boxes (486 all-different groups). Each cell participates in three lines and three boxes and has 36 peers. X/Y/Z navigation offers sliders, step controls, Cube/Peel/Ghost/Isolate/All 9/Flat 2D views, exploded layers, cell candidates, clue editing, and conflict validation.

## Solvers

1. AC-3 + MRV with backtracking.
2. Forward checking + MRV/LCV.
3. Matching-based AllDifferent GAC + MRV.
4. Dancing Links / Algorithm X.

Each solver can be selected for solving and provides algorithm-specific metrics/events for replay. Puzzle generation targets 80/160/240 blanks for easy/medium/hard and preserves uniqueness.

## Captured benchmark results

Seeded easy/medium/hard suite: 3 puzzles, one warm-up and 3 interleaved trials per solver/puzzle. All four methods returned valid results for all puzzles. Median timings in this captured run: AC-3 + MRV 1.1898 ms; Forward checking + MRV/LCV 0.5279 ms; AllDifferent GAC + MRV 28.1926 ms; DLX 46.1793 ms. Forward checking was fastest on this small corpus, not necessarily in general. Timings and counters are machine/puzzle dependent.

## Verification and limitations

11/11 unit tests passed; JavaScript syntax, Flask routes, generation, solving, and browser interactions were checked. Difficulty names are blank-count targets, and the benchmark corpus is too small for broad performance claims. Future work: larger versioned corpus, machine metadata, and replay-state equivalence tests across all solvers.

## Screenshots

![3D Cube Lab overview](presentation_assets/cube_lab_overview.png)

![All X-axis layers](presentation_assets/cube_lab_all_x_layers.png)

![Flat-slice clue editing](presentation_assets/cube_lab_flat_slice_edit.png)

![Benchmark results](presentation_assets/cube_lab_benchmark_results.png)
