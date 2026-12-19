import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { loadStudy, score, allowed, alternatives } from "../model.js";

const raw = JSON.parse(
  readFileSync(new URL("../example.json", import.meta.url)),
);
const data = loadStudy(raw);

test("Go minimax assignments agree with the browser", () => {
  const result = score(data, data.initial);
  assert.deepEqual(result.closest, raw.solver.representative);
  assert.deepEqual(result.values, raw.solver.best_similarity);
  assert.equal(result.floor, 0.375);
});

test("Python greedy selection gives the recorded weighted mean", () => {
  const s = score(data, data.greedy);
  assert.ok(Math.abs(s.mean - 0.6205248564072093) < 1e-12);
  assert.ok(s.floor < score(data, data.initial).floor);
});

test("every exchange respects the constraints and predicted gain", () => {
  const before = score(data, data.greedy);
  const choices = alternatives(data, data.greedy, "floor");
  assert.ok(choices.length);
  for (const swap of choices) {
    const after = score(data, swap.next);
    assert.ok(allowed(data, swap.next));
    assert.equal(after.floor - before.floor, swap.floor);
    assert.ok(Math.abs(after.mean - before.mean - swap.mean) < 1e-12);
  }
  assert.equal(alternatives(data, [], "mean").length, 0);
});

test("rejects invalid constraints, dimensions, and contradictory solver metadata", () => {
  for (const edit of [
    { required: [0, 1] },
    { groups: [] },
    { weights: [0] },
    { solver: { ...raw.solver, guaranteed_floor: 0.6 } },
    { solver: { ...raw.solver, upper_bound: 0.6 } },
    { limits: { phenyl: 0 } },
  ])
    assert.throws(() => loadStudy({ ...raw, ...edit }));
});

test("bare matrix assigns unit weights and handles zero coverage", () => {
  const d = loadStudy({
    similarity: [
      [1, 0],
      [0, 1],
    ],
    groups: ["a", "b"],
    size: 1,
  });
  assert.equal(score(d, d.initial).mean, 0.5);
  assert.deepEqual(score(d, []).closest, [null, null]);
});
