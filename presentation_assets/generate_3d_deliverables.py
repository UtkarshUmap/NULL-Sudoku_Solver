"""Generate the Cube Lab presentation and project report from source assets."""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches as DocInches, Pt as DocPt, RGBColor as DocRGB
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
ASSETS = Path(__file__).resolve().parent
PPTX_OUT = ROOT / "Sudoku_Studio_3D_Cube_Lab_Presentation.pptx"
DOCX_OUT = ROOT / "Sudoku_Studio_3D_Cube_Lab_Report.docx"
MD_OUT = ROOT / "Sudoku_Studio_3D_Cube_Lab_Report.md"

NAVY = "08101F"
PANEL = "111D31"
PANEL2 = "15243A"
BORDER = "293B57"
WHITE = "F1F6FF"
MUTED = "9BAAC0"
CYAN = "62D9E8"
BLUE = "7D9DFF"
MINT = "76E0BD"
AMBER = "FFBD69"
RED = "FF879B"
SLIDE_W, SLIDE_H = 13.333, 7.5

TEAM = [
    "Umap Utkarsh · B24CS049",
    "Ankit Yadav · B24CS005",
    "Anshul Singh · B24CS006",
    "Ayush Trar · B24ME008",
]
ALGORITHMS = [
    ("AC-3 + MRV", "Arc consistency prunes unsupported candidates; MRV selects the tightest unresolved cell, with backtracking when needed."),
    ("Forward checking + MRV/LCV", "After a guess, remove its value from peers. MRV chooses the next variable; LCV tries less disruptive values first."),
    ("AllDifferent GAC + MRV", "Matching-based generalized arc consistency removes values that cannot participate in a perfect matching of each constraint group."),
    ("Dancing Links / Algorithm X", "Exact-cover search represents cell assignments and all 486 groups as constraints, then uses reversible linked structure."),
]
RESULTS = [
    ("AC-3 + MRV", "1.1898", "0.9811–1.4517", "1.00×", "1", "0", "0", "1,280", "VALID"),
    ("Forward checking + MRV/LCV", "0.5279", "0.3717–2.3008", "2.25×", "2", "1", "0", "1,279", "VALID"),
    ("AllDifferent GAC + MRV", "28.1926", "14.4715–31.0372", "0.04×", "1", "0", "0", "1,280", "VALID"),
    ("Dancing Links (Algorithm X)", "46.1793", "44.2644–47.7496", "0.03×", "730", "0", "0", "n/a", "VALID"),
]


def rgb(code: str) -> RGBColor:
    return RGBColor.from_string(code)


def add_box(slide, x, y, w, h, fill=PANEL, outline=BORDER, radius=True):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
        Inches(x), Inches(y), Inches(w), Inches(h),
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if outline:
        shape.line.color.rgb = rgb(outline)
        shape.line.width = Pt(0.8)
    else:
        shape.line.fill.background()
    return shape


def add_text(slide, x, y, w, h, value, size=16, color=WHITE, bold=False,
             font="Aptos", align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(0.02)
    frame.margin_right = Inches(0.02)
    frame.margin_top = Inches(0.01)
    frame.margin_bottom = Inches(0.01)
    frame.vertical_anchor = valign
    for index, line in enumerate(value.split("\n")):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.space_after = Pt(0)
        run = paragraph.add_run()
        run.text = line
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = rgb(color)
    return box


def add_image(slide, path: Path, x, y, w, h, pad=0.07):
    add_box(slide, x, y, w, h, fill="0B1425", outline=BORDER)
    with Image.open(path) as image:
        iw, ih = image.size
    scale = min((w - pad * 2) / iw, (h - pad * 2) / ih)
    rw, rh = iw * scale, ih * scale
    slide.shapes.add_picture(str(path), Inches(x + (w - rw) / 2), Inches(y + (h - rh) / 2), width=Inches(rw), height=Inches(rh))


def add_header(slide, section, title, subtitle=""):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(NAVY)
    add_text(slide, 0.62, 0.3, 5.2, 0.24, section.upper(), 9, CYAN, True)
    add_text(slide, 0.62, 0.65, 12.0, 0.55, title, 26, WHITE, True, "Aptos Display")
    if subtitle:
        add_text(slide, 0.65, 1.24, 11.9, 0.36, subtitle, 11, MUTED)


def add_footer(slide, number):
    connector = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(0.62), Inches(7.08), Inches(12.72), Inches(7.08))
    connector.line.color.rgb = rgb(BORDER)
    connector.line.width = Pt(0.7)
    add_text(slide, 0.65, 7.13, 6.0, 0.2, "SUDOKU STUDIO · 3D CUBE LAB · TEAM NULL", 8, MUTED, True)
    add_text(slide, 12.05, 7.11, 0.6, 0.2, f"{number:02d}", 9, MUTED, True, align=PP_ALIGN.RIGHT)


