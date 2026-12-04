"""Build the Sudoku Studio AI project presentation."""

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
ASSETS = Path(__file__).resolve().parent
OUTPUT = ROOT / "Sudoku_Studio_AI_Project_Presentation.pptx"

# Palette: deep navy with a restrained blue/mint accent.
NAVY = "17243B"
NAVY_2 = "223655"
BLUE = "5368E8"
BLUE_DARK = "4055D1"
MINT = "36A78D"
INK = "1D2A43"
MUTED = "6F7D94"
PALE = "F4F6FA"
WHITE = "FFFFFF"
LINE = "E2E7F0"
SOFT_BLUE = "EEF0FF"
SOFT_MINT = "EAF7F2"
SOFT_RED = "FFF0F1"
RED = "C94B5B"
GOLD = "E3B75A"

W, H = 13.333, 7.5


def rgb(hex_value):
    return RGBColor.from_string(hex_value)


def set_background(slide, color=PALE):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = rgb(color)


def shape(slide, x, y, w, h, fill, line=None, radius=True, transparency=0):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    item = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    item.fill.solid()
    item.fill.fore_color.rgb = rgb(fill)
    item.fill.transparency = transparency
    if line:
        item.line.color.rgb = rgb(line)
        item.line.width = Pt(0.8)
    else:
        item.line.fill.background()
    return item


