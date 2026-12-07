const SIZE = 9;
const CELL_COUNT = SIZE ** 3;
let cubeCanvas = document.querySelector("#cube-canvas");
const stage = document.querySelector("#viewport-stage");
const fallback = document.querySelector("#webgl-fallback");
const rendererBadge = document.querySelector("#renderer-badge");
const sliders = Object.fromEntries(["x", "y", "z"].map((axis) => [axis, document.querySelector(`#${axis}-slider`)]));
const values = { x: 4, y: 4, z: 4 };
const idOf = (x, y, z) => (x * SIZE + y) * SIZE + z;
const coordsOf = (id) => ({ x: Math.floor(id / 81), y: Math.floor((id % 81) / 9), z: id % 9 });

let solution = Array(CELL_COUNT).fill(0);
let puzzle = Array(CELL_COUNT).fill(0);
let events = [];
let progress = 0;
let selectedId = null;
let hoveredId = null;
let mode = "context";
let sliceAxis = "z";
let explodeAxis = "none";
let playTimer = null;
let activeRunLabel = "READY";
let cubeRequestBusy = false;

let renderMode = "none"; // "webgl" | "canvas2d" | "none"
let resetCameraFn = null;

// Three.js state
let scene;
let camera;
let renderer;
let controls;
let raycaster;
let pointer;
let cellMeshes = [];
let digitSprites = [];
let digitTextures = [];

// Canvas 2D 3D fallback state
let canvasCtx = null;
let canvas3DDirty = true;

let currentValues = puzzle.slice();
let candidateState = [];
const cellGroups = Array.from({ length: CELL_COUNT }, () => ({ lines: new Set(), boxes: new Set(), peers: new Set() }));
const lineGroups = [];
const boxGroups = [];

function addGroup(target, members) {
  const groupId = target.length;
  target.push(members);
  members.forEach((id) => {
    const details = target === lineGroups ? cellGroups[id].lines : cellGroups[id].boxes;
    details.add(groupId);
  });
}

function buildConstraintGroups() {
  for (let y = 0; y < 9; y += 1) for (let z = 0; z < 9; z += 1) addGroup(lineGroups, Array.from({ length: 9 }, (_, x) => idOf(x, y, z)));
  for (let x = 0; x < 9; x += 1) for (let z = 0; z < 9; z += 1) addGroup(lineGroups, Array.from({ length: 9 }, (_, y) => idOf(x, y, z)));
  for (let x = 0; x < 9; x += 1) for (let y = 0; y < 9; y += 1) addGroup(lineGroups, Array.from({ length: 9 }, (_, z) => idOf(x, y, z)));

  for (let z = 0; z < 9; z += 1) for (let bx = 0; bx < 3; bx += 1) for (let by = 0; by < 3; by += 1) {
    addGroup(boxGroups, Array.from({ length: 9 }, (_, i) => idOf(bx * 3 + Math.floor(i / 3), by * 3 + (i % 3), z)));
  }
  for (let y = 0; y < 9; y += 1) for (let bx = 0; bx < 3; bx += 1) for (let bz = 0; bz < 3; bz += 1) {
    addGroup(boxGroups, Array.from({ length: 9 }, (_, i) => idOf(bx * 3 + Math.floor(i / 3), y, bz * 3 + (i % 3))));
  }
  for (let x = 0; x < 9; x += 1) for (let by = 0; by < 3; by += 1) for (let bz = 0; bz < 3; bz += 1) {
    addGroup(boxGroups, Array.from({ length: 9 }, (_, i) => idOf(x, by * 3 + Math.floor(i / 3), bz * 3 + (i % 3))));
  }

  for (const id of cellGroups.keys()) {
    for (const groupId of cellGroups[id].lines) lineGroups[groupId].forEach((peer) => { if (peer !== id) cellGroups[id].peers.add(peer); });
    for (const groupId of cellGroups[id].boxes) boxGroups[groupId].forEach((peer) => { if (peer !== id) cellGroups[id].peers.add(peer); });
  }
}

function candidatesFor(id) {
  if (currentValues[id]) return [currentValues[id]];
  return [...(candidateState[id] || new Set())].sort((a, b) => a - b);
}

function initialCandidates(id) {
  const used = new Set();
  for (const peer of cellGroups[id].peers) if (puzzle[peer]) used.add(puzzle[peer]);
  return new Set(Array.from({ length: 9 }, (_, i) => i + 1).filter((digit) => !used.has(digit)));
}

function activeInspectId() {
  return hoveredId !== null ? hoveredId : selectedId;
}

function relationToInspect(id) {
  const focusId = activeInspectId();
  if (focusId === null) return "none";
  if (focusId === id) return "selected";
  const selected = cellGroups[focusId];
  const current = cellGroups[id];
  const sharesLine = [...selected.lines].some((group) => current.lines.has(group));
  const sharesBox = [...selected.boxes].some((group) => current.boxes.has(group));
  if (sharesLine && sharesBox) return "both";
  if (sharesLine) return "line";
  if (sharesBox) return "box";
  return "none";
}

function tintFor(id) {
  const relation = relationToInspect(id);
  if (relation === "selected") return 0x62d9e8;
  if (relation === "both") return 0xb69bff;
  if (relation === "line") return 0x4bc8d8;
  if (relation === "box") return 0xffbd69;
  if (puzzle[id]) return 0x7d9dff;
  if (currentValues[id]) return 0x76e0bd;
  return 0x2d415f;
}

function selectedSliceValue() {
  return values[sliceAxis];
}

function setBadgeText(text) {
  if (rendererBadge) rendererBadge.textContent = text;
}

function updateClueBadge() {
  const clues = puzzle.filter(Boolean).length;
  const badge = document.querySelector("#cell-count");
  if (badge) badge.textContent = `${clues} / ${CELL_COUNT} CLUES`;
}

function isCellPeeledOut(coords, activeLayer) {
  if (mode !== "peel") return false;
  if (sliceAxis === "y") return coords.y < activeLayer;
  return coords[sliceAxis] > activeLayer;
}

