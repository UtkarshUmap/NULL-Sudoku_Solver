# Proof of Constructed Cube Validity and Puzzle Solvability

## 1. Direct Construction

Consider a 9 × 9 × 9 Sudoku cube. Let each coordinate from 0 to 8 be written using a block number and an inner position:

$$
x = 3b_x + i_x,
\qquad
y = 3b_y + i_y,
\qquad
z = 3b_z + i_z,
$$

where every block number and inner position is in $\{0,1,2\}$.

Define:

$$
u=(i_x+b_y+b_z+i_z)\pmod 3,
$$

$$
v=(i_y+i_z+b_x)\pmod 3.
$$

Then the digit stored at $(x,y,z)$ is:

$$
digit(x,y,z)=3u+v+1.
$$

This formula is the direct construction used by `solved_cube()` in `cube_solver.py`.

## 2. Digits 1–9 and the $(u,v)$ Representation

The formula

$$
(u,v)\mapsto 3u+v+1
$$

is a bijection from the nine pairs in $\{0,1,2\}^2$ to the digits $\{1,2,\ldots,9\}$.

Therefore, a group of nine cells contains every digit exactly once if and only if the nine cells produce all nine distinct $(u,v)$ pairs.

## 3. Proof That Every Constraint Group Is Valid

The cube has 243 straight lines and 243 planar 3 × 3 boxes, for 486 all-different groups in total.

### Lines

#### X-line

In an X-line, $y$ and $z$ are fixed and $x$ varies. Consequently, $(b_x,i_x)$ varies over all nine possible pairs.

In this line:

$$
u=i_x+c_1,
\qquad
v=b_x+c_2,
$$

where $c_1$ and $c_2$ are constants.

Given $(u,v)$, we recover:

$$
i_x=u-c_1,
\qquad
b_x=v-c_2.
$$

Thus, the mapping is one-to-one, so the line contains all nine $(u,v)$ pairs and therefore all digits 1–9 exactly once.

#### Y-line

In a Y-line, $x$ and $z$ are fixed and $y$ varies. Consequently, $(b_y,i_y)$ varies over all nine possible pairs.

In this line:

$$
u=b_y+c_1,
\qquad
v=i_y+c_2.
$$

Given $(u,v)$, both $b_y$ and $i_y$ are uniquely recoverable. Hence all nine digits occur exactly once.

#### Z-line

In a Z-line, $x$ and $y$ are fixed and $z$ varies. Consequently, $(b_z,i_z)$ varies over all nine possible pairs.

In this line:

$$
u=b_z+i_z+c_1,
\qquad
v=i_z+c_2.
$$

From $v$, we recover $i_z$. Substituting it into $u$ gives $b_z$. Therefore, $(b_z,i_z)$ is uniquely recoverable from $(u,v)$, and the Z-line contains every digit exactly once.

### Planar Boxes

In an $xy$, $xz$, or $yz$ planar box, the block number for the fixed axis remains constant, while the inner coordinates vary over every pair in the 3 × 3 box.

#### XY-box

In an XY-box, $z$ is fixed and $(i_x,i_y)$ varies over all nine pairs.

$$
u=i_x+c_1,
\qquad
v=i_y+c_2.
$$

These equations uniquely determine $(i_x,i_y)$, so the box contains all nine digits exactly once.

#### XZ-box

In an XZ-box, $y$ is fixed and $(i_x,i_z)$ varies over all nine pairs.

$$
u=i_x+i_z+c_1,
\qquad
v=i_z+c_2.
$$

From $v$, we obtain $i_z$; then $u$ uniquely determines $i_x$. Thus all nine $(u,v)$ pairs occur, and the box contains every digit exactly once.

#### YZ-box

In a YZ-box, $x$ is fixed and $(i_y,i_z)$ varies over all nine pairs.

$$
u=i_z+c_1,
\qquad
v=i_y+i_z+c_2.
$$

From $u$, we obtain $i_z$; then $v$ uniquely determines $i_y$. Again, the mapping is one-to-one and the box contains every digit exactly once.

## 4. Conclusion: A Valid Cube Exists

All six kinds of group satisfy the all-different rule:

- X-lines
- Y-lines
- Z-lines
- XY planar boxes
- XZ planar boxes
- YZ planar boxes

Therefore, every one of the 486 groups in the constructed cube contains every digit from 1 through 9 exactly once. The construction proves that a valid 9 × 9 × 9 Sudoku cube exists.

This is a direct constructive proof. No search, backtracking, constraint propagation, SAT solver, or randomized search is required to establish validity or to construct a solution.

## 5. Why the Generated Puzzles Have a Known Solution

`generate_cube_puzzle()` in `cube_solver.py` starts from `solved_cube()`. It may then apply:

- independent permutations of the three bands on each axis,
- independent permutations of positions inside each band on each axis, and
- a permutation that relabels digits.

Permuting bands and positions inside bands preserves every axis line and every 3 × 3 planar box. Digit relabelling replaces the digits consistently while keeping all digits distinct.

Consequently, every transformed completed cube remains valid under the 3D Sudoku rules.

The generator hides cells from this valid completed cube. Because no hidden-cell operation changes any digit that remains, the original completed cube is always a solution to the resulting puzzle.

## 6. Solvability and Uniqueness

The construction proves existence and solvability.

It does **not** prove that every puzzle made by hiding cells is uniquely solvable. Multiple completed grids can still satisfy a puzzle if too few clues are retained.

For that reason, `generate_cube_puzzle()` hides a clue only if

```python
count_cube_solutions(puzzle, limit=2) == 1
```

This bounded solution-count check verifies that the current puzzle has exactly one solution. It is the uniqueness guarantee for a generated puzzle, while the construction above guarantees that at least one solution always exists.

## 7. Sanitized Cube Generation Statement

In summary:

- The formula always constructs a valid completed 729-cell cube.
- The construction requires no search.
- Axis symmetries and digit relabelling preserve validity.
- A generated puzzle is always solvable because its hidden clues come from a known valid completed cube.
- Exact uniqueness is established separately by bounded solution counting with `count_cube_solutions(puzzle, limit=2)`.
