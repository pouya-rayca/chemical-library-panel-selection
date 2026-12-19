import { h, render } from "preact";
import { useState, useMemo } from "preact/hooks";
import htm from "htm";
import { allowed, loadStudy, score, alternatives } from "./model.js";

const html = htm.bind(h);
const fmt = (x) => x.toFixed(3);
const id = (i) => "#" + String(i).padStart(2, "0");
const change = (x) => (x > 0 ? "+" : "") + fmt(x);
const tint = (value) => "hsl(173 46% " + (97 - value * 73) + "%)";

function Metric({ name, value, note }) {
  return html`<section class="metric">
    <label>${name}</label><strong>${value}</strong><small>${note}</small>
  </section>`;
}

function Matrix({ d, selected, focused, onFocus }) {
  const scale = 480 / d.ids.length;
  return html`<section class="tile">
    <h2>Pairwise similarity</h2>
    <p>
      Point to a cell to compare its two structures. Selected columns have a
      dark marker.
    </p>
    <svg
      viewBox="-35 -37 518 520"
      aria-label="Pairwise Tanimoto similarity heatmap"
    >
      ${d.ids.map(
        (i) =>
          html`<g key=${i}>
            <text
              x="-5"
              y=${(i + 0.6) * scale}
              text-anchor="end"
              font-size=${Math.min(14, scale * 0.65)}
              >${id(i)}</text
            >
            <text
              x=${(i + 0.5) * scale}
              y="-12"
              text-anchor="middle"
              font-size=${Math.min(14, scale * 0.65)}
              >${id(i)}</text
            >
            ${selected.includes(i) &&
            html`<rect
              x=${i * scale}
              width=${scale - 1}
              height="5"
              y="-7"
              fill="#122d37"
            />`}
            ${d.ids.map(
              (j) =>
                html`<rect
                  key=${j}
                  x=${j * scale}
                  y=${i * scale}
                  width=${scale - 0.7}
                  height=${scale - 0.7}
                  fill=${tint(d.matrix[i][j])}
                  stroke=${i === focused[0] && j === focused[1]
                    ? "#e26f25"
                    : "none"}
                  stroke-width="3"
                  onPointerEnter=${() => onFocus([i, j])}
                  onClick=${() => onFocus([i, j])}
                />`,
            )}
          </g>`,
      )}
    </svg>
    <div class="legend"><span>0</span><i></i><span>1</span></div>
    <div class="pair">
      <b>${fmt(d.matrix[focused[0]][focused[1]])}</b>
      ${focused.map(
        (i, k) =>
          html`<div>
            <select
              aria-label=${k === 0 ? "Matrix row" : "Matrix column"}
              value=${i}
              onChange=${(e) =>
                onFocus(
                  focused.map((v, a) => (k === a ? Number(e.target.value) : v)),
                )}
            >
              ${d.ids.map((j) => html`<option value=${j}>${id(j)}</option>`)}
            </select>
            <code>${d.labels[i]}</code> · ${d.groups[i]}
          </div>`,
      )}
    </div>
  </section>`;
}