function applyVisibility() {
  const flatPanel = document.querySelector("#flat-panel");
  const layersPanel = document.querySelector("#layers-panel");
  const is2DPanel = mode === "flat" || mode === "layers";
  if (stage) stage.hidden = is2DPanel;
  if (flatPanel) flatPanel.hidden = mode !== "flat";
  if (layersPanel) layersPanel.hidden = mode !== "layers";

  if (mode === "flat") {
    renderFlatSlice();
    return;
  }
  if (mode === "layers") {
    renderAllLayers();
    return;
  }

  const activeLayer = selectedSliceValue();
  const focusId = activeInspectId();
  if (renderMode === "webgl" && cellMeshes.length) {
    cellMeshes.forEach((mesh, id) => {
      const coords = coordsOf(id);
      const inSlice = coords[sliceAxis] === activeLayer;
      const peeled = isCellPeeledOut(coords, activeLayer);
      const visible = (mode !== "isolate" || inSlice) && !peeled;
      mesh.visible = visible;
      const ghost = mode === "ghost" && !inSlice;
      const relation = relationToInspect(id);
      const isHighlighted = relation !== "none";
      const isFilled = Boolean(currentValues[id]);

      if (ghost) {
        mesh.scale.setScalar(0.54);
        mesh.material.opacity = 0.065;
        mesh.material.transparent = true;
        mesh.material.depthWrite = false;
      } else if (mode === "peel" && !inSlice) {
        mesh.scale.setScalar(isFilled || isHighlighted ? 0.7 : 0.36);
        mesh.material.opacity = isFilled || isHighlighted ? 0.72 : 0.18;
        mesh.material.transparent = !(isFilled || isHighlighted);
        mesh.material.depthWrite = isFilled || isHighlighted;
      } else if (mode === "context" && !isFilled && !isHighlighted) {
        mesh.scale.setScalar(0.42);
        mesh.material.opacity = 0.24;
        mesh.material.transparent = true;
        mesh.material.depthWrite = false;
      } else {
        mesh.scale.setScalar(relation === "selected" ? 0.94 : 0.86);
        mesh.material.opacity = 1;
        mesh.material.transparent = false;
        mesh.material.depthWrite = true;
      }

      mesh.material.color.setHex(tintFor(id));
      mesh.material.emissive.setHex(focusId === id ? 0x1e5660 : 0x000000);
      const sprite = digitSprites[id];
      const digit = currentValues[id];
      sprite.visible = visible && Boolean(digit) && !ghost;
      const texture = digit ? digitTextures[digit] : null;
      if (sprite.material.map !== texture) {
        sprite.material.map = texture;
        sprite.material.needsUpdate = true;
      }
      sprite.material.opacity = mode === "peel" && !inSlice ? 0.55 : 1;
    });
  } else if (renderMode === "canvas2d") {
    canvas3DDirty = true;
  }
}

function cellForAxisLayer(axis, layer, row, col) {
  if (axis === "z") return idOf(col, row, layer);
  if (axis === "y") return idOf(col, layer, row);
  return idOf(layer, col, row);
}

function selectedCellForSlice(row, col) {
  return cellForAxisLayer(sliceAxis, values[sliceAxis], row, col);
}

function captureGridFocus(grid) {
  if (!grid || !grid.contains(document.activeElement)) return null;
  const active = document.activeElement;
  if (active.dataset.id !== undefined) return `[data-id="${active.dataset.id}"]`;
  if (active.dataset.layer !== undefined) return `[data-layer="${active.dataset.layer}"]`;
  return null;
}

function restoreGridFocus(grid, selector) {
  if (selector) grid.querySelector(selector)?.focus({ preventScroll: true });
}

function renderAllLayers() {
  const grid = document.querySelector("#layers-grid");
  const title = document.querySelector("#layers-title");
  if (!grid) return;
  const focusedSelector = captureGridFocus(grid);
  const axisName = sliceAxis.toUpperCase();
  const planeLabel = sliceAxis === "x" ? "YZ" : sliceAxis === "y" ? "XZ" : "XY";
  if (title) title.textContent = `All 9 ${axisName} layers · ${planeLabel} planes`;
  grid.replaceChildren();
  const focusId = activeInspectId();
  const activeLayer = selectedSliceValue();

  for (let layer = 0; layer < SIZE; layer += 1) {
    const card = document.createElement("div");
    card.className = `layer-card${layer === activeLayer ? " active-layer" : ""}`;

    const header = document.createElement("button");
    header.type = "button";
    header.className = "layer-card-header";
    header.dataset.layer = String(layer);
    const clueCount = Array.from({ length: 81 }, (_, idx) => cellForAxisLayer(sliceAxis, layer, Math.floor(idx / 9), idx % 9))
      .filter((id) => currentValues[id]).length;
    header.innerHTML = `<span>${axisName} = ${layer + 1}</span><span>${clueCount}/81 filled</span>`;
    header.addEventListener("click", () => {
      values[sliceAxis] = layer;
      if (sliders[sliceAxis]) sliders[sliceAxis].value = String(layer + 1);
      const out = document.querySelector(`#${sliceAxis}-value`);
      if (out) {
        out.value = String(layer + 1);
        out.textContent = String(layer + 1);
      }
      applyVisibility();
    });
    card.append(header);

    const mini = document.createElement("div");
    mini.className = "layer-mini-grid";
    for (let row = 0; row < 9; row += 1) {
      for (let col = 0; col < 9; col += 1) {
        const id = cellForAxisLayer(sliceAxis, layer, row, col);
        const coords = coordsOf(id);
        const cell = document.createElement("button");
        cell.type = "button";
        cell.className = "layer-mini-cell";
        cell.dataset.id = String(id);
        cell.title = `Cell (${coords.x + 1}, ${coords.y + 1}, ${coords.z + 1})`;
        if (puzzle[id]) cell.classList.add("given");
        else if (currentValues[id]) cell.classList.add("replayed");
        else cell.classList.add("empty");

        if (selectedId === id) cell.classList.add("selected");
        if (focusId !== null && id !== focusId) {
          const sharesLine = [...cellGroups[focusId].lines].some((group) => cellGroups[id].lines.has(group));
          const sharesBox = [...cellGroups[focusId].boxes].some((group) => cellGroups[id].boxes.has(group));
          if (sharesLine && sharesBox) cell.classList.add("peer-both");
          else if (sharesLine) cell.classList.add("peer-line");
          else if (sharesBox) cell.classList.add("peer-box");
        }
        cell.textContent = currentValues[id] ? String(currentValues[id]) : "·";
        cell.addEventListener("click", () => {
          values[sliceAxis] = layer;
          if (sliders[sliceAxis]) sliders[sliceAxis].value = String(layer + 1);
          const out = document.querySelector(`#${sliceAxis}-value`);
          if (out) {
            out.value = String(layer + 1);
            out.textContent = String(layer + 1);
          }
          selectCell(id, { syncSlices: false });
        });
        mini.append(cell);
      }
    }
    card.append(mini);
    grid.append(card);
  }
  restoreGridFocus(grid, focusedSelector);
}

function renderFlatSlice() {
  const grid = document.querySelector("#flat-grid");
  const title = document.querySelector("#flat-title");
  const focusedSelector = captureGridFocus(grid);
  const axisName = sliceAxis.toUpperCase();
  const planeLabel = sliceAxis === "x" ? "YZ" : sliceAxis === "y" ? "XZ" : "XY";
  title.textContent = `${axisName} layer ${values[sliceAxis] + 1} · ${planeLabel} plane`;
  grid.replaceChildren();
  const focusId = activeInspectId();

  for (let row = 0; row < 9; row += 1) {
    for (let col = 0; col < 9; col += 1) {
      const id = selectedCellForSlice(row, col);
      const coords = coordsOf(id);
      const cell = document.createElement("button");
      cell.type = "button";
      cell.className = "flat-cell";
      cell.setAttribute("role", "gridcell");
      cell.title = `Cell (${coords.x + 1}, ${coords.y + 1}, ${coords.z + 1})`;
      cell.dataset.id = String(id);
      if (puzzle[id]) cell.classList.add("given");
      else if (currentValues[id]) cell.classList.add("replayed");
      if (selectedId === id) cell.classList.add("selected");
      if (focusId !== null && id !== focusId) {
        const sharesLine = [...cellGroups[focusId].lines].some((group) => cellGroups[id].lines.has(group));
        const sharesBox = [...cellGroups[focusId].boxes].some((group) => cellGroups[id].boxes.has(group));
        if (sharesLine && sharesBox) cell.classList.add("peer-both");
        else if (sharesLine) cell.classList.add("peer-line");
        else if (sharesBox) cell.classList.add("peer-box");
      }
      const value = currentValues[id];
      if (value) {
        const digit = document.createElement("span");
        digit.textContent = String(value);
        cell.append(digit);
      } else {
        cell.classList.add("has-candidates");
        const pencil = document.createElement("span");
        pencil.className = "flat-candidates";
        const possible = new Set(candidatesFor(id));
        for (let digit = 1; digit <= 9; digit += 1) {
          const mark = document.createElement("span");
          mark.textContent = possible.has(digit) ? String(digit) : "·";
          pencil.append(mark);
        }
        cell.append(pencil);
      }
      cell.addEventListener("click", () => selectCell(id, { syncSlices: false }));
      grid.append(cell);
    }
  }
  restoreGridFocus(grid, focusedSelector);
}