def add_card(slide, x, y, w, h, title, body, accent=CYAN, title_size=14, body_size=10):
    add_box(slide, x, y, w, h)
    add_box(slide, x + 0.18, y + 0.2, 0.06, 0.34, accent, None, False)
    add_text(slide, x + 0.36, y + 0.19, w - 0.55, 0.37, title, title_size, WHITE, True)
    add_text(slide, x + 0.22, y + 0.69, w - 0.44, h - 0.82, body, body_size, MUTED)


def make_pptx():
    ppt = Presentation()
    ppt.slide_width, ppt.slide_height = Inches(SLIDE_W), Inches(SLIDE_H)
    blank = ppt.slide_layouts[6]
    overview = ASSETS / "cube_lab_overview.png"
    layers = ASSETS / "cube_lab_all_x_layers.png"
    flat = ASSETS / "cube_lab_flat_slice_edit.png"
    replay = ASSETS / "cube_lab_completed_replay.png"
    benchmark = ASSETS / "cube_lab_benchmark_results.png"

    # 1. Cover
    slide = ppt.slides.add_slide(blank)
    slide.background.fill.solid(); slide.background.fill.fore_color.rgb = rgb(NAVY)
    add_text(slide, 0.75, 0.6, 5.5, 0.25, "AI GROUP PROJECT · PRODUCT & RESULTS", 9, CYAN, True)
    add_text(slide, 0.75, 1.22, 5.7, 1.15, "Sudoku Studio\n3D Cube Lab", 31, WHITE, True, "Aptos Display")
    add_text(slide, 0.8, 2.75, 5.5, 0.8, "An interactive 729-cell constraint space with selectable exact solvers and explainable replay.", 17, MUTED)
    add_box(slide, 0.8, 3.85, 5.5, 1.05, PANEL2, BORDER)
    add_text(slide, 1.02, 4.02, 5.05, 0.7, "729 cells  ·  243 lines  ·  243 boxes\n4 exact algorithms  ·  3-axis navigation", 13, WHITE, True)
    add_text(slide, 0.82, 5.25, 5.5, 0.26, "TEAM NULL", 9, CYAN, True)
    add_text(slide, 0.82, 5.63, 5.4, 1.05, "\n".join(TEAM), 10, WHITE)
    add_image(slide, overview, 6.65, 0.65, 6.0, 5.8)
    add_text(slide, 6.8, 6.56, 5.8, 0.25, "LIVE APPLICATION SCREENSHOT · WEBGL 3D", 8, MUTED, True, align=PP_ALIGN.CENTER)
    add_footer(slide, 1)

    # 2. Model
    slide = ppt.slides.add_slide(blank)
    add_header(slide, "01 · Constraint model", "The cube is 3D Sudoku, not just a larger grid", "Every digit assignment must satisfy line and planar-box constraints in all three orientations.")
    slide.shapes.add_picture(str(layers), Inches(0.65), Inches(1.8), width=Inches(7.2), height=Inches(4.85))
    add_card(slide, 8.15, 1.85, 4.45, 1.05, "729 variables", "A 9×9×9 lattice. Each cell has a digit domain 1–9 or is blank (0).", CYAN)
    add_card(slide, 8.15, 3.1, 4.45, 1.05, "486 all-different groups", "243 straight lines plus 243 planar 3×3 boxes (81 for each plane orientation).", BLUE)
    add_card(slide, 8.15, 4.35, 4.45, 1.05, "36 peers per cell", "Each cell participates in 3 lines and 3 boxes; shared constraints define its peer set.", AMBER)
    add_text(slide, 8.2, 5.75, 4.3, 0.6, "A solution is valid only when every group contains digits 1 through 9 exactly once.", 12, WHITE, True)
    add_footer(slide, 2)

    # 3. Navigation and editing
    slide = ppt.slides.add_slide(blank)
    add_header(slide, "02 · Explore & author", "Inspect any slab and edit clues in place", "Switch between X/Y/Z planes, view all nine layers, or inspect a single 9×9 slice.")
    add_image(slide, flat, 0.62, 1.82, 8.15, 4.9, pad=0.02)
    add_card(slide, 9.05, 1.85, 3.55, 1.12, "Navigate", "Choose an axis and layer; use Cube, Peel, Ghost, Isolate, All 9, or Flat 2D views.", CYAN)
    add_card(slide, 9.05, 3.18, 3.55, 1.12, "Inspect", "Select a block to see its coordinate, value, legal candidates, 3 lines, 3 boxes, and 36 peers.", BLUE)
    add_card(slide, 9.05, 4.51, 3.55, 1.12, "Build a puzzle", "Click a cell, choose a digit, and set/remove a clue. Direct peer conflicts are rejected.", MINT)
    add_text(slide, 9.1, 5.9, 3.4, 0.55, "Generated easy/medium/hard puzzles target 80/160/240 blanks and preserve uniqueness.", 10, MUTED)
    add_footer(slide, 3)

    # 4. Solver menu
    slide = ppt.slides.add_slide(blank)
    add_header(slide, "03 · Solver choices", "Choose the algorithm that solves the active cube", "All four exact methods return a solution, stats, and their own recorded event stream for replay.")
    for i, (name, body) in enumerate(ALGORITHMS):
        x = 0.72 + (i % 2) * 6.15
        y = 1.9 + (i // 2) * 1.72
        accent = [CYAN, BLUE, AMBER, MINT][i]
        add_card(slide, x, y, 5.85, 1.42, name, body, accent, 15, 11)
    add_box(slide, 0.75, 5.65, 11.95, 0.78, PANEL2, BORDER)
    add_text(slide, 1.0, 5.84, 11.4, 0.4, "The solver picker controls the solve API and the replay label; Research Mode benchmarks the same four methods side by side.", 12, WHITE, True, align=PP_ALIGN.CENTER)
    add_footer(slide, 4)

    # 5. Replay
    slide = ppt.slides.add_slide(blank)
    add_header(slide, "04 · Explainability", "Watch deductions unfold, one event at a time", "Playback is independent of solving speed: play, pause, step, scrub, and change playback rate.")
    add_image(slide, replay, 0.62, 1.78, 8.3, 4.95, pad=0.02)
    add_card(slide, 9.2, 1.9, 3.4, 1.02, "Structured events", "Candidate pruning, forced placements, guesses, contradictions, and backtracks.", CYAN)
    add_card(slide, 9.2, 3.12, 3.4, 1.02, "State reconstruction", "The timeline reconstructs the board from the active puzzle and event history.", BLUE)
    add_card(slide, 9.2, 4.34, 3.4, 1.02, "Honest limits", "Event streams have a cap; truncated streams are marked rather than presented as complete.", AMBER)
    add_text(slide, 9.25, 5.65, 3.3, 0.68, "Screenshot shows the completed replay state. The visible solver label identifies the selected algorithm.", 10, MUTED)
    add_footer(slide, 5)

    # 6. Results
    slide = ppt.slides.add_slide(blank)
    add_header(slide, "05 · Benchmark results", "Four exact solvers; all returned valid completions", "Seeded easy / medium / hard suite · three puzzles · one warm-up and three interleaved timed trials per solver/puzzle.")
    add_image(slide, benchmark, 0.62, 1.8, 12.1, 3.45)
    add_box(slide, 0.72, 5.5, 11.9, 0.92, PANEL2, BORDER)
    add_text(slide, 0.98, 5.67, 11.4, 0.52, "This captured run: Forward checking + MRV/LCV had the lowest median (0.5279 ms); AC-3 + MRV was 1.1898 ms. GAC and DLX were slower on this small corpus. All four were correct on all three puzzles.", 11, WHITE, True)
    add_text(slide, 0.76, 6.55, 11.8, 0.28, "Educational snapshot only: timings vary by machine, load, and puzzle; search counters have solver-specific meanings and are not perfectly comparable.", 9, MUTED)
    add_footer(slide, 6)

    # 7. Architecture and checks
    slide = ppt.slides.add_slide(blank)
    add_header(slide, "06 · Implementation & verification", "A complete path from browser interaction to solver replay", "Flask serves the two-dimensional app and 3D Cube Lab; solver implementations remain testable Python modules.")
    steps = [
        ("Browser UI", "Three.js cube\nX/Y/Z slabs\nClue editor + replay", CYAN),
        ("Flask API", "Generate / solve\nValidate input\nCompare algorithms", BLUE),
        ("Solver layer", "AC-3 + MRV\nFC + MRV/LCV\nGAC · DLX", AMBER),
        ("Verification", "11 unit tests\nAPI smoke checks\nBrowser interaction checks", MINT),
    ]
    for i, (title, body, accent) in enumerate(steps):
        x = 0.78 + i * 3.1
        add_card(slide, x, 2.05, 2.75, 1.65, title, body, accent, 14, 11)
        if i < 3:
            arrow = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x + 2.77), Inches(2.85), Inches(x + 3.06), Inches(2.85))
            arrow.line.color.rgb = rgb(CYAN); arrow.line.width = Pt(2)
    add_card(slide, 0.78, 4.18, 5.75, 1.35, "Quality checks passed", "11/11 cube solver and endpoint tests; JavaScript syntax; Flask routes; generated puzzle and solve smoke tests.", MINT, 14, 11)
    add_card(slide, 6.78, 4.18, 5.75, 1.35, "Compatibility retained", "The original classic 9×9 browser/desktop solver remains alongside the 3D experience.", BLUE, 14, 11)
    add_text(slide, 0.85, 5.93, 11.8, 0.55, "Known scope: labels represent blank-count targets, not a human difficulty rating. Benchmarks are small demonstrations, not publication-grade evidence.", 11, MUTED)
    add_footer(slide, 7)

    # 8. Close
    slide = ppt.slides.add_slide(blank)
    add_header(slide, "07 · Outcome", "A 3D constraint lab for building, solving, and learning", "The project turns a solver from a black box into a spatial, selectable, and measurable experience.")
    add_image(slide, overview, 0.65, 1.8, 7.35, 4.95, pad=0.02)
    add_card(slide, 8.35, 1.95, 4.15, 1.05, "Explore", "Rotate the lattice, reveal slabs from any axis, and inspect peer constraints.", CYAN)
    add_card(slide, 8.35, 3.2, 4.15, 1.05, "Experiment", "Choose one of four exact solvers and compare them on identical clues.", BLUE)
    add_card(slide, 8.35, 4.45, 4.15, 1.05, "Explain", "Replay structured decisions and propagation at the user's own pace.", MINT)
    add_text(slide, 8.4, 5.85, 4.05, 0.6, "Sudoku Studio · Team NULL", 14, WHITE, True)
    add_footer(slide, 8)

    ppt.save(PPTX_OUT)