function Explore({ study: d, filename }) {
  const [selected, setSelected] = useState(d.initial);
  const [threshold, setThreshold] = useState(0.35);
  const [focused, setFocused] = useState([0, Math.min(1, d.ids.length - 1)]);
  const [objective, setObjective] = useState("floor");
  const metrics = useMemo(() => score(d, selected), [d, selected]);
  const swaps = useMemo(
    () => alternatives(d, selected, objective),
    [d, selected, objective],
  );
  const uncovered = metrics.values.filter((v) => v < threshold).length;
  const solver = d.solver;
  const full = selected.length === d.size;
  const rows = [...d.ids].sort(
    (a, b) => metrics.values[a] - metrics.values[b] || a - b,
  );
  function save() {
    const report = {
      source: filename,
      selected,
      complete: full,
      threshold,
      below_threshold: uncovered,
      weighted_mean: metrics.mean,
      minimum: metrics.floor,
      best_similarity: metrics.values,
      representative: metrics.closest,
    };
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(report, null, 2)], { type: "application/json" }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "panel-analysis.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
  }
  return html`<article>
    <div class="toolbar">
      <span>${filename} · ${d.ids.length} structures</span>
      <button onClick=${() => setSelected(d.initial)}>
        ${solver ? "Load solver panel" : "Reset panel"}
      </button>
      ${d.greedy &&
      html`<button onClick=${() => setSelected(d.greedy)}>
        Load greedy panel
      </button>`}
      <button class="primary" onClick=${save}>Export analysis</button>
    </div>
    <div class="metrics" aria-live="polite">
      <${Metric}
        name="Panel size"
        value=${selected.length + " / " + d.size}
        note=${full ? "Complete panel" : "Partial panel"}
      />
      <${Metric}
        name="Worst similarity"
        value=${fmt(metrics.floor)}
        note=${"Weakest match " + id(rows[0])}
      />
      <${Metric}
        name="Weighted mean"
        value=${fmt(metrics.mean)}
        note="All demand rows"
      />
      <${Metric}
        name="Below threshold"
        value=${uncovered}
        note=${"Similarity < " + fmt(threshold)}
      />
    </div>
    ${solver &&
    html`<p class="certificate">
      Imported solver floor <b>${fmt(solver.guaranteed_floor)}</b> · Upper bound
      <b>${fmt(solver.upper_bound)}</b> ·
      ${solver.certified_optimal
        ? "Solver reports optimality"
        : "Search stopped early"}.
      ${full && metrics.floor > solver.upper_bound
        ? "Warning — this panel exceeds the reported bound. Check the source files."
        : ""}
    </p>`}
    <div class="grid">
      <section class="tile">
        <h2>Coverage by molecule</h2>
        <p>
          Remove a checked member to free a slot. Required members and
          infeasible additions are locked.
        </p>
        <label class="slider"
          >Threshold
          <input
            aria-label="Threshold"
            type="range"
            min="0"
            max="1"
            step=".01"
            value=${threshold}
            onInput=${(e) => setThreshold(Number(e.target.value))}
          />
          ${fmt(threshold)}</label
        >
        <div class="row heading">
          <span>Panel</span><span>Family</span><span>Similarity</span
          ><span>Match</span>
        </div>
        <div class="molecules">
          ${rows.map((i) => {
            const active = selected.includes(i);
            const next = active
              ? selected.filter((v) => v !== i)
              : [...selected, i];
            const target = metrics.closest[i];
            return html`<div class="row" key=${i}>
              <label title=${d.labels[i]}
                ><input
                  type="checkbox"
                  checked=${active}
                  disabled=${!allowed(d, next)}
                  aria-label=${"Include " + id(i)}
                  onChange=${() => setSelected(next)}
                />
                ${id(i)}</label
              >
              <span class="family" title=${d.labels[i]}>${d.groups[i]}</span>
              <span class="bar"
                ><i
                  style=${{
                    width: metrics.values[i] * 100 + "%",
                    background:
                      metrics.values[i] < threshold ? "#da7130" : "#148676",
                  }}
                ></i>
                <b>${fmt(metrics.values[i])}</b></span
              >
              <button
                disabled=${target === null}
                aria-label=${"Inspect " + id(i)}
                onClick=${() => setFocused([i, target])}
              >
                ${target === null ? "—" : id(target)}
              </button>
            </div>`;
          })}
        </div>
        <p>
          Required members · ${d.required.map(id).join(", ") || "none"}<br />
          Family caps ·
          ${Array.from(d.caps, ([k, v]) => k + " ≤ " + v).join(", ") || "none"}
        </p>
      </section>
      <${Matrix}
        d=${d}
        selected=${selected}
        focused=${focused}
        onFocus=${setFocused}
      />
    </div>
    <section class="tile moves">
      <div class="toolbar">
        <h2>One-for-one swaps</h2>
        <select
          aria-label="Rank swaps"
          value=${objective}
          onChange=${(e) => setObjective(e.target.value)}
        >
          <option value="floor">Rank by floor change</option>
          <option value="mean">Rank by mean change</option>
        </select>
      </div>
      <p>
        ${full
          ? "Top five feasible changes, including losses. Positive values improve the current score."
          : "Complete the panel to compare replacements."}
      </p>
      ${full &&
      !swaps.length &&
      html`<p>No one-for-one exchange satisfies the constraints.</p>`}
      ${swaps
        .slice(0, 5)
        .map(
          (s) =>
            html`<div class="swap">
              <b>${id(s.remove)} → ${id(s.add)}</b>
              <span>Floor ${change(s.floor)}</span
              ><span>Mean ${change(s.mean)}</span>
              <button onClick=${() => setSelected(s.next)}>Apply</button>
            </div>`,
        )}
    </section>
  </article>`;
}

function App({ example }) {
  const [file, setFile] = useState({
    study: example,
    name: "Synthetic example",
    revision: 0,
  });
  const [error, setError] = useState("");
  async function load(e) {
    const item = e.target.files[0];
    e.target.value = "";
    if (!item) return;
    try {
      if (item.size > 2e6) throw new Error("Choose a JSON file below 2 MB.");
      const study = loadStudy(JSON.parse(await item.text()));
      setFile((previous) => ({
        study,
        name: item.name,
        revision: previous.revision + 1,
      }));
      setError("");
    } catch (problem) {
      setError(problem.message);
    }
  }
  return html`<header>
      <div>
        <small>CHEMICAL LIBRARY / FINGERPRINT ANALYSIS</small>
        <h1>Panel coverage</h1>
      </div>
      <label class="upload"
        >Import matrix<input type="file" accept=".json" onChange=${load}
      /></label>
    </header>
    ${error && html`<p role="alert">${error}</p>`}
    <${Explore}
      key=${file.revision}
      study=${file.study}
      filename=${file.name}
    />
    <footer>
      Tanimoto similarity measures fingerprint overlap. It cannot establish
      biological activity. All imported data stays in this browser.
    </footer>`;
}

const root = document.querySelector("main");
try {
  const example = loadStudy(await (await fetch("./example.json")).json());
  root.replaceChildren();
  render(html`<${App} example=${example} />`, root);
} catch (error) {
  root.textContent = "Unable to load the example. " + error.message;
}
