const boardElement = document.querySelector("#sudoku-board");
const statusElement = document.querySelector("#status-message");
const solveButton = document.querySelector("#solve-button");
const generateButton = document.querySelector("#generate-button");
const historyDialog = document.querySelector("#history-dialog");
const historyListElement = document.querySelector("#history-list");
const historyDetailElement = document.querySelector("#history-detail");
const loadHistoryButton = document.querySelector("#load-history-puzzle");
const HISTORY_KEY = "sudokuStudioHistoryV1";
const MAX_HISTORY = 200;

let givenCells = new Set();
let selectedHistoryIndex = null;
let toastTimer;

function createBoard() {
  boardElement.replaceChildren();
  for (let index = 0; index < 81; index += 1) {
    const input = document.createElement("input");
    input.className = "cell";
    input.type = "text";
    input.inputMode = "numeric";
    input.autocomplete = "off";
    input.maxLength = 1;
    input.setAttribute("role", "gridcell");
    input.setAttribute("aria-label", `Row ${Math.floor(index / 9) + 1}, column ${(index % 9) + 1}`);
    input.dataset.index = String(index);
    input.addEventListener("input", () => {
      const digit = input.value.replace(/[^1-9]/g, "").slice(-1);
      input.value = digit;
      if (digit) givenCells.delete(index);
      updateClueCount();
    });
    input.addEventListener("keydown", (event) => moveWithArrowKeys(event, index));
    boardElement.append(input);
  }
}

function moveWithArrowKeys(event, index) {
  const offsets = { ArrowUp: -9, ArrowDown: 9, ArrowLeft: -1, ArrowRight: 1 };
  if (!(event.key in offsets)) return;
  event.preventDefault();
  let next = index + offsets[event.key];
  if (event.key === "ArrowLeft" && index % 9 === 0) next = index;
  if (event.key === "ArrowRight" && index % 9 === 8) next = index;
  if (next >= 0 && next < 81) boardElement.children[next].focus();
}

function readBoard() {
  const values = [...boardElement.querySelectorAll(".cell")].map((cell) => Number(cell.value) || 0);
  return Array.from({ length: 9 }, (_, row) => values.slice(row * 9, row * 9 + 9));
}

function showBoard(puzzle, originalClues = null) {
  if (!Array.isArray(puzzle) || puzzle.length !== 9) return;
  givenCells = originalClues instanceof Set
    ? new Set(originalClues)
    : new Set(puzzle.flatMap((row, rowIndex) => row.map((value, colIndex) => value ? rowIndex * 9 + colIndex : null).filter((index) => index !== null)));

  const cells = boardElement.querySelectorAll(".cell");
  puzzle.flat().forEach((value, index) => {
    const cell = cells[index];
    cell.value = value || "";
    cell.classList.toggle("given", Boolean(value) && givenCells.has(index));
    cell.classList.remove("solved", "invalid");
  });
  updateClueCount();
}

function showSolution(solution) {
  const cells = boardElement.querySelectorAll(".cell");
  solution.flat().forEach((value, index) => {
    const cell = cells[index];
    cell.value = String(value);
    cell.classList.toggle("given", givenCells.has(index));
    cell.classList.toggle("solved", !givenCells.has(index));
    cell.classList.remove("invalid");
  });
  updateClueCount();
}

function updateClueCount() {
  const clues = readBoard().flat().filter(Boolean).length;
  document.querySelector("#clue-counter").textContent = `${clues} ${clues === 1 ? "clue" : "clues"}`;
}

function setStatus(message, kind = "") {
  statusElement.textContent = message;
  statusElement.className = `status-message${kind ? ` ${kind}` : ""}`;
}

function showToast(message) {
  const toast = document.querySelector("#toast");
  toast.textContent = message;
  toast.classList.add("visible");
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => toast.classList.remove("visible"), 2500);
}

function getHistory() {
  try {
    const history = JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
    return Array.isArray(history) ? history : [];
  } catch {
    return [];
  }
}

function saveHistory(record) {
  try {
    const history = getHistory();
    history.unshift(record);
    localStorage.setItem(HISTORY_KEY, JSON.stringify(history.slice(0, MAX_HISTORY)));
  } catch {
    showToast("Browser storage is unavailable; this attempt was not saved.");
  }
}