function inspectCell(id) {
  if (id === null || id === undefined) {
    document.querySelector("#inspect-title").textContent = "No cell selected";
    document.querySelector("#inspect-copy").textContent = "Hover or click a cube to inspect its 3 lines, 3 boxes, and legal candidates.";
    document.querySelector("#peer-count").textContent = "36 peers";
    document.querySelector("#candidate-list").innerHTML = '<span class="candidate-empty">Select an empty cell</span>';
    document.querySelector("#viewport-message").textContent = "Hover or click a cell to inspect its constraints";
    return;
  }

  const coords = coordsOf(id);
  document.querySelector("#inspect-title").textContent = `Cell (${coords.x + 1}, ${coords.y + 1}, ${coords.z + 1})`;
  const digit = currentValues[id];
  document.querySelector("#inspect-copy").textContent = digit
    ? `Digit ${digit} is ${puzzle[id] ? "a fixed clue" : "filled by the replay"}. Its 3 lines and 3 boxes connect it to 36 peers.`
    : "This cell is empty. Its candidate set is computed from all 36 line-and-box peers.";
  document.querySelector("#peer-count").textContent = `${cellGroups[id].peers.size} peers`;

  const list = document.querySelector("#candidate-list");
  list.replaceChildren();
  const possible = candidatesFor(id);
  if (!possible.length) {
    const empty = document.createElement("span");
    empty.className = "candidate-empty";
    empty.textContent = "No legal candidates";
    list.append(empty);
  } else {
    possible.forEach((value) => {
      const chip = document.createElement("span");
      chip.className = `candidate-chip${digit ? " fixed" : ""}`;
      chip.textContent = String(value);
      list.append(chip);
    });
  }
  document.querySelector("#viewport-message").textContent = `Inspecting (${coords.x + 1}, ${coords.y + 1}, ${coords.z + 1}) · ${cellGroups[id].lines.size} lines · ${cellGroups[id].boxes.size} boxes`;
}

function selectCell(id, { syncSlices = true } = {}) {
  selectedId = id;
  const coords = coordsOf(id);
  ["x", "y", "z"].forEach((axis) => {
    if (syncSlices && mode === "context" && Number(sliders[axis].value) !== coords[axis] + 1) {
      sliders[axis].value = String(coords[axis] + 1);
      values[axis] = coords[axis];
      document.querySelector(`#${axis}-value`).value = String(coords[axis] + 1);
      document.querySelector(`#${axis}-value`).textContent = String(coords[axis] + 1);
    }
    document.querySelector(`#entry-${axis}`).value = String(coords[axis] + 1);
  });
  document.querySelector("#entry-digit").value = puzzle[id] ? String(puzzle[id]) : "";
  document.querySelector("#entry-status").textContent = puzzle[id]
    ? `Cell (${coords.x + 1}, ${coords.y + 1}, ${coords.z + 1}) has clue ${puzzle[id]}. You can change or remove it.`
    : `Selected (${coords.x + 1}, ${coords.y + 1}, ${coords.z + 1}). Choose a digit to add a clue.`;
  document.querySelector("#entry-status").className = "entry-status";
  inspectCell(id);
  applyVisibility();
}

function setProgress(nextProgress) {
  progress = Math.max(0, Math.min(events.length, nextProgress));
  currentValues = puzzle.slice();
  candidateState = puzzle.map((value, id) => (value
    ? new Set([value])
    : events.length
      ? new Set(Array.from({ length: 9 }, (_, i) => i + 1))
      : initialCandidates(id)));

  for (let index = 0; index < progress; index += 1) {
    const event = events[index];
    if (!event.coords) continue;
    const { x, y, z } = event.coords;
    const id = idOf(x, y, z);
    if (event.type === "candidate_removed") candidateState[id].delete(event.candidate);
    if (event.type === "place") {
      currentValues[id] = event.value;
      candidateState[id] = new Set([event.value]);
    }
    if (event.type === "backtrack") {
      for (const coords of event.clear || []) {
        const clearedId = idOf(coords.x, coords.y, coords.z);
        currentValues[clearedId] = puzzle[clearedId];
        candidateState[clearedId] = puzzle[clearedId] ? new Set([puzzle[clearedId]]) : initialCandidates(clearedId);
      }
      for (const restored of event.restore || []) {
        const restoredId = idOf(restored.coords.x, restored.coords.y, restored.coords.z);
        candidateState[restoredId] = new Set(restored.candidates);
        currentValues[restoredId] = puzzle[restoredId] || (restored.candidates.length === 1 ? restored.candidates[0] : 0);
      }
    }
  }

  const lastEvent = progress ? events[progress - 1] : null;
  if (lastEvent?.coords) {
    selectedId = idOf(lastEvent.coords.x, lastEvent.coords.y, lastEvent.coords.z);
  }
  document.querySelector("#timeline").value = String(progress);
  document.querySelector("#event-current").textContent = String(progress).padStart(3, "0");
  const location = lastEvent?.coords ? `(${lastEvent.coords.x + 1}, ${lastEvent.coords.y + 1}, ${lastEvent.coords.z + 1})` : "";
  const description = lastEvent?.type === "place"
    ? `Place ${lastEvent.value} at ${location} · ${lastEvent.algorithm || lastEvent.kind || "solver"}`
    : lastEvent?.type === "candidate_removed"
      ? `Remove candidate ${lastEvent.candidate} at ${location} · ${lastEvent.algorithm || "propagation"}`
      : lastEvent?.type === "backtrack"
        ? `Backtrack ${lastEvent.value} at ${location} · restore branch state`
        : lastEvent?.type === "contradiction"
          ? `Contradiction at ${location} · this branch cannot continue`
          : lastEvent?.type === "truncated"
            ? `Replay reached its ${lastEvent.limit.toLocaleString()}-event limit. Some steps are omitted; the displayed board may be incomplete.`
            : "Ready to replay. Press play or step through the recorded events.";
  document.querySelector("#event-description").textContent = description;
    const replayTruncated = events.length > 0 && events[events.length - 1].type === "truncated";
  document.querySelector("#stream-label").textContent = progress === events.length
      ? `${activeRunLabel} · ${replayTruncated ? "TRUNCATED" : "COMPLETE"}`
    : `${activeRunLabel} · ${Math.round((progress / Math.max(events.length, 1)) * 100)}%`;

  inspectCell(activeInspectId());
  applyVisibility();
}