def add_docx_table(doc, headers, rows):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Light Shading Accent 1"
    for cell, label in zip(table.rows[0].cells, headers):
        cell.text = label
    for row in rows:
        cells = table.add_row().cells
        for cell, value in zip(cells, row):
            cell.text = str(value)
    return table


def add_docx_image(doc, path, width=6.4):
    if not path.exists():
        return
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(path), width=DocInches(width))


def make_report():
    doc = Document()
    section = doc.sections[0]
    section.top_margin = DocInches(0.65)
    section.bottom_margin = DocInches(0.65)
    section.left_margin = DocInches(0.75)
    section.right_margin = DocInches(0.75)
    normal = doc.styles["Normal"]
    normal.font.name = "Aptos"
    normal.font.size = DocPt(10)
    normal.font.color.rgb = DocRGB(36, 48, 68)
    for style_name, size, color in [("Title", 28, (15, 31, 54)), ("Heading 1", 19, (15, 48, 78)), ("Heading 2", 14, (28, 91, 126))]:
        style = doc.styles[style_name]
        style.font.name = "Aptos Display"
        style.font.size = DocPt(size)
        style.font.bold = True
        style.font.color.rgb = DocRGB(*color)

    title = doc.add_paragraph(style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.add_run("Sudoku Studio\n3D Cube Lab — Project Report")
    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = subtitle.add_run("Interactive 3D constraints · selectable exact solvers · explainable replay")
    run.bold = True
    run.font.color.rgb = DocRGB(35, 143, 166)
    doc.add_paragraph("Team NULL · Umap Utkarsh (B24CS049) · Ankit Yadav (B24CS005) · Anshul Singh (B24CS006) · Ayush Trar (B24ME008)")
    doc.add_paragraph("Project snapshot: 4 December 2026")
    add_docx_image(doc, ASSETS / "cube_lab_overview.png", 6.7)

    doc.add_heading("1. Executive summary", level=1)
    doc.add_paragraph("Sudoku Studio combines the original 9×9 Sudoku application with a browser-based 9×9×9 Sudoku Cube Lab. The 3D experience makes the constraint model visible: users rotate a 729-cell lattice, inspect the nine slabs along X, Y, or Z, enter clues by selecting cells, choose among four exact solving algorithms, replay solver events, and compare algorithms on reproducible puzzle sets.")
    doc.add_heading("2. Objectives and scope", level=1)
    for item in [
        "Preserve the classic 2D Sudoku application while adding a 3D interactive experience.",
        "Represent the cube with 729 cells and 486 all-different groups.",
        "Allow users to navigate every X/Y/Z layer and inspect or edit individual cells.",
        "Expose multiple exact algorithms for both solving and research comparison.",
        "Make solver decisions inspectable through structured, step-by-step replay.",
    ]:
        doc.add_paragraph(item, style="List Bullet")

    doc.add_heading("3. 3D Sudoku model", level=1)
    doc.add_paragraph("Each cell has coordinates (x, y, z), with each coordinate in 1…9. There are 81 lines in each of the X, Y, and Z directions (243 total), plus 81 planar 3×3 boxes in each of the XY, XZ, and YZ orientations (243 total). Every group must contain digits 1–9 exactly once. A cell belongs to three lines and three boxes and has 36 distinct peers.")
    add_docx_image(doc, ASSETS / "cube_lab_all_x_layers.png", 6.4)

    doc.add_heading("4. User-facing features", level=1)
    feature_rows = [
        ("3D viewer", "Rotatable Three.js lattice with WebGL capability reporting and fallback support."),
        ("Layer navigation", "X/Y/Z plane selection; sliders and stepper; Cube, Peel, Ghost, Isolate, All 9, and Flat 2D modes; exploded lattice."),
        ("Cell inspector", "Coordinates, value, candidate set, three lines, three boxes, and 36 peers."),
        ("Puzzle authoring", "Select a cell and set/remove a clue, keyboard digit entry, or edit exact coordinates. Peer conflicts are rejected."),
        ("Generation", "Seedable unique puzzle generation. Easy/medium/hard labels target 80/160/240 blanks respectively."),
        ("Solver selection", "AC-3 + MRV; Forward checking + MRV/LCV; AllDifferent GAC + MRV; Dancing Links / Algorithm X."),
        ("Replay", "Structured placement, pruning, contradiction, and backtrack events with transport, timeline, and speed controls."),
        ("Research mode", "Warm-up and interleaved timing trials, correctness, runtime range, speed-up, and solver counters."),
    ]
    add_docx_table(doc, ["Area", "Implemented capability"], feature_rows)
    doc.add_heading("Cell editing view", level=2)
    add_docx_image(doc, ASSETS / "cube_lab_flat_slice_edit.png", 6.7)

    doc.add_heading("5. Solver methods", level=1)
    for name, body in ALGORITHMS:
        doc.add_heading(name, level=2)
        doc.add_paragraph(body)
    doc.add_paragraph("All solvers accept the same cube constraints and return solution/status information, solver-specific metrics, and structured events for replay. Backtracking-based solvers may emit guess and restore events; DLX emits exact-cover placements.")

    doc.add_heading("6. Benchmark methodology and captured results", level=1)
    doc.add_paragraph("The displayed benchmark is one local run of the seeded easy/medium/hard suite: three puzzles, one warm-up per solver per puzzle, followed by three interleaved timed trials for each solver/puzzle. Median and min–max times include solver setup but exclude HTTP and UI rendering. All four algorithms returned valid solutions for all three puzzles.")
    result_doc_rows = [(r[0], f"{r[1]} ms", f"{r[2]} ms", r[3], r[8]) for r in RESULTS]
    add_docx_table(doc, ["Algorithm", "Median", "Min–max", "vs AC-3", "Correct"], result_doc_rows)
    doc.add_paragraph("In this captured run, Forward checking + MRV/LCV had the lowest median at 0.5279 ms, compared with 1.1898 ms for the AC-3 baseline. This is a small educational benchmark, not a universal performance claim. Results depend on machine load and puzzle set. Search nodes, decisions, and pruning counters have algorithm-specific definitions and are not perfectly apples-to-apples.")
    add_docx_image(doc, ASSETS / "cube_lab_benchmark_results.png", 6.8)

    doc.add_heading("7. Architecture and key files", level=1)
    add_docx_table(doc, ["Component", "Responsibility"], [
        ("app.py", "Flask pages and APIs for generation, selected-algorithm solving, uniqueness checks, and benchmarking."),
        ("cube_solver.py", "3D constraint groups, validation, uniqueness counting, generators, four exact solvers, event streams."),
        ("templates/cube.html", "Cube Lab layout, navigation/editor controls, replay and research panels."),
        ("static/cube.js", "Three.js viewer, layer views, interaction, selected solver request, replay, and benchmark UI."),
        ("static/cube.css", "Responsive Cube Lab presentation and interaction styling."),
        ("tests/test_cube_solver.py", "Solver, generation, replay, comparison, and endpoint regression tests."),
    ])

    doc.add_heading("8. Verification", level=1)
    doc.add_paragraph("Validation performed for this deliverable: 11/11 unit tests passed; JavaScript syntax check passed; the root, Cube Lab, and health routes returned HTTP 200; easy puzzle generation returned the expected 80 blanks; solve requests worked for all four algorithms; and the benchmark suite reported valid results for all four solvers. Browser checks confirmed X/Y/Z layer rendering, flat-slice selection, keyboard clue entry, replay completion, and comparison results.")

    doc.add_heading("9. Limitations and future work", level=1)
    for item in [
        "Difficulty names currently indicate blank-count targets, not calibrated human difficulty.",
        "The benchmark corpus has only three seeded puzzles and three timed trials per puzzle; stronger conclusions require a larger versioned corpus and machine metadata.",
        "Matching-based GAC and DLX can be slower on some puzzles; no algorithm is universally fastest.",
        "Add automated tests that reconstruct the full final replay state for every solver and compare it with its returned solution.",
        "Future research could add CP-SAT/SAT adapters, larger corpus exports, and benchmark reports with confidence intervals.",
    ]:
        doc.add_paragraph(item, style="List Bullet")

    doc.add_heading("10. Conclusion", level=1)
    doc.add_paragraph("The 3D Cube Lab extends a standard Sudoku application into an interactive constraint-learning tool. Users can inspect the puzzle from every axis, edit clues directly, select a solving method, observe its reasoning, and compare methods under a repeatable small benchmark. The existing classic 2D solver remains available, while the 3D solver and interface demonstrate CSP modeling, propagation, heuristics, exact cover, and explainability in one project.")
    doc.save(DOCX_OUT)

    MD_OUT.write_text(
        "# Sudoku Studio — 3D Cube Lab Project Report\n\n"
        "**Team NULL** · Umap Utkarsh (B24CS049) · Ankit Yadav (B24CS005) · Anshul Singh (B24CS006) · Ayush Trar (B24ME008)\n\n"
        "Project snapshot: 4 December 2026.\n\n"
        "## Executive summary\n\n"
        "Sudoku Studio retains the classic 9×9 app and adds a browser-based 9×9×9 Cube Lab. Users can rotate a 729-cell lattice, inspect X/Y/Z slabs, edit clues, select any of four exact solvers, replay structured deductions, and compare algorithms.\n\n"
        "## Model and interaction\n\n"
        "The cube contains 729 cells, 243 straight lines and 243 planar 3×3 boxes (486 all-different groups). Each cell participates in three lines and three boxes and has 36 peers. X/Y/Z navigation offers sliders, step controls, Cube/Peel/Ghost/Isolate/All 9/Flat 2D views, exploded layers, cell candidates, clue editing, and conflict validation.\n\n"
        "## Solvers\n\n"
        "1. AC-3 + MRV with backtracking.\n2. Forward checking + MRV/LCV.\n3. Matching-based AllDifferent GAC + MRV.\n4. Dancing Links / Algorithm X.\n\n"
        "Each solver can be selected for solving and provides algorithm-specific metrics/events for replay. Puzzle generation targets 80/160/240 blanks for easy/medium/hard and preserves uniqueness.\n\n"
        "## Captured benchmark results\n\n"
        "Seeded easy/medium/hard suite: 3 puzzles, one warm-up and 3 interleaved trials per solver/puzzle. All four methods returned valid results for all puzzles. Median timings in this captured run: AC-3 + MRV 1.1898 ms; Forward checking + MRV/LCV 0.5279 ms; AllDifferent GAC + MRV 28.1926 ms; DLX 46.1793 ms. Forward checking was fastest on this small corpus, not necessarily in general. Timings and counters are machine/puzzle dependent.\n\n"
        "## Verification and limitations\n\n"
        "11/11 unit tests passed; JavaScript syntax, Flask routes, generation, solving, and browser interactions were checked. Difficulty names are blank-count targets, and the benchmark corpus is too small for broad performance claims. Future work: larger versioned corpus, machine metadata, and replay-state equivalence tests across all solvers.\n\n"
        "## Screenshots\n\n"
        "![3D Cube Lab overview](presentation_assets/cube_lab_overview.png)\n\n"
        "![All X-axis layers](presentation_assets/cube_lab_all_x_layers.png)\n\n"
        "![Flat-slice clue editing](presentation_assets/cube_lab_flat_slice_edit.png)\n\n"
        "![Benchmark results](presentation_assets/cube_lab_benchmark_results.png)\n",
        encoding="utf-8",
    )


def main():
    required = ["cube_lab_overview.png", "cube_lab_all_x_layers.png", "cube_lab_flat_slice_edit.png", "cube_lab_completed_replay.png", "cube_lab_benchmark_results.png"]
    missing = [name for name in required if not (ASSETS / name).exists()]
    if missing:
        raise FileNotFoundError(f"Missing screenshots: {missing}")
    make_pptx()
    make_report()
    print(f"Created {PPTX_OUT.name}, {DOCX_OUT.name}, and {MD_OUT.name}")


if __name__ == "__main__":
    main()