async function solveCurrentPuzzle() {
  const puzzle = readBoard();
  setStatus("Checking clues and solving with MRV + forward checking…", "loading");
  setBusy(true);
  const started = performance.now();
  try {
    const response = await fetch("/api/solve", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ puzzle }),
    });
    const result = await response.json();
    const elapsed = result.elapsed_seconds ?? Number(((performance.now() - started) / 1000).toFixed(4));
    const record = {
      id: crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`,
      timestamp: new Date().toISOString(),
      result: response.ok ? (result.solved ? "Solved" : "No solution") : "Invalid input",
      elapsed_seconds: elapsed,
      puzzle,
      solution: result.solution || null,
      steps: Array.isArray(result.steps) ? result.steps : [],
    };
    saveHistory(record);

    if (!response.ok) {
      setStatus(result.error || "The puzzle input is invalid.", "error");
      showToast("Invalid puzzle — clues were rejected.");
      return;
    }
    if (result.solved) {
      showSolution(result.solution);
      setStatus(`Solved in ${elapsed} seconds. Open history to inspect each algorithm step.`, "success");
    } else {
      setStatus(result.message || "These clues have no solution.", "error");
    }
  } catch (error) {
    setStatus("Could not reach the solver. Check your connection and try again.", "error");
    console.error("Solve request failed", error);
  } finally {
    setBusy(false);
  }
}

function setBusy(busy) {
  solveButton.disabled = busy;
  generateButton.disabled = busy;
  document.querySelectorAll(".cell").forEach((cell) => { cell.disabled = busy; });
  document.querySelector("#difficulty").disabled = busy;
  document.querySelector("#example-button").disabled = busy;
  document.querySelector("#clear-button").disabled = busy;
  solveButton.textContent = busy ? "Solving…" : "Solve puzzle";
}

async function generatePuzzle() {
  const difficulty = document.querySelector("#difficulty").value;
  setStatus(`Generating a unique ${difficulty} puzzle…`, "loading");
  setBusy(true);
  try {
    const response = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ difficulty }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Could not generate a puzzle.");
    showBoard(result.puzzle);
    setStatus(`Random ${result.difficulty} puzzle ready. Fill or solve it when you're ready.`, "success");
  } catch (error) {
    setStatus(error.message || "Could not generate a puzzle.", "error");
  } finally {
    setBusy(false);
  }
}

function renderGrid(puzzle) {
  if (!Array.isArray(puzzle) || puzzle.length !== 9) return "Puzzle not available.";
  return puzzle.map((row, index) => {
    const cells = row.map((value) => value || "·");
    const line = `${cells.slice(0, 3).join(" ")}  │  ${cells.slice(3, 6).join(" ")}  │  ${cells.slice(6).join(" ")}`;
    return index === 2 || index === 5 ? `${line}\n───────┼─────────┼───────` : line;
  }).join("\n");
}

function selectHistory(index) {
  const record = getHistory()[index];
  if (!record) return;
  selectedHistoryIndex = index;
  [...historyListElement.children].forEach((item, itemIndex) => item.classList.toggle("selected", itemIndex === index));
  loadHistoryButton.disabled = !Array.isArray(record.puzzle);
  historyDetailElement.replaceChildren();
  historyDetailElement.scrollTop = 0;

  const steps = Array.isArray(record.steps) ? record.steps : [];
  const backtracks = steps.filter((step) => step.startsWith("Backtrack:")).length;
  const guesses = steps.filter((step) => step.startsWith("Try ")).length;
  const mrvSelections = steps.filter((step) => step.startsWith("MRV selected")).length;
  const forwardCheckFailures = steps.filter((step) => step.startsWith("Forward checking failed")).length;
  const filledCells = record.solution
    ? record.solution.flat().filter(Boolean).length - (record.puzzle?.flat().filter(Boolean).length || 0)
    : 0;

  const meta = document.createElement("div");
  meta.className = "detail-meta";
  const resultPill = document.createElement("span");
  resultPill.className = `meta-pill${record.result === "Solved" ? " solved" : ""}`;
  resultPill.textContent = record.result || "Attempt";
  meta.append(resultPill);
  const datePill = document.createElement("span");
  datePill.className = "meta-pill";
  datePill.textContent = new Date(record.timestamp).toLocaleString();
  meta.append(datePill);
  const timePill = document.createElement("span");
  timePill.className = "meta-pill";
  timePill.textContent = `${record.elapsed_seconds ?? 0}s`;
  meta.append(timePill);
  historyDetailElement.append(meta);

  const statistics = document.createElement("div");
  statistics.className = "solve-statistics";
  [
    ["Total steps", String(steps.length)],
    ["Backtracks", String(backtracks)],
    ["Value trials", String(guesses)],
    ["MRV selections", String(mrvSelections)],
    ["Forward-check failures", String(forwardCheckFailures)],
    ["Cells filled", String(filledCells)],
  ].forEach(([label, value]) => {
    const tile = document.createElement("div");
    tile.className = "stat-tile";
    const number = document.createElement("strong");
    number.textContent = value;
    const caption = document.createElement("span");
    caption.textContent = label;
    tile.append(number, caption);
    statistics.append(tile);
  });
  historyDetailElement.append(statistics);

  appendHistorySection(historyDetailElement, "STARTING PUZZLE", renderGrid(record.puzzle), "history-grid");
  if (record.solution) appendHistorySection(historyDetailElement, "SOLUTION", renderGrid(record.solution), "history-grid");
  const title = document.createElement("h3");
  title.className = "history-section-title";
  title.textContent = `ALGORITHM STEPS${steps.length ? ` · ${steps.length}` : ""}`;
  historyDetailElement.append(title);

  if (!steps.length) {
    const note = document.createElement("p");
    note.className = "history-empty-note";
    note.textContent = "No step trace was saved for this attempt.";
    historyDetailElement.append(note);
    return;
  }

  const list = document.createElement("ol");
  list.className = "step-list";
  steps.forEach((step, stepIndex) => {
    const item = document.createElement("li");
    const number = document.createElement("span");
    number.textContent = String(stepIndex + 1).padStart(3, "0");
    const description = document.createElement("div");
    description.textContent = step;
    item.append(number, description);
    list.append(item);
  });
  historyDetailElement.append(list);
}