function stopPlayback() {
  if (playTimer !== null) window.clearTimeout(playTimer);
  playTimer = null;
  document.querySelector("#play-toggle").textContent = "▶";
  document.querySelector("#play-toggle").setAttribute("aria-label", "Play replay");
}

function playNext() {
  if (progress >= events.length) {
    stopPlayback();
    return;
  }
  setProgress(progress + 1);
  playTimer = window.setTimeout(playNext, Number(document.querySelector("#play-speed").value));
}

function togglePlayback() {
  if (!events.length) return;
  if (playTimer !== null) {
    stopPlayback();
    return;
  }
  if (progress >= events.length) setProgress(0);
  document.querySelector("#play-toggle").textContent = "Ⅱ";
  document.querySelector("#play-toggle").setAttribute("aria-label", "Pause replay");
  playNext();
}

function setGlobalButtonsDisabled(disabled) {
  ["#solve-cube", "#generate-cube", "#compare-algorithms", "#benchmark-suite", "#generation-difficulty", "#solve-algorithm"].forEach((sel) => {
    const el = document.querySelector(sel);
    if (el) el.disabled = disabled;
  });
  setEntryControlsDisabled(disabled);
}

async function fetchWithTimeout(url, options = {}, timeoutMs = 15000) {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } catch (error) {
    if (error?.name === "AbortError") {
      throw new Error("Request timed out. Make sure the Flask server is running and restart it if updated.");
    }
    throw error;
  } finally {
    window.clearTimeout(timer);
  }
}

async function solveCube() {
  const button = document.querySelector("#solve-cube");
  const algorithmId = document.querySelector("#solve-algorithm").value;
  const algorithmName = document.querySelector("#solve-algorithm").selectedOptions[0].textContent;
  if (cubeRequestBusy) return;
  cubeRequestBusy = true;
  stopPlayback();
  setGlobalButtonsDisabled(true);
  if (button) button.textContent = "Solving…";
  try {
    const response = await fetchWithTimeout("/api/cube/solve", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ puzzle, algorithm: algorithmId }),
    }, 20000);
    const result = await response.json().catch(() => ({}));
    if (!response.ok) {
      document.querySelector("#stream-label").textContent = "INVALID CUBE";
      throw new Error(result.error || "The cube could not be solved.");
    }
    if (!result.solved || !Array.isArray(result.solution)) {
      document.querySelector("#stream-label").textContent = "NO SOLUTION";
      throw new Error(result.message || "These clues have no valid 3D completion.");
    }
    solution = result.solution;
    events = Array.isArray(result.events) ? result.events : [];
    document.querySelector("#timeline").max = String(events.length);
    document.querySelector("#event-total").textContent = String(events.length).padStart(3, "0");
    activeRunLabel = `${result.algorithm_name || algorithmName} · ${result.unique ? "UNIQUE" : "MULTIPLE"} · ${result.elapsed_seconds}s`;
    setProgress(0);
    const replayNotice = events[events.length - 1]?.type === "truncated"
      ? ` The replay reached its ${events[events.length - 1].limit.toLocaleString()}-event limit; some steps are omitted.`
      : ` ${events.length} recorded events are ready to replay.`;
    document.querySelector("#event-description").textContent = `${result.message}${replayNotice}`;
  } catch (error) {
    if (!document.querySelector("#stream-label").textContent.includes("SOLUTION") && document.querySelector("#stream-label").textContent !== "INVALID CUBE") {
      document.querySelector("#stream-label").textContent = "SOLVER ERROR";
    }
    document.querySelector("#event-description").textContent = error.message || "Could not reach the 3D solver API.";
  } finally {
    cubeRequestBusy = false;
    setGlobalButtonsDisabled(false);
    if (button) button.textContent = `Solve with ${algorithmName}`;
  }
}

function setPuzzle(nextPuzzle, label = "PUZZLE READY") {
  stopPlayback();
  puzzle = nextPuzzle.slice();
  currentValues = puzzle.slice();
  solution = Array(CELL_COUNT).fill(0);
  events = [];
  progress = 0;
  selectedId = null;
  hoveredId = null;
  candidateState = puzzle.map((value, id) => (value ? new Set([value]) : initialCandidates(id)));
  activeRunLabel = label;
  updateClueBadge();
  document.querySelector("#timeline").max = "0";
  document.querySelector("#timeline").value = "0";
  document.querySelector("#event-current").textContent = "000";
  document.querySelector("#event-total").textContent = "000";
  document.querySelector("#event-description").textContent = "Puzzle ready. Choose a solver to record its candidate pruning and placements for replay.";
  document.querySelector("#stream-label").textContent = label;
  inspectCell(null);
  document.querySelector("#entry-status").textContent = "Select a cell or set coordinates to begin.";
  document.querySelector("#entry-status").className = "entry-status";
  clearComparisonResults();
  applyVisibility();
}

function clearComparisonResults() {
  const body = document.querySelector("#comparison-results");
  if (!body) return;
  body.replaceChildren();
  const row = document.createElement("tr");
  const cell = document.createElement("td");
  cell.colSpan = 8;
  cell.className = "comparison-empty";
  cell.textContent = "No benchmark has been run for this puzzle yet.";
  row.append(cell);
  body.append(row);
  const status = document.querySelector("#comparison-status");
  status.textContent = "Results are specific to the exact puzzle and machine. Run the comparison when ready.";
  status.className = "comparison-status";
}

function renderComparison(results) {
  const body = document.querySelector("#comparison-results");
  body.replaceChildren();
  const validResults = results.filter((result) => result.correct);
  const fastest = validResults.length ? Math.min(...validResults.map((result) => result.median_ms)) : Infinity;
  results.forEach((result) => {
    const row = document.createElement("tr");
    if (result.median_ms === fastest && result.correct) row.classList.add("fastest");
    const name = document.createElement("td");
    name.className = "algorithm-name";
    name.textContent = result.name;
    row.append(name);
    [
      `${result.median_ms.toFixed(4)} ms (${result.min_ms.toFixed(4)}–${result.max_ms.toFixed(4)})`,
      `${result.speedup_vs_ac3.toFixed(2)}×`,
      result.search_nodes.toLocaleString(),
      result.decisions.toLocaleString(),
      result.backtracks.toLocaleString(),
      result.values_removed === null ? "n/a" : result.values_removed.toLocaleString(),
    ].forEach((value) => {
      const cell = document.createElement("td");
      cell.textContent = value;
      row.append(cell);
    });
    const correctness = document.createElement("td");
    const pill = document.createElement("span");
    pill.className = `correct-pill${result.correct ? "" : " incorrect-pill"}`;
    pill.textContent = result.correct ? "VALID" : "FAILED";
    correctness.append(pill);
    row.append(correctness);
    body.append(row);
  });
}

