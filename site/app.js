/* FitMatch AI showcase — renders captured engine output.
 *
 * The site is static, so it cannot call the API. `data/demo.json` is produced by
 * scripts/build_showcase_data.py, which asks the real FastAPI engine for real
 * answers. Nothing here re-implements the scoring rules. */

const state = { data: null, profile: "medium", fit: "regular" };

const el = (tag, className, text) => {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
};

function makeSegments(container, items, activeKey, onPick, labelKey = "label") {
  container.replaceChildren();
  for (const item of items) {
    const button = el("button", null, item[labelKey]);
    button.type = "button";
    button.setAttribute("aria-pressed", String(item.key === activeKey));
    button.addEventListener("click", () => onPick(item.key));
    container.append(button);
  }
}

function renderMeta() {
  const profile = state.data.profiles.find((p) => p.key === state.profile);
  const fit = state.data.fits.find((f) => f.key === state.fit);
  const meta = document.getElementById("demo-meta");
  meta.textContent = `${profile.label} · chest ${profile.chest} in, shoulder ${profile.shoulder} in, waist ${profile.waist} in, height ${profile.height} in · ${fit.label} · ${state.data.category}`;
}

function renderResults() {
  const container = document.getElementById("results");
  const group = state.data.results[state.profile]?.[state.fit];
  container.replaceChildren();
  container.setAttribute("aria-busy", "false");

  if (!group || !group.rows.length) {
    container.append(el("p", "results-empty", "No stored measurements for this combination yet."));
    return;
  }

  const rows = [...group.rows].sort((a, b) => (b.score ?? 0) - (a.score ?? 0));
  const best = rows[0];

  for (const row of rows) {
    const card = el("article", "card");
    if (row.brand === best.brand && row.size === best.size) {
      card.classList.add("is-best");
      card.append(el("span", "best-flag", "Best match"));
    }

    const head = el("div", "card-head");
    head.append(el("span", "card-brand", row.brand));

    const body = el("div");
    body.style.display = "flex";
    body.style.alignItems = "baseline";
    body.style.justifyContent = "space-between";
    body.style.gap = "10px";

    body.append(el("span", "size-badge", row.available ? `Size ${row.size}` : "—"));
    body.append(el("span", "card-fit", row.fit || ""));

    const metrics = el("div", "metrics");
    const addMetric = (label, value) => {
      if (value === null || value === undefined) return;
      const span = el("span");
      span.append(el("b", null, String(value)));
      span.append(document.createTextNode(` ${label}`));
      metrics.append(span);
    };
    addMetric("score", row.score !== null ? `${row.score}%` : null);
    addMetric("confidence", row.confidence !== null ? `${row.confidence}%` : null);
    addMetric("chest ease", row.ease_in !== null ? `${row.ease_in} in` : null);

    const meter = el("div", "meter");
    const fill = el("i");
    fill.style.width = `${row.score ?? 0}%`;
    meter.append(fill);

    card.append(head, body, metrics, meter);
    if (row.reason) card.append(el("p", "reason", row.reason));
    container.append(card);
  }
}

function render() {
  makeSegments(
    document.getElementById("profile-buttons"),
    state.data.profiles,
    state.profile,
    (key) => { state.profile = key; render(); },
  );
  makeSegments(
    document.getElementById("fit-buttons"),
    state.data.fits,
    state.fit,
    (key) => { state.fit = key; render(); },
  );
  renderMeta();
  renderResults();
}

async function boot() {
  try {
    const response = await fetch("data/demo.json");
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    state.data = await response.json();
    render();
  } catch (error) {
    const container = document.getElementById("results");
    container.replaceChildren(
      el("p", "results-empty", "The captured results could not be loaded. Open the page over HTTP (not file://) and try again."),
    );
    console.error("demo data failed to load:", error);
  }
}

boot();
