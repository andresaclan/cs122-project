// Home page enhancements. Without JS the country list shows as plain checkboxes
// and the form still submits normally.

const combo = document.getElementById("country-combo");
const control = document.getElementById("combo-control");
const input = document.getElementById("country-filter");
const panel = document.getElementById("country-list");
const chips = document.getElementById("country-chips");
const empty = document.getElementById("country-empty");
const world = document.getElementById("include_world");
const sourceField = document.getElementById("source-country-field");
const sourceSelect = document.getElementById("source_country");
const boxes = Array.from(panel.querySelectorAll('input[name="countries"]'));
const byName = new Map(boxes.map((box) => [box.value, box]));

const CHIP_LIMIT = 6;   // chips shown before collapsing into "+N more"
let expanded = false;
// Selection order, so chips appear in the order countries were added.
let order = boxes.filter((box) => box.checked).map((box) => box.value);

combo.classList.add("enhanced");

// ----- Dropdown open/close ------------------------------------------------

function setOpen(open) {
  combo.classList.toggle("open", open);
  input.setAttribute("aria-expanded", String(open));
}

control.addEventListener("click", (event) => {
  if (event.target.closest(".chip")) return;
  input.focus();
  setOpen(true);
});
input.addEventListener("focus", () => setOpen(true));
document.addEventListener("click", (event) => {
  if (!combo.contains(event.target)) setOpen(false);
});
combo.addEventListener("focusout", (event) => {
  if (event.relatedTarget && !combo.contains(event.relatedTarget)) setOpen(false);
});
combo.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    setOpen(false);
    input.focus();
  }
});

// ----- Filtering and keyboard ---------------------------------------------

function visibleBoxes() {
  return boxes.filter((box) => !box.parentElement.hidden);
}

input.addEventListener("input", () => {
  const query = input.value.trim().toLowerCase();
  for (const box of boxes) {
    box.parentElement.hidden = !box.value.toLowerCase().includes(query);
  }
  empty.hidden = visibleBoxes().length > 0;
  setOpen(true);
});

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    // Enter adds the first match instead of submitting the form.
    event.preventDefault();
    const match = visibleBoxes().find((box) => !box.checked);
    if (match && input.value.trim()) {
      setChecked(match.value, true);
      input.value = "";
      input.dispatchEvent(new Event("input"));
    }
  } else if (event.key === "Tab") {
    // Skip the long country list; arrow keys reach it instead.
    setOpen(false);
  } else if (event.key === "ArrowDown") {
    event.preventDefault();
    setOpen(true);
    const first = visibleBoxes()[0];
    if (first) first.focus();
  } else if (event.key === "Backspace" && !input.value && order.length) {
    setChecked(order[order.length - 1], false);
  }
});

panel.addEventListener("keydown", (event) => {
  if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
  event.preventDefault();
  const list = visibleBoxes();
  const index = list.indexOf(document.activeElement);
  if (event.key === "ArrowUp" && index <= 0) return input.focus();
  const next = list[index + (event.key === "ArrowDown" ? 1 : -1)];
  if (next) next.focus();
});

// ----- Selection ----------------------------------------------------------

function setChecked(name, checked) {
  const box = byName.get(name);
  if (box) box.checked = checked;
  update();
}

panel.addEventListener("change", update);
if (world) world.addEventListener("change", update);

document.getElementById("country-clear").addEventListener("click", () => {
  boxes.forEach((box) => { box.checked = false; });
  update();
});

document.querySelectorAll(".preset").forEach((button) => {
  button.addEventListener("click", () => {
    const names = new Set(button.dataset.countries.split("|"));
    boxes.forEach((box) => { box.checked = names.has(box.value); });
    order = [];
    expanded = false;
    update();
  });
});

function makeChip(text, onRemove) {
  const chip = document.createElement("span");
  chip.className = "chip";
  chip.textContent = text;
  const remove = document.createElement("button");
  remove.type = "button";
  remove.textContent = "×";
  remove.setAttribute("aria-label", `Remove ${text}`);
  remove.addEventListener("click", onRemove);
  chip.append(remove);
  return chip;
}

function makeToggle(text) {
  const toggle = document.createElement("button");
  toggle.type = "button";
  toggle.className = "chip chip-more";
  toggle.textContent = text;
  toggle.addEventListener("click", () => {
    expanded = !expanded;
    update();
  });
  return toggle;
}

function update() {
  // Keep the selection order in step with the checkboxes.
  const checked = new Set(boxes.filter((box) => box.checked).map((box) => box.value));
  order = order.filter((name) => checked.has(name));
  for (const name of checked) if (!order.includes(name)) order.push(name);

  const shown = expanded ? order : order.slice(0, CHIP_LIMIT);
  const items = shown.map((name) => makeChip(name, () => setChecked(name, false)));
  if (order.length > CHIP_LIMIT) {
    items.push(makeToggle(expanded ? "Show less" : `+${order.length - CHIP_LIMIT} more`));
  }
  chips.replaceChildren(...items);
  input.placeholder = order.length ? "Add a country" : "Search countries";

  // The by-source chart can only break down a country that is in the comparison.
  const options = world && world.checked ? [...order, "World"] : order;
  const current = sourceSelect.value;
  sourceSelect.replaceChildren(...options.map((name) => new Option(name, name)));
  if (options.includes(current)) sourceSelect.value = current;
}

// ----- Chart type ----------------------------------------------------------

document.querySelectorAll('input[name="view"]').forEach((radio) => {
  radio.addEventListener("change", () => {
    sourceField.hidden = !(radio.checked && radio.value === "by_source");
  });
});

update();