async function compareAlgorithms(suite = false) {
  if (cubeRequestBusy) return;
  cubeRequestBusy = true;
  const button = document.querySelector(suite ? "#benchmark-suite" : "#compare-algorithms");
  setGlobalButtonsDisabled(true);
  if (button) button.textContent = suite ? "Running suite…" : "Benchmarking…";
  const status = document.querySelector("#comparison-status");
  status.textContent = suite
    ? "Generating a reproducible easy/medium/hard set, warming each solver, then interleaving timed runs…"
    : "Warming each solver, then interleaving five timed runs on this puzzle…";
  status.className = "comparison-status";
  try {
    const response = await fetchWithTimeout(suite ? "/api/cube/benchmark-suite" : "/api/cube/compare", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(suite ? {} : { puzzle }),
    }, 45000);
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.error || "Algorithm comparison failed.");
    if (!Array.isArray(result.algorithms)) throw new Error("The comparison response was incomplete.");
    renderComparison(result.algorithms);
    const validCount = result.algorithms.filter((algorithm) => algorithm.correct).length;
    const fastest = result.algorithms
      .filter((algorithm) => algorithm.correct)
      .sort((a, b) => a.median_ms - b.median_ms)[0];
    const scope = suite ? ` across ${result.puzzle_count} puzzles (${(result.suite || []).join(", ")})` : " on this puzzle";
    status.textContent = fastest
      ? `${validCount}/${result.algorithms.length} algorithms returned valid completions${scope}. Fastest: ${fastest.name} (${fastest.median_ms.toFixed(4)} ms median).`
      : `No algorithm returned a valid completion${scope}.`;
    status.className = `comparison-status${validCount ? " success" : " error"}`;
    document.querySelector("#comparison-note").textContent = `${result.metric_note} Speed-up is relative to AC-3 + MRV; the fastest valid result is highlighted. Search decisions are algorithm-specific, so compare them alongside correctness and runtime.`;
  } catch (error) {
    status.textContent = error.message || "Could not reach the algorithm comparison service.";
    status.className = "comparison-status error";
  } finally {
    cubeRequestBusy = false;
    setGlobalButtonsDisabled(false);
    document.querySelector("#compare-algorithms").textContent = "Compare this puzzle";
    document.querySelector("#benchmark-suite").textContent = "Run easy / medium / hard suite";
  }
}

async function generateCube() {
  const button = document.querySelector("#generate-cube");
  if (cubeRequestBusy) return;
  cubeRequestBusy = true;
  const difficulty = document.querySelector("#generation-difficulty").value;
  stopPlayback();
  setGlobalButtonsDisabled(true);
  button.textContent = "Generating…";
  document.querySelector("#stream-label").textContent = `${difficulty.toUpperCase()} · GENERATING`;
  try {
    const response = await fetchWithTimeout("/api/cube/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ difficulty }),
    }, 15000);
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.error || "Could not generate a puzzle.");
    setPuzzle(result.puzzle, `${difficulty.toUpperCase()} · UNIQUE · ${result.blanks} BLANKS`);
    document.querySelector("#event-description").textContent = `Generated a unique ${difficulty} puzzle with ${result.blanks} empty cells. Add clues or choose any solver to solve it.`;
  } catch (error) {
    document.querySelector("#stream-label").textContent = "GENERATION FAILED";
    document.querySelector("#event-description").textContent = error.message || "Could not reach the puzzle generator.";
  } finally {
    cubeRequestBusy = false;
    setGlobalButtonsDisabled(false);
    button.textContent = "Generate puzzle";
  }
}

function setEntryControlsDisabled(disabled) {
  ["entry-x", "entry-y", "entry-z", "entry-digit", "set-clue", "remove-clue", "reset-sample"].forEach((id) => {
    const el = document.querySelector(`#${id}`);
    if (el) el.disabled = disabled;
  });
}

function selectedCoordinateId() {
  const coords = ["x", "y", "z"].map((axis) => Number(document.querySelector(`#entry-${axis}`).value));
  if (coords.some((value) => !Number.isInteger(value) || value < 1 || value > 9)) {
    throw new Error("Coordinates X, Y, and Z must each be from 1 to 9.");
  }
  return idOf(coords[0] - 1, coords[1] - 1, coords[2] - 1);
}

function setClue() {
  const status = document.querySelector("#entry-status");
  try {
    const id = selectedCoordinateId();
    const digit = Number(document.querySelector("#entry-digit").value);
    if (!Number.isInteger(digit) || digit < 1 || digit > 9) throw new Error("Choose a digit from 1 to 9.");
    const conflict = [...cellGroups[id].peers].find((peer) => peer !== id && puzzle[peer] === digit);
    if (conflict !== undefined) {
      const coords = coordsOf(conflict);
      throw new Error(`Digit ${digit} already appears in a peer at (${coords.x + 1}, ${coords.y + 1}, ${coords.z + 1}).`);
    }
    const nextPuzzle = puzzle.slice();
    nextPuzzle[id] = digit;
    setPuzzle(nextPuzzle, "CUSTOM PUZZLE · UNSOLVED");
    selectCell(id, { syncSlices: false });
    status.textContent = `Clue ${digit} added at (${coordsOf(id).x + 1}, ${coordsOf(id).y + 1}, ${coordsOf(id).z + 1}).`;
    status.className = "entry-status success";
  } catch (error) {
    status.textContent = error.message;
    status.className = "entry-status error";
  }
}

function removeClue() {
  const status = document.querySelector("#entry-status");
  try {
    const id = selectedCoordinateId();
    if (!puzzle[id]) throw new Error("That cell has no clue to remove.");
    const nextPuzzle = puzzle.slice();
    nextPuzzle[id] = 0;
    setPuzzle(nextPuzzle, "CUSTOM PUZZLE · UNSOLVED");
    selectCell(id, { syncSlices: false });
    status.textContent = `Clue removed from (${coordsOf(id).x + 1}, ${coordsOf(id).y + 1}, ${coordsOf(id).z + 1}).`;
    status.className = "entry-status success";
  } catch (error) {
    status.textContent = error.message;
    status.className = "entry-status error";
  }
}

function handleCellEntryKeydown(event) {
  if (selectedId === null || event.altKey || event.ctrlKey || event.metaKey) return;
  if (/^[1-9]$/.test(event.key)) {
    event.preventDefault();
    document.querySelector("#entry-digit").value = event.key;
    setClue();
  } else if (event.key === "Backspace" || event.key === "Delete") {
    event.preventDefault();
    if (puzzle[selectedId]) removeClue();
  }
}

function enableCanvasKeyboard() {
  if (!cubeCanvas) return;
  cubeCanvas.tabIndex = 0;
  if (cubeCanvas.dataset.keyboardEditingBound === "true") return;
  cubeCanvas.dataset.keyboardEditingBound = "true";
  cubeCanvas.addEventListener("keydown", handleCellEntryKeydown);
}

async function loadCubeExample() {
  try {
    const response = await fetchWithTimeout("/api/cube/example", {}, 10000);
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.error || "Could not load the sample cube.");
    setPuzzle(result.puzzle, "SAMPLE PUZZLE · UNSOLVED");
  } catch (error) {
    document.querySelector("#stream-label").textContent = "LOAD FAILED";
    document.querySelector("#event-description").textContent = error.message || "Could not reach the sample cube loader.";
  }
}

