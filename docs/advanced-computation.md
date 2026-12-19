# Protecting the worst represented library member

The primary optimizer rewards high average similarity. A small or lightly weighted chemical family can receive little coverage even when that average looks attractive. The [Go solver](../science/main.go) asks for the largest similarity floor that every library member can reach through at least one selected representative.

```sh
python -m pip install -e .
python science/export.py < examples/input.json > /tmp/panel-matrix.json
go run ./science -nodes 2000000 < /tmp/panel-matrix.json
go test ./science
```

The [exporter](../science/export.py) uses the existing RDKit pipeline. It passes the similarity matrix, mandatory members, family caps and requested panel size. The minimax objective gives equal protection to every member, so demand weights are intentionally absent in the Go input.

## From similarity to a feasibility question

$$
\max_{|S|=k}\;\min_i\;\max_{j\in S} K_{ij}.
$$

For a fixed threshold, a candidate covers exactly the members with similarity at least that threshold. Every attainable optimum is an entry of the finite matrix. The solver therefore searches sorted distinct values, increasing the trial floor after a feasible panel and lowering it after an exhaustive failure.

```mermaid
flowchart TD
    A[Sorted distinct similarities] --> B[Trial threshold]
    B --> C[Apply required members and family caps]
    C --> D[Choose uncovered row with fewest candidates]
    D --> E[Branch by decreasing uncovered gain]
    E --> F{All rows covered?}
    F -->|Yes| G[Complete panel to requested size]
    F -->|No| H[Prune impossible branches]
    H --> D
    G --> I[Update feasible lower bound]
```

Each candidate neighborhood occupies one 64-bit mask. At a search node, any uncovered row with no eligible neighbor rules out the branch. Another bound multiplies the largest available gain by the number of open slots. If that cannot cover the remaining rows, the branch also fails.

When every row is already covered, the selected set can be completed greedily. The only remaining restrictions are disjoint family caps. Adding a center can never reduce the floor. This argument would need revision for overlapping quotas, monetary costs or pairwise exclusions.

## Reading a bounded search

The included example chooses indices 0, 3, 6 and 9 with a certified minimum similarity of 0.375. Other panels may tie. The representative array assigns every demand row to one selected center, breaking ties in ascending index order.

A single node budget is shared across all thresholds. On exhaustion the solver retains its best feasible panel and reports the largest threshold still possible. The certificate is true only when the attained floor reaches that bound. The [tests](../science/main_test.go) compare 200 random constrained instances with exhaustive enumeration and check that early termination brackets the optimum.

This is an exact reference search for up to 64 connected, preprocessed library entries. It can still take exponential time. The binary fingerprints and family definitions determine what coverage means. A floor alone supplies no evidence about biological activity.