def text(slide, x, y, w, h, value, size=16, color=INK, bold=False,
         font="Aptos", align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP,
         margin=0, italic=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(margin)
    frame.margin_right = Inches(margin)
    frame.margin_top = Inches(margin)
    frame.margin_bottom = Inches(margin)
    frame.vertical_anchor = valign
    paragraphs = value.split("\n")
    for i, line in enumerate(paragraphs):
        paragraph = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.space_after = Pt(0)
        run = paragraph.add_run()
        run.text = line
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = rgb(color)
    return box


def line(slide, x1, y1, x2, y2, color=LINE, width=1.2):
    connector = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    connector.line.color.rgb = rgb(color)
    connector.line.width = Pt(width)
    return connector


def circle(slide, x, y, d, fill, line_color=None):
    item = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    item.fill.solid()
    item.fill.fore_color.rgb = rgb(fill)
    if line_color:
        item.line.color.rgb = rgb(line_color)
    else:
        item.line.fill.background()
    return item


def add_footer(slide, number, dark=False):
    color = "9AA8BF" if dark else "8995A9"
    line(slide, 0.62, 7.08, 12.72, 7.08, NAVY_2 if dark else LINE, 0.7)
    text(slide, 0.65, 7.13, 4.5, 0.18, "SUDOKU STUDIO  ·  AI GROUP PROJECT", 8, color, True)
    text(slide, 12.08, 7.12, 0.6, 0.2, f"{number:02d}", 9, color, True, align=PP_ALIGN.RIGHT)


def header(slide, number, section, title_value, subtitle=None):
    set_background(slide)
    text(slide, 0.66, 0.37, 6.4, 0.24, section.upper(), 9, BLUE, True)
    text(slide, 0.66, 0.72, 12.0, 0.62, title_value, 27, NAVY, True, "Aptos Display")
    if subtitle:
        text(slide, 0.68, 1.39, 11.9, 0.42, subtitle, 12, MUTED)
    add_footer(slide, number)


def add_pill(slide, x, y, w, label, fill=SOFT_BLUE, color=BLUE):
    shape(slide, x, y, w, 0.32, fill)
    text(slide, x + 0.08, y + 0.01, w - 0.16, 0.28, label, 8.5, color, True,
         align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)


def add_image_fit(slide, path, x, y, w, h, background=WHITE, pad=0.07):
    shape(slide, x, y, w, h, background, LINE, True)
    with Image.open(path) as image:
        iw, ih = image.size
    scale = min((w - 2 * pad) / iw, (h - 2 * pad) / ih)
    rw, rh = iw * scale, ih * scale
    slide.shapes.add_picture(
        str(path), Inches(x + (w - rw) / 2), Inches(y + (h - rh) / 2),
        width=Inches(rw), height=Inches(rh)
    )


def add_image_fill(slide, path, x, y, w, h):
    with Image.open(path) as image:
        iw, ih = image.size
    scale = max(w / iw, h / ih)
    rw, rh = iw * scale, ih * scale
    pic = slide.shapes.add_picture(
        str(path), Inches(x + (w - rw) / 2), Inches(y + (h - rh) / 2),
        width=Inches(rw), height=Inches(rh)
    )
    return pic


def screenshot_crops():
    """Crop browser-tool screenshots down to their actual visible viewport."""
    specs = {
        "website_home.png": (112, 0, 372, 358),
        "website_history.png": (0, 0, 480, 367),
        "website_trace.png": (0, 0, 480, 367),
    }
    outputs = {}
    for name, box in specs.items():
        source = ASSETS / name
        out = ASSETS / f"cropped_{name}"
        with Image.open(source) as image:
            x1, y1, x2, y2 = box
            x2 = min(x2, image.width)
            y2 = min(y2, image.height)
            image.crop((x1, y1, x2, y2)).save(out)
        outputs[name] = out
    return outputs


def add_card(slide, x, y, w, h, title_value, body_value, accent=BLUE,
             number=None, fill=WHITE):
    shape(slide, x, y, w, h, fill, LINE)
    if number is not None:
        circle(slide, x + 0.2, y + 0.2, 0.38, accent)
        text(slide, x + 0.2, y + 0.2, 0.38, 0.36, str(number), 10, WHITE, True,
             align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        tx, ty = x + 0.72, y + 0.22
    else:
        shape(slide, x + 0.22, y + 0.24, 0.07, 0.42, accent, radius=False)
        tx, ty = x + 0.4, y + 0.22
    text(slide, tx, ty, w - (tx - x) - 0.2, 0.42, title_value, 15, NAVY, True)
    text(slide, x + 0.24, y + 0.82, w - 0.48, h - 0.98, body_value, 11.5, MUTED)


def make_deck():
    images = screenshot_crops()
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    blank = prs.slide_layouts[6]

    # 1 — Cover
    slide = prs.slides.add_slide(blank)
    set_background(slide, NAVY)
    circle(slide, 9.2, -1.6, 5.2, NAVY_2)
    circle(slide, 10.1, 5.7, 2.8, "263A5B")
    text(slide, 0.78, 0.66, 5.8, 0.28, "ARTIFICIAL INTELLIGENCE  ·  PROJECT PRESENTATION", 9, "B8C3D7", True)
    text(slide, 0.78, 1.46, 6.2, 1.5, "Sudoku\nStudio", 39, WHITE, True, "Aptos Display")
    text(slide, 0.82, 3.18, 5.5, 0.7, "An explainable CSP solver using\nMRV, forward checking & backtracking", 17, "D5DDED")
    add_pill(slide, 0.82, 4.25, 1.55, "CONSTRAINT SEARCH", "2D4164", "DCE4F2")
    text(slide, 0.82, 5.02, 5.4, 0.25, "TEAM NULL", 9, "9EAFE0", True)
    text(slide, 0.82, 5.38, 5.5, 1.05,
         "Umap Utkarsh  ·  B24CS049\nAnkit Yadav  ·  B24CS005\nAnshul Singh  ·  B24CS006\nAyush Trar  ·  B24ME008",
         11, WHITE)
    shape(slide, 7.25, 0.72, 5.25, 6.02, "FFFFFF", "435572")
    add_image_fit(slide, images["website_home.png"], 7.40, 0.88, 4.95, 5.68, "FFFFFF", 0.05)
    text(slide, 7.40, 6.49, 4.95, 0.2, "LIVE WEB INTERFACE · LOCAL DEMO CAPTURE", 8, "9AA8BF", True, align=PP_ALIGN.CENTER)
    add_footer(slide, 1, True)

    # 2 — Problem framing
    slide = prs.slides.add_slide(blank)
    header(slide, 2, "01 · Problem", "A compact puzzle with a large search space",
           "The challenge is not only finding a solution—it is choosing a search order that avoids wasted work.")
    # Sudoku grid visual
    gx, gy, cell = 0.9, 2.15, 0.49
    sample = [["5", "", "", "6", "", "", "", "", ""],
              ["", "7", "", "", "9", "", "", "", ""],
              ["", "", "8", "", "", "", "", "6", ""],
              ["8", "", "", "", "6", "", "", "", "3"],
              ["", "", "", "8", "", "3", "", "", ""],
              ["7", "", "", "", "2", "", "", "", "6"],
              ["", "6", "", "", "", "", "2", "8", ""],
              ["", "", "", "4", "1", "9", "", "", ""],
              ["", "", "", "", "8", "", "", "7", "9"]]
    for r in range(9):
        for c in range(9):
            fill = SOFT_BLUE if sample[r][c] else WHITE
            shape(slide, gx + c * cell, gy + r * cell, cell - 0.015, cell - 0.015,
                  fill, BLUE if c % 3 == 0 or r % 3 == 0 else LINE, False)
            if sample[r][c]:
                text(slide, gx + c * cell, gy + r * cell + 0.04, cell - 0.015, cell - 0.05,
                     sample[r][c], 15, BLUE, True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    text(slide, 0.95, 6.67, 4.8, 0.2, "9 × 9 cells  ·  3 × 3 subgrids", 9, MUTED)
    add_card(slide, 6.45, 2.12, 2.75, 1.55, "81 variables", "One variable for each cell; filled clues are fixed assignments.", BLUE)
    add_card(slide, 9.45, 2.12, 2.95, 1.55, "Domains", "Each empty cell can take a legal digit from 1 to 9.", MINT)
    add_card(slide, 6.45, 3.95, 5.95, 1.55, "Constraints", "No digit repeats in any row, column, or 3 × 3 box. Each empty cell interacts with its peers.", BLUE)
    shape(slide, 6.45, 5.82, 5.95, 0.73, NAVY)
    text(slide, 6.72, 5.99, 5.45, 0.34,
         "Naive search can branch exponentially as cells are filled.", 13, WHITE, True,
         align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # 3 — CSP formulation
    slide = prs.slides.add_slide(blank)
    header(slide, 3, "02 · CSP model", "Represent Sudoku as a Constraint Satisfaction Problem",
           "CSP cleanly separates what must be solved (variables), what can be chosen (domains), and what is allowed (constraints).")
    cols = [(0.8, "VARIABLES", "X[r,c] for each of the 81 cells", BLUE),
            (4.72, "DOMAINS", "D(r,c) = digits not already used by its row, column, or box", MINT),
            (8.64, "CONSTRAINTS", "All-different across every row, column, and 3 × 3 box", "D28C68")]
    for x, label, detail, accent in cols:
        shape(slide, x, 2.05, 3.55, 1.58, WHITE, LINE)
        text(slide, x + 0.2, 2.25, 3.15, 0.25, label, 9, accent, True)
        text(slide, x + 0.2, 2.65, 3.13, 0.75, detail, 15, NAVY, True)
    # domain illustration
    shape(slide, 0.8, 4.1, 7.45, 2.35, WHITE, LINE)
    text(slide, 1.05, 4.3, 5.0, 0.3, "A cell's candidate set is computed from its peers", 14, NAVY, True)
    peers = ["row", "column", "box"]
    for i, label in enumerate(peers):
        x = 1.12 + i * 2.13
        shape(slide, x, 4.95, 1.65, 0.75, SOFT_BLUE if i == 0 else (SOFT_MINT if i == 1 else "FFF6E6"), LINE)
        text(slide, x, 5.08, 1.65, 0.4, label.upper(), 10, NAVY, True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    text(slide, 1.16, 5.87, 6.8, 0.36, "Candidates = {1…9} − (digits used by row ∪ column ∪ box)", 12, MUTED)
    shape(slide, 8.62, 4.1, 3.92, 2.35, NAVY)
    text(slide, 8.94, 4.42, 3.25, 0.3, "MODEL IN THIS CODE", 9, "AFC0E0", True)
    text(slide, 8.94, 4.92, 3.15, 1.08,
         "0 means empty\n1–9 are candidate values\nPeers are checked before assignment",
         13, WHITE)

    # 4 — Architecture
    slide = prs.slides.add_slide(blank)
    header(slide, 4, "03 · Architecture", "One solver, two interfaces",
           "The web and desktop front ends both use the same Python solving logic.")
    # main flow cards
    steps = [
        (0.78, "Browser UI", "Editable 9 × 9 board\nSolve · Generate · History", BLUE),
        (3.85, "Flask API", "Validates JSON input\n/api/solve · /api/generate", MINT),
        (6.92, "Solver core", "CSP candidates\nMRV + forward checking", "D28C68"),
        (9.99, "Result + trace", "Solution, timing,\nstep-by-step decisions", BLUE),
    ]
    for i, (x, title_value, detail, accent) in enumerate(steps):
        shape(slide, x, 2.55, 2.55, 1.65, WHITE, LINE)
        circle(slide, x + 0.18, 2.74, 0.33, accent)
        text(slide, x + 0.62, 2.74, 1.72, 0.32, title_value, 13, NAVY, True)
        text(slide, x + 0.2, 3.25, 2.15, 0.7, detail, 10.5, MUTED)
        if i < len(steps) - 1:
            line(slide, x + 2.62, 3.36, x + 2.98, 3.36, BLUE, 2)
            circle(slide, x + 2.92, 3.30, 0.12, BLUE)
    shape(slide, 0.8, 4.75, 5.7, 1.35, SOFT_BLUE)
    text(slide, 1.08, 4.96, 5.1, 0.28, "WEB HISTORY", 9, BLUE, True)
    text(slide, 1.08, 5.38, 5.05, 0.48, "Browser localStorage keeps attempts on this device.", 13, NAVY, True)
    shape(slide, 6.82, 4.75, 5.7, 1.35, SOFT_MINT)
    text(slide, 7.1, 4.96, 5.1, 0.28, "DESKTOP HISTORY", 9, MINT, True)
    text(slide, 7.1, 5.38, 5.05, 0.48, "Tkinter UI; solve records saved locally as JSON.", 13, NAVY, True)
    text(slide, 0.86, 6.46, 11.7, 0.26, "Web deployment uses Flask + Gunicorn; the Tkinter desktop window is for local use.", 10, MUTED)

    # 5 — Solver flow
    slide = prs.slides.add_slide(blank)
    header(slide, 5, "04 · Solver", "The recursive search loop", "Each assignment reduces domains; a contradiction triggers a return to the previous choice.")
    # flow vertical left
    flow = [
        ("1", "Validate the starting grid", "shape, values, and duplicate clues", BLUE),
        ("2", "Select an empty cell with MRV", "smallest remaining candidate set", MINT),
        ("3", "Try a legal candidate", "assign it temporarily", BLUE),
        ("4", "Forward-check affected peers", "reject if any peer has no candidate", "D28C68"),
        ("5", "Recurse or backtrack", "continue, or undo and try next value", BLUE),
    ]
    for i, (num, title_value, sub, accent) in enumerate(flow):
        y = 1.95 + i * 0.91
        circle(slide, 0.86, y + 0.05, 0.39, accent)
        text(slide, 0.86, y + 0.05, 0.39, 0.37, num, 10, WHITE, True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        text(slide, 1.42, y, 4.55, 0.3, title_value, 14, NAVY, True)
        text(slide, 1.42, y + 0.36, 4.7, 0.25, sub, 10, MUTED)
        if i < 4:
            line(slide, 1.05, y + 0.47, 1.05, y + 0.87, LINE, 1.7)
    shape(slide, 6.65, 2.05, 5.7, 3.95, NAVY)
    text(slide, 7.02, 2.42, 4.95, 0.27, "PSEUDOCODE", 9, "AFC0E0", True)
    code = ("search(grid):\n"
            "  cell ← empty cell with fewest candidates\n"
            "  if no empty cell: return SOLVED\n"
            "  for value in candidates(cell):\n"
            "    assign(cell, value)\n"
            "    if forward_check() and search(grid):\n"
            "      return SOLVED\n"
            "    undo(cell)\n"
            "  return FAILURE")
    text(slide, 7.02, 2.88, 4.95, 2.65, code, 13, WHITE, False, "Consolas")
    text(slide, 7.02, 5.55, 4.92, 0.25, "Recursive depth is bounded by the number of blanks.", 9, "B9C6D9")

    # 6 — MRV explanation
    slide = prs.slides.add_slide(blank)
    header(slide, 6, "05 · Heuristic", "MRV: choose the most constrained cell first",
           "MRV applies the fail-first idea: expose contradictions early by branching where the fewest options remain.")
    shape(slide, 0.8, 2.02, 5.35, 3.9, WHITE, LINE)
    text(slide, 1.1, 2.32, 4.75, 0.3, "ILLUSTRATIVE CANDIDATE COUNTS", 9, BLUE, True)
    # Two candidate boxes
    shape(slide, 1.12, 3.0, 2.0, 1.2, SOFT_BLUE, "CFD5FB")
    text(slide, 1.3, 3.16, 1.6, 0.27, "Cell A", 12, NAVY, True)
    text(slide, 1.3, 3.58, 1.6, 0.36, "{2, 7}", 21, BLUE, True)
    text(slide, 1.3, 4.08, 1.6, 0.2, "2 choices", 9, MUTED)
    shape(slide, 3.65, 3.0, 2.0, 1.2, PALE, LINE)
    text(slide, 3.84, 3.16, 1.6, 0.27, "Cell B", 12, NAVY, True)
    text(slide, 3.84, 3.58, 1.6, 0.36, "{1, 3, 6, 9}", 17, MUTED, True)
    text(slide, 3.84, 4.08, 1.6, 0.2, "4 choices", 9, MUTED)
    shape(slide, 1.12, 4.68, 4.54, 0.78, NAVY)
    text(slide, 1.3, 4.87, 4.2, 0.35, "MRV picks Cell A first", 15, WHITE, True, align=PP_ALIGN.CENTER)
    text(slide, 1.12, 5.65, 4.52, 0.28, "If A cannot work, the search learns sooner.", 10, MUTED, align=PP_ALIGN.CENTER)
    add_card(slide, 6.72, 2.02, 5.74, 1.25, "Why it helps", "Avoids blindly filling cells in row order; constrained cells often reveal conflicts sooner.", BLUE)
    add_card(slide, 6.72, 3.55, 5.74, 1.25, "What the code does", "Scans empty cells, computes legal candidates, and keeps the cell with the smallest set.", MINT)
    add_card(slide, 6.72, 5.08, 5.74, 1.25, "Deterministic solving", "For normal solving, candidate values are tried in sorted order; random order is used when generating puzzles.", "D28C68")

    # 7 — FC/backtracking
    slide = prs.slides.add_slide(blank)
    header(slide, 7, "06 · Propagation", "Forward checking catches dead ends early",
           "After an assignment, only the empty cells in its row, column, and 3 × 3 box are checked for empty domains.")
    # tree diagram
    shape(slide, 5.2, 1.92, 2.95, 0.72, NAVY)
    text(slide, 5.35, 2.1, 2.65, 0.34, "Choose cell (r, c)", 13, WHITE, True, align=PP_ALIGN.CENTER)
    line(slide, 5.95, 2.65, 3.2, 3.37, LINE, 2)
    line(slide, 7.4, 2.65, 10.2, 3.37, LINE, 2)
    shape(slide, 1.6, 3.35, 3.25, 0.76, SOFT_RED, "F3C7CD")
    text(slide, 1.78, 3.55, 2.9, 0.32, "Try candidate 2", 13, NAVY, True, align=PP_ALIGN.CENTER)
    shape(slide, 8.45, 3.35, 3.25, 0.76, SOFT_MINT, "BDE5D7")
    text(slide, 8.63, 3.55, 2.9, 0.32, "Try candidate 7", 13, NAVY, True, align=PP_ALIGN.CENTER)
    line(slide, 3.22, 4.12, 3.22, 4.65, RED, 1.8)
    line(slide, 10.08, 4.12, 10.08, 4.65, MINT, 1.8)
    shape(slide, 1.6, 4.65, 3.25, 0.88, WHITE, "F3C7CD")
    text(slide, 1.78, 4.78, 2.9, 0.55, "Peer domain becomes empty\nForward check fails", 11, RED, True, align=PP_ALIGN.CENTER)
    shape(slide, 8.45, 4.65, 3.25, 0.88, WHITE, "BDE5D7")
    text(slide, 8.63, 4.78, 2.9, 0.55, "Peers still have candidates\nRecurse to next cell", 11, MINT, True, align=PP_ALIGN.CENTER)
    line(slide, 3.22, 5.55, 3.22, 5.93, RED, 1.8)
    shape(slide, 1.6, 5.93, 3.25, 0.62, SOFT_BLUE)
    text(slide, 1.78, 6.06, 2.9, 0.32, "Undo 2 → try next value", 12, BLUE, True, align=PP_ALIGN.CENTER)
    text(slide, 6.1, 6.02, 5.15, 0.45, "If all candidates fail, backtrack one level further.", 11, MUTED, True)

    # 8 — Puzzle generation
    slide = prs.slides.add_slide(blank)
    header(slide, 8, "07 · Generation", "Random puzzles with a uniqueness check",
           "Generation is separate from solving a user's puzzle: randomized search builds a full board, then clues are removed cautiously.")
    gen_steps = [
        (0.86, 2.35, "1", "Fill a valid grid", "Randomized candidate order\ncreates a complete solution", BLUE),
        (3.98, 2.35, "2", "Shuffle cells", "Visit positions in\nrandom order", MINT),
        (7.10, 2.35, "3", "Try removing clue", "Temporarily blank one\ncell at a time", "D28C68"),
        (10.22, 2.35, "4", "Count solutions", "Keep removal only if\nexactly one solution", BLUE),
    ]
    for x, y, num, title_value, desc, accent in gen_steps:
        shape(slide, x, y, 2.35, 2.0, WHITE, LINE)
        circle(slide, x + 0.18, y + 0.18, 0.4, accent)
        text(slide, x + 0.18, y + 0.18, 0.4, 0.38, num, 10, WHITE, True,
             align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        text(slide, x + 0.18, y + 0.78, 2.0, 0.42, title_value, 13, NAVY, True)
        text(slide, x + 0.18, y + 1.28, 2.0, 0.54, desc, 10, MUTED)
    shape(slide, 0.86, 4.86, 11.72, 1.16, NAVY)
    text(slide, 1.16, 5.05, 2.45, 0.25, "DIFFICULTY TARGETS", 9, "AFC0E0", True)
    for i, (name, blanks, color) in enumerate([("EASY", "35 blanks", "B8C5FF"), ("MEDIUM", "45 blanks", "8FE0C8"), ("HARD", "52 blanks", "F3CE7D")]):
        x = 4.0 + i * 2.75
        text(slide, x, 5.02, 2.25, 0.28, name, 9, color, True)
        text(slide, x, 5.38, 2.25, 0.35, blanks, 16, WHITE, True)
    text(slide, 0.9, 6.36, 11.3, 0.32, "Uniqueness is checked by counting solutions only up to 2; 2 means the candidate removal is rejected.", 10, MUTED)

    # 9 — Observed run metrics
    slide = prs.slides.add_slide(blank)
    header(slide, 9, "08 · Observed run", "One generated Hard puzzle: 52 blanks, solved",
           "A randomized local run recorded the actual search trace below; values can differ between generated puzzles.")
    metrics = [("129", "trace events", BLUE), ("8", "backtracks", "D28C68"),
               ("1", "forward-check failure", MINT), ("60", "candidate trials", BLUE)]
    for i, (value, label, accent) in enumerate(metrics):
        x = 0.82 + i * 1.62
        shape(slide, x, 2.05, 1.42, 1.15, WHITE, LINE)
        text(slide, x + 0.08, 2.22, 1.26, 0.46, value, 25, accent, True, align=PP_ALIGN.CENTER)
        text(slide, x + 0.08, 2.75, 1.26, 0.25, label, 8.5, MUTED, True, align=PP_ALIGN.CENTER)
    shape(slide, 0.82, 3.52, 6.1, 2.42, WHITE, LINE)
    text(slide, 1.12, 3.78, 5.5, 0.3, "WHAT THE TRACE SHOWS", 9, BLUE, True)
    text(slide, 1.12, 4.25, 5.32, 1.38,
         "MRV repeatedly narrows the next cell.\nSome branches fail and are undone.\nForward checking catches a dead-end peer before deeper recursion.",
         13, NAVY)
    add_image_fit(slide, images["website_history.png"], 7.18, 1.93, 5.25, 4.45, WHITE, 0.04)
    text(slide, 7.2, 6.48, 5.2, 0.22, "Actual website history view from the captured run", 8.5, MUTED, align=PP_ALIGN.CENTER)

    # 10 — UI screenshots
    slide = prs.slides.add_slide(blank)
    header(slide, 10, "09 · Product", "A usable interface makes the search inspectable",
           "The web interface accepts user clues, rejects invalid boards, generates puzzles, and stores each solve trace in browser history.")
    add_image_fit(slide, images["website_home.png"], 0.82, 2.0, 4.25, 4.54, WHITE, 0.03)
    add_image_fit(slide, images["website_trace.png"], 5.37, 2.0, 4.25, 4.54, WHITE, 0.03)
    shape(slide, 9.92, 2.0, 2.55, 4.54, NAVY)
    text(slide, 10.2, 2.32, 2.0, 0.26, "DEMO FEATURES", 9, "AFC0E0", True)
    features = ["Enter a puzzle", "Solve + validate", "Generate unique puzzles", "Review steps + metrics", "Load previous puzzles"]
    for i, feature in enumerate(features):
        circle(slide, 10.2, 2.92 + i * 0.62, 0.2, MINT if i < 3 else BLUE)
        text(slide, 10.55, 2.88 + i * 0.62, 1.58, 0.42, feature, 10, WHITE, True)
    text(slide, 0.9, 6.7, 8.8, 0.2, "Live application screenshots captured from the local Flask web app.", 8.5, MUTED)

    # 11 — Correctness & limits
    slide = prs.slides.add_slide(blank)
    header(slide, 11, "10 · Evaluation", "Correctness checks and practical trade-offs",
           "We validated the main user flows and kept the search logic exact rather than approximate.")
    shape(slide, 0.82, 2.0, 5.72, 3.95, WHITE, LINE)
    text(slide, 1.12, 2.28, 5.0, 0.3, "CHECKS RUN", 9, MINT, True)
    checks = [
        "Sample puzzle solves to a valid completed grid",
        "Duplicate clues and malformed shapes are rejected",
        "Generated Easy / Medium / Hard boards are valid",
        "Generated boards were checked to have one solution",
        "Web routes return the page, example, solve, and trace",
    ]
    for i, item in enumerate(checks):
        circle(slide, 1.14, 2.84 + i * 0.53, 0.17, MINT)
        text(slide, 1.48, 2.8 + i * 0.53, 4.75, 0.42, item, 10.5, NAVY)
    shape(slide, 6.82, 2.0, 5.7, 3.95, NAVY)
    text(slide, 7.12, 2.28, 5.0, 0.3, "TRADE-OFFS", 9, "AFC0E0", True)
    text(slide, 7.12, 2.82, 4.95, 0.8, "Worst-case search is exponential in the number of blanks.", 14, WHITE, True)
    line(slide, 7.12, 3.75, 11.98, 3.75, NAVY_2, 1)
    text(slide, 7.12, 4.02, 4.95, 1.45,
         "MRV and forward checking reduce unnecessary branches in many puzzles, but do not change the worst-case bound. Recursive stack use is O(N), where N is the number of empty cells.",
         11, "CFD7E5")
    text(slide, 0.9, 6.34, 11.6, 0.34, "History note: web history is browser-local; Render instances do not share a user's browser storage.", 10, MUTED)

    # 12 — Team / closing
    slide = prs.slides.add_slide(blank)
    set_background(slide, NAVY)
    circle(slide, 9.2, -1.5, 5.1, NAVY_2)
    text(slide, 0.82, 0.67, 5.0, 0.26, "TEAM NULL", 9, "AFC0E0", True)
    text(slide, 0.82, 1.14, 7.2, 0.75, "Thank you", 35, WHITE, True, "Aptos Display")
    text(slide, 0.84, 2.12, 7.2, 0.48, "Questions & discussion", 18, "C5D0E1")
    team = [
        ("Umap Utkarsh", "B24CS049"),
        ("Ankit Yadav", "B24CS005"),
        ("Anshul Singh", "B24CS006"),
        ("Ayush Trar", "B24ME008"),
    ]
    for i, (name, sid) in enumerate(team):
        x = 0.86 + (i % 2) * 3.5
        y = 3.28 + (i // 2) * 1.18
        shape(slide, x, y, 3.1, 0.84, NAVY_2, "3D5278")
        text(slide, x + 0.18, y + 0.14, 2.7, 0.27, name, 13, WHITE, True)
        text(slide, x + 0.18, y + 0.48, 2.7, 0.18, sid, 9, "AFC0E0")
    add_image_fit(slide, images["website_home.png"], 8.18, 1.45, 4.15, 4.9, WHITE, 0.04)
    text(slide, 8.22, 6.5, 4.0, 0.22, "CSP  ·  MRV  ·  FORWARD CHECKING  ·  BACKTRACKING", 7.5, "AFC0E0", True, align=PP_ALIGN.CENTER)
    add_footer(slide, 12, True)

    prs.core_properties.title = "Sudoku Studio — AI Project Presentation"
    prs.core_properties.subject = "Constraint Satisfaction, MRV, forward checking, and backtracking"
    prs.core_properties.author = "Team NULL"
    prs.core_properties.keywords = "Sudoku, AI, CSP, MRV, backtracking"
    prs.save(OUTPUT)
    print(f"Created {OUTPUT}")
    print(f"Slides: {len(prs.slides)}")


if __name__ == "__main__":
    make_deck()