function cellWorldPosition(coords) {
  const base = {
    x: (coords.x - 4) * 1.02,
    y: (4 - coords.y) * 1.02,
    z: (coords.z - 4) * 1.02,
  };
  if (explodeAxis === "all") {
    base.x *= 1.55;
    base.y *= 1.55;
    base.z *= 1.55;
  } else if (explodeAxis !== "none") {
    base[explodeAxis] *= 1.65;
  }
  return base;
}

function updateExplosion() {
  if (renderMode === "webgl" && cellMeshes.length) {
    cellMeshes.forEach((mesh, id) => {
      const pos = cellWorldPosition(coordsOf(id));
      mesh.position.set(pos.x, pos.y, pos.z);
    });
  } else if (renderMode === "canvas2d") {
    canvas3DDirty = true;
  }
}

function pickWebGLCell(event) {
  if (!renderer || mode === "flat") return null;
  const rect = cubeCanvas.getBoundingClientRect();
  if (!rect.width || !rect.height) return null;
  pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
  pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
  raycaster.setFromCamera(pointer, camera);
  const activeLayer = selectedSliceValue();
  const candidates = cellMeshes.filter((mesh, id) => {
    if (!mesh.visible) return false;
    if (mode === "ghost" && coordsOf(id)[sliceAxis] !== activeLayer) return false;
    return true;
  });
  const intersections = raycaster.intersectObjects(candidates, false);
  return intersections.length ? intersections[0].object.userData.id : null;
}

function importWithTimeout(url, timeoutMs = 4500) {
  return Promise.race([
    import(url),
    new Promise((_, reject) => window.setTimeout(() => reject(new Error(`Timeout loading ${url}`)), timeoutMs)),
  ]);
}

function hasWebGLSupport() {
  try {
    const probe = document.createElement("canvas");
    const gl = window.WebGLRenderingContext && (probe.getContext("webgl2") || probe.getContext("webgl") || probe.getContext("experimental-webgl"));
    if (!gl) return false;
    gl.getExtension("WEBGL_lose_context")?.loseContext();
    return true;
  } catch {
    return false;
  }
}

async function loadCdnPair(threeUrl, controlsUrl) {
  const THREE = await importWithTimeout(threeUrl, 3000);
  const { OrbitControls } = await importWithTimeout(controlsUrl, 3000);
  return { THREE, OrbitControls };
}

async function loadThreeModules() {
  try {
    return await loadCdnPair(
      "https://cdn.jsdelivr.net/npm/three@0.169.0/build/three.module.js",
      "https://cdn.jsdelivr.net/npm/three@0.169.0/examples/jsm/controls/OrbitControls.js",
    );
  } catch (jsDelivrError) {
    try {
      return await loadCdnPair(
      "https://esm.sh/three@0.169.0",
      "https://esm.sh/three@0.169.0/examples/jsm/controls/OrbitControls.js",
      );
    } catch (esmError) {
      throw new AggregateError([jsDelivrError, esmError], "Could not load Three.js from either CDN.");
    }
  }
}

async function initThree() {
  if (!hasWebGLSupport()) throw new Error("WebGL is unavailable in this browser.");
  enableCanvasKeyboard();
  const { THREE, OrbitControls } = await loadThreeModules();

  scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0b1324);
  camera = new THREE.PerspectiveCamera(42, 1, 0.1, 100);
  camera.position.set(13.5, 11.2, 16.5);
  renderer = new THREE.WebGLRenderer({ canvas: cubeCanvas, antialias: true, alpha: false });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;

  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.minDistance = 8;
  controls.maxDistance = 42;
  controls.target.set(0, 0, 0);
  resetCameraFn = () => {
    camera.position.set(13.5, 11.2, 16.5);
    controls.target.set(0, 0, 0);
    controls.update();
  };

  scene.add(new THREE.AmbientLight(0xd4e4ff, 1.65));
  const keyLight = new THREE.DirectionalLight(0xffffff, 3.0);
  keyLight.position.set(8, 12, 9);
  scene.add(keyLight);
  const rimLight = new THREE.PointLight(0x4698ff, 75, 36);
  rimLight.position.set(-8, 5, -7);
  scene.add(rimLight);

  const cageGeo = new THREE.BoxGeometry(9.45, 9.45, 9.45);
  const cageEdges = new THREE.EdgesGeometry(cageGeo);
  const cage = new THREE.LineSegments(cageEdges, new THREE.LineBasicMaterial({ color: 0x2c476e, transparent: true, opacity: 0.42 }));
  scene.add(cage);

  const geometry = new THREE.BoxGeometry(0.92, 0.92, 0.92);
  digitTextures = [];
  for (let value = 1; value <= 9; value += 1) {
    const canvas = document.createElement("canvas");
    canvas.width = 128;
    canvas.height = 128;
    const context = canvas.getContext("2d");
    context.fillStyle = "rgba(10, 18, 33, 0.82)";
    context.beginPath();
    if (context.roundRect) context.roundRect(14, 14, 100, 100, 24);
    else context.rect(14, 14, 100, 100);
    context.fill();
    context.strokeStyle = "rgba(220, 236, 255, 0.22)";
    context.lineWidth = 3;
    context.stroke();
    context.fillStyle = "#f4f8ff";
    context.font = "700 72px Manrope, sans-serif";
    context.textAlign = "center";
    context.textBaseline = "middle";
    context.fillText(String(value), 64, 67);
    const texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;
    digitTextures[value] = texture;
  }

  cellMeshes = [];
  digitSprites = [];
  for (let id = 0; id < CELL_COUNT; id += 1) {
    const material = new THREE.MeshStandardMaterial({ color: tintFor(id), roughness: 0.36, metalness: 0.12, emissive: 0x000000, emissiveIntensity: 0.65 });
    const mesh = new THREE.Mesh(geometry, material);
    mesh.userData.id = id;
    const pos = cellWorldPosition(coordsOf(id));
    mesh.position.set(pos.x, pos.y, pos.z);
    scene.add(mesh);
    cellMeshes.push(mesh);

    const sprite = new THREE.Sprite(new THREE.SpriteMaterial({
      map: currentValues[id] ? digitTextures[currentValues[id]] : null,
      transparent: true,
      depthTest: true,
      depthWrite: false,
      sizeAttenuation: true,
    }));
    sprite.position.copy(mesh.position).add(camera.position.clone().sub(mesh.position).normalize().multiplyScalar(0.82));
    sprite.scale.set(0.48, 0.48, 1);
    sprite.renderOrder = 2;
    scene.add(sprite);
    digitSprites.push(sprite);
  }

  raycaster = new THREE.Raycaster();
  pointer = new THREE.Vector2();
  let downPos = null;
  cubeCanvas.addEventListener("pointerdown", (event) => { downPos = { x: event.clientX, y: event.clientY }; });
  cubeCanvas.addEventListener("pointermove", (event) => {
    if (event.buttons !== 0) return;
    const hitId = pickWebGLCell(event);
    if (hitId !== hoveredId) {
      hoveredId = hitId;
      inspectCell(activeInspectId());
      applyVisibility();
    }
  });
  cubeCanvas.addEventListener("pointerup", (event) => {
    if (!downPos) return;
    const dist = Math.hypot(event.clientX - downPos.x, event.clientY - downPos.y);
    downPos = null;
    if (dist <= 5) {
      const hitId = pickWebGLCell(event);
      if (hitId !== null) {
        selectCell(hitId, { syncSlices: mode === "context" });
        cubeCanvas.focus({ preventScroll: true });
      }
    }
  });
  cubeCanvas.addEventListener("pointerleave", () => {
    if (hoveredId !== null) {
      hoveredId = null;
      inspectCell(activeInspectId());
      applyVisibility();
    }
  });
  cubeCanvas.addEventListener("webglcontextlost", (event) => {
    event.preventDefault();
    if (renderMode === "webgl") {
      renderMode = "none";
      initCanvas3DFallback();
    }
  });

  const resize = () => {
    const width = Math.max(1, stage.clientWidth);
    const height = Math.max(1, stage.clientHeight);
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
  };
  new ResizeObserver(resize).observe(stage);
  resize();

  const labelDirection = new THREE.Vector3();
  const animate = () => {
    requestAnimationFrame(animate);
    controls.update();
    cellMeshes.forEach((mesh, id) => {
      if (!digitSprites[id].visible) return;
      labelDirection.copy(camera.position).sub(mesh.position).normalize().multiplyScalar(0.86 * mesh.scale.x);
      digitSprites[id].position.copy(mesh.position).add(labelDirection);
    });
    renderer.render(scene, camera);
  };
  renderMode = "webgl";
  if (fallback) fallback.hidden = true;
  setBadgeText("WEBGL 3D");
  animate();
  applyVisibility();
}