function appendHistorySection(parent, label, value, className) {
  const title = document.createElement("h3");
  title.className = "history-section-title";
  title.textContent = label;
  const content = document.createElement("pre");
  content.className = className;
  content.textContent = value;
  parent.append(title, content);
}

function renderHistory() {
  const history = getHistory();
  document.querySelector("#history-count").textContent = String(history.length);
  historyListElement.replaceChildren();
  selectedHistoryIndex = null;
  loadHistoryButton.disabled = true;

  if (!history.length) {
    const empty = document.createElement("div");
    empty.className = "empty-detail history-empty";
    const note = document.createElement("p");
    note.textContent = "No saved attempts yet. Solve a puzzle and it will appear here with its algorithm steps.";
    empty.append(note);
    historyListElement.append(empty);
    historyDetailElement.replaceChildren();
    const hint = document.createElement("div");
    hint.className = "empty-detail";
    const hintText = document.createElement("p");
    hintText.textContent = "Your browser keeps history on this device. Solve any puzzle to begin.";
    hint.append(hintText);
    historyDetailElement.append(hint);
    return;
  }

  history.forEach((record, index) => {
    const item = document.createElement("button");
    item.type = "button";
    item.className = "history-item";
    const title = document.createElement("strong");
    title.textContent = record.result || "Solve attempt";
    const subtitle = document.createElement("small");
    const date = new Date(record.timestamp);
    subtitle.textContent = `${date.toLocaleDateString()} · ${date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit"})} · ${record.steps?.length || 0} steps`;
    item.append(title, subtitle);
    item.addEventListener("click", () => selectHistory(index));
    historyListElement.append(item);
  });
  selectHistory(0);
}

function loadSelectedPuzzle() {
  const history = getHistory();
  const record = history[selectedHistoryIndex];
  if (!record?.puzzle) return;
  showBoard(record.puzzle);
  historyDialog.close();
  setStatus("Starting puzzle loaded from your browser history.", "success");
}

async function loadExample() {
  try {
    const response = await fetch("/api/example");
    const result = await response.json();
    showBoard(result.puzzle);
    setStatus("Example puzzle loaded. Press Solve puzzle when ready.");
  } catch {
    setStatus("Could not load the example puzzle.", "error");
  }
}

createBoard();
loadExample();
solveButton.addEventListener("click", solveCurrentPuzzle);
generateButton.addEventListener("click", generatePuzzle);
document.querySelector("#example-button").addEventListener("click", loadExample);
document.querySelector("#clear-button").addEventListener("click", () => {
  showBoard(Array.from({ length: 9 }, () => Array(9).fill(0)));
  setStatus("Board cleared. Enter your own clues.");
});
document.querySelector("#history-button").addEventListener("click", () => {
  renderHistory();
  historyDialog.showModal();
});
document.querySelector("#close-history").addEventListener("click", () => historyDialog.close());
loadHistoryButton.addEventListener("click", loadSelectedPuzzle);
document.querySelector("#clear-history").addEventListener("click", () => {
  if (!getHistory().length || !window.confirm("Delete all solve history saved in this browser?")) return;
  localStorage.removeItem(HISTORY_KEY);
  renderHistory();
  showToast("Solve history cleared.");
});
historyDialog.addEventListener("click", (event) => {
  if (event.target === historyDialog) historyDialog.close();
});