function initCanvas3DFallback() {
  enableCanvasKeyboard();
  canvasCtx = cubeCanvas?.getContext("2d") || null;
  if (!canvasCtx && cubeCanvas?.parentNode) {
    const freshCanvas = cubeCanvas.cloneNode(false);
    cubeCanvas.replaceWith(freshCanvas);
    cubeCanvas = freshCanvas;
    canvasCtx = cubeCanvas.getContext("2d");
    enableCanvasKeyboard();
  }
  if (!canvasCtx) return false;

  let yaw = 0.66;
  let pitch = 0.46;
  let zoom = 1;
  let targetYaw = yaw;
  let targetPitch = pitch;
  let targetZoom = zoom;
  let projectedHits = [];
  let dragging = false;
  let dragStart = null;
  let downPos = null;

  resetCameraFn = () => {
    targetYaw = 0.66;
    targetPitch = 0.46;
    targetZoom = 1;
    canvas3DDirty = true;
  };
  const resize = () => {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    cubeCanvas.width = Math.round(Math.max(1, stage.clientWidth) * dpr);
    cubeCanvas.height = Math.round(Math.max(1, stage.clientHeight) * dpr);
    canvas3DDirty = true;
  };
  new ResizeObserver(resize).observe(stage);
  resize();

  function projectPoint(px, py, pz, width, height) {
    const cosY = Math.cos(yaw), sinY = Math.sin(yaw);
    const cosP = Math.cos(pitch), sinP = Math.sin(pitch);
    const x1 = px * cosY - pz * sinY;
    const z1 = px * sinY + pz * cosY;
    const y2 = py * cosP - z1 * sinP;
    const z2 = py * sinP + z1 * cosP;
    const depth = 20 / zoom - z2;
    const scale = Math.min(width, height) * 1.45 / Math.max(4, depth);
    return { sx: width * 0.5 + x1 * scale, sy: height * 0.5 - y2 * scale, depth, scale };
  }
  function hexToRgba(hex, alpha) {
    return `rgba(${(hex >> 16) & 255}, ${(hex >> 8) & 255}, ${hex & 255}, ${alpha})`;
  }
  function pickProjectedCell(clientX, clientY) {
    const rect = cubeCanvas.getBoundingClientRect();
    const x = clientX - rect.left, y = clientY - rect.top;
    for (let i = projectedHits.length - 1; i >= 0; i -= 1) {
      const hit = projectedHits[i];
      if (Math.abs(x - hit.sx) <= hit.half && Math.abs(y - hit.sy) <= hit.half) return hit.id;
    }
    return null;
  }

  cubeCanvas.addEventListener("pointerdown", (event) => {
    dragging = true;
    dragStart = { x: event.clientX, y: event.clientY, yaw: targetYaw, pitch: targetPitch };
    downPos = { x: event.clientX, y: event.clientY };
    cubeCanvas.setPointerCapture?.(event.pointerId);
  });
  cubeCanvas.addEventListener("pointermove", (event) => {
    if (dragging && dragStart) {
      targetYaw = dragStart.yaw + (event.clientX - dragStart.x) * 0.008;
      targetPitch = Math.max(-1.25, Math.min(1.25, dragStart.pitch + (event.clientY - dragStart.y) * 0.008));
      canvas3DDirty = true;
      return;
    }
    const hitId = pickProjectedCell(event.clientX, event.clientY);
    if (hitId !== hoveredId) {
      hoveredId = hitId;
      inspectCell(activeInspectId());
      canvas3DDirty = true;
    }
  });
  cubeCanvas.addEventListener("pointerup", (event) => {
    if (downPos) {
      const dist = Math.hypot(event.clientX - downPos.x, event.clientY - downPos.y);
      if (dist <= 5) {
        const hitId = pickProjectedCell(event.clientX, event.clientY);
        if (hitId !== null) {
          selectCell(hitId, { syncSlices: mode === "context" });
          cubeCanvas.focus({ preventScroll: true });
        }
      }
    }
    dragging = false;
    dragStart = null;
    downPos = null;
  });
  cubeCanvas.addEventListener("pointerleave", () => {
    dragging = false;
    dragStart = null;
    if (hoveredId !== null) {
      hoveredId = null;
      inspectCell(activeInspectId());
      canvas3DDirty = true;
    }
  });
  cubeCanvas.addEventListener("wheel", (event) => {
    event.preventDefault();
    targetZoom = Math.max(0.38, Math.min(2.2, targetZoom * (event.deltaY > 0 ? 0.92 : 1.08)));
    canvas3DDirty = true;
  }, { passive: false });

  const renderFrame = () => {
    requestAnimationFrame(renderFrame);
    if (mode === "flat" || mode === "layers") return;
    const dy = targetYaw - yaw, dp = targetPitch - pitch, dz = targetZoom - zoom;
    if (Math.abs(dy) > 0.0005 || Math.abs(dp) > 0.0005 || Math.abs(dz) > 0.0005) {
      yaw += dy * 0.22;
      pitch += dp * 0.22;
      zoom += dz * 0.22;
      canvas3DDirty = true;
    }
    if (!canvas3DDirty) return;
    canvas3DDirty = false;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const width = Math.max(1, stage.clientWidth), height = Math.max(1, stage.clientHeight);
    canvasCtx.setTransform(dpr, 0, 0, dpr, 0, 0);
    canvasCtx.clearRect(0, 0, width, height);
    const activeLayer = selectedSliceValue();
    const drawList = [];
    for (let id = 0; id < CELL_COUNT; id += 1) {
      const coords = coordsOf(id);
      const inSlice = coords[sliceAxis] === activeLayer;
      if (mode === "isolate" && !inSlice) continue;
      if (isCellPeeledOut(coords, activeLayer)) continue;
      const pos = cellWorldPosition(coords);
      drawList.push({ id, inSlice, ghost: mode === "ghost" && !inSlice, proj: projectPoint(pos.x, pos.y, pos.z, width, height) });
    }
    drawList.sort((a, b) => b.proj.depth - a.proj.depth);
    projectedHits = [];
    const focusId = activeInspectId();
    for (const { id, inSlice, ghost, proj } of drawList) {
      const digit = currentValues[id];
      const relation = relationToInspect(id);
      const highlighted = relation !== "none";
      let factor = mode === "context" && !digit && !highlighted ? 0.42 : 0.84;
      let alpha = mode === "context" && !digit && !highlighted ? 0.24 : 0.94;
      if (ghost) { factor = 0.54; alpha = 0.065; }
      else if (mode === "peel" && !inSlice) { factor = digit || highlighted ? 0.68 : 0.36; alpha = digit || highlighted ? 0.65 : 0.18; }
      if (relation === "selected") factor = 0.94;
      const size = Math.max(4, proj.scale * factor), half = size / 2;
      const x = proj.sx - half, y = proj.sy - half;
      canvasCtx.fillStyle = hexToRgba(tintFor(id), alpha);
      canvasCtx.beginPath();
      if (canvasCtx.roundRect) canvasCtx.roundRect(x, y, size, size, Math.max(2, size * 0.18));
      else canvasCtx.rect(x, y, size, size);
      canvasCtx.fill();
      if (!ghost) {
        canvasCtx.strokeStyle = relation === "selected" ? "rgba(255,255,255,.9)" : highlighted ? "rgba(255,255,255,.45)" : "rgba(255,255,255,.14)";
        canvasCtx.lineWidth = relation === "selected" ? 2 : 1;
        canvasCtx.stroke();
        if (digit) {
          canvasCtx.fillStyle = "#071122";
          canvasCtx.font = `800 ${Math.max(9, Math.round(size * 0.56))}px Manrope, sans-serif`;
          canvasCtx.textAlign = "center";
          canvasCtx.textBaseline = "middle";
          canvasCtx.fillText(String(digit), proj.sx, proj.sy + 0.5);
        }
      }
      if (!ghost) projectedHits.push({ id, sx: proj.sx, sy: proj.sy, half: Math.max(half, 6) });
    }
  };
  renderMode = "canvas2d";
  if (fallback) fallback.hidden = true;
  setBadgeText("CANVAS 3D");
  renderFrame();
  applyVisibility();
  return true;
}
function setupControls() {
  document.querySelector("#layers-grid")?.addEventListener("keydown", handleCellEntryKeydown);
  document.querySelector("#flat-grid")?.addEventListener("keydown", handleCellEntryKeydown);
  Object.entries(sliders).forEach(([axis, slider]) => slider?.addEventListener("input", () => {
    values[axis] = Number(slider.value) - 1;
    const out = document.querySelector(`#${axis}-value`);
    if (out) {
      out.value = slider.value;
      out.textContent = slider.value;
    }
    applyVisibility();
  }));
  document.querySelector("#slice-axis")?.addEventListener("change", (event) => {
    sliceAxis = event.target.value;
    applyVisibility();
  });
  document.querySelector("#layer-prev")?.addEventListener("click", () => stepActiveLayer(-1));
  document.querySelector("#layer-next")?.addEventListener("click", () => stepActiveLayer(1));
  document.querySelector("#reset-camera")?.addEventListener("click", () => {
    if (resetCameraFn) resetCameraFn();
  });

  document.querySelectorAll(".mode-button").forEach((button) => button.addEventListener("click", () => {
    mode = button.dataset.mode;
    document.querySelectorAll(".mode-button").forEach((item) => item.classList.toggle("active", item === button));
    applyVisibility();
  }));
  document.querySelector("#explode-axis")?.addEventListener("change", (event) => {
    explodeAxis = event.target.value;
    updateExplosion();
  });
  const timeline = document.querySelector("#timeline");
  if (timeline) {
    timeline.max = String(events.length);
    timeline.addEventListener("input", (event) => {
      stopPlayback();
      setProgress(Number(event.target.value));
    });
  }
  const eventTotal = document.querySelector("#event-total");
  if (eventTotal) eventTotal.textContent = String(events.length).padStart(3, "0");
  document.querySelector("#play-toggle")?.addEventListener("click", togglePlayback);
  document.querySelector("#step-start")?.addEventListener("click", () => {
    stopPlayback();
    setProgress(0);
  });
  document.querySelector("#step-back")?.addEventListener("click", () => {
    stopPlayback();
    setProgress(progress - 1);
  });
  document.querySelector("#step-forward")?.addEventListener("click", () => {
    stopPlayback();
    setProgress(progress + 1);
  });
  document.querySelector("#step-end")?.addEventListener("click", () => {
    stopPlayback();
    setProgress(events.length);
  });
  document.querySelector("#play-speed")?.addEventListener("change", () => {
    if (playTimer !== null) {
      stopPlayback();
      togglePlayback();
    }
  });
  document.querySelector("#solve-cube")?.addEventListener("click", solveCube);
  document.querySelector("#solve-algorithm")?.addEventListener("change", (event) => {
    const name = event.target.selectedOptions[0]?.textContent || "selected algorithm";
    const button = document.querySelector("#solve-cube");
    if (button) button.textContent = `Solve with ${name}`;
  });
  document.querySelector("#generate-cube")?.addEventListener("click", generateCube);
  document.querySelector("#compare-algorithms")?.addEventListener("click", () => compareAlgorithms(false));
  document.querySelector("#benchmark-suite")?.addEventListener("click", () => compareAlgorithms(true));
  document.querySelector("#set-clue")?.addEventListener("click", setClue);
  document.querySelector("#remove-clue")?.addEventListener("click", removeClue);
  document.querySelector("#reset-sample")?.addEventListener("click", loadCubeExample);
  ["entry-x", "entry-y", "entry-z"].forEach((id) => {
    document.querySelector(`#${id}`)?.addEventListener("input", () => {
      try {
        const idNum = selectedCoordinateId();
        selectCell(idNum, { syncSlices: false });
      } catch {
        // Ignore partial/out-of-range typing until complete
      }
    });
  });
  ["entry-x", "entry-y", "entry-z", "entry-digit"].forEach((id) => {
    document.querySelector(`#${id}`)?.addEventListener("keydown", (event) => {
      if (event.key === "Enter") setClue();
    });
  });
}

buildConstraintGroups();
updateClueBadge();
setupControls();

initThree().catch((error) => {
  console.warn("WebGL Three.js initialization unavailable, activating built-in Canvas 3D renderer:", error);
  if (!initCanvas3DFallback()) {
    setBadgeText("FLAT 2D ONLY");
    if (fallback) {
      fallback.hidden = false;
      fallback.textContent = "3D rendering could not start in this browser. Switch to the Flat 2D slice view on the right.";
    }
  }
});

loadCubeExample();
