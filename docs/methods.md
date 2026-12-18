# Selecting a representative molecular panel with family limits

How much of a chemical library can a small reference panel represent? Each library member contributes its importance weight times its highest Tanimoto similarity to a selected molecule. Greedy selection maximizes marginal gain under group caps. A priority queue reuses previous gains as upper bounds because the objective has diminishing returns.

## Mathematical model

$$
F(S)=\frac{\sum_i w_i\max_{j\in S} K_{ij}}{\sum_i w_i}
$$

Suppose an unselected compound currently has similarity 0.6 to its best representative. A new candidate with similarity 0.8 earns 0.2 times that compound’s weight. If another member raises the incumbent to 0.9 first, the same candidate earns zero. Its old gain remains a valid upper bound.

## Input contract

Use unique connected SMILES. Supply a group label per row, upper limits keyed by group and a panel size. Optional required indices are zero-based. Positive weights default to one. The objective is divided by total weight, so complete self-coverage scores one. Ties favor the earliest index.

Read the [complete JSON fixture](../examples/input.json) alongside the [input handling code](../paneldiversity/model.py). Keep the fixture order when comparing the saved output. If a data transformation changes units, document the conversion before fitting or replaying the model.

## Why this validation design

Enumerate combinations after fixing the mandatory members. Skip the search explicitly when the unconstrained count exceeds 50,000. A reported gap of zero certifies optimality only for the supplied finite instance.

Inspect the assignment vector and minimum similarity alongside the mean. Mandatory members consume capacity before the first greedy step. An upper cap alone does not ensure a family appears in the result. A required member can enforce representation for a specific family.

## Cost and failure modes

The similarity matrix grows quadratically. The exact comparison considers combinations after fixing the mandatory members and stops before enumeration if the search exceeds its budget. A skipped search leaves the optimality gap unknown.

Coverage depends on radius-two, 2048-bit Morgan fingerprints. The quadratic similarity matrix is designed for modest libraries. Coverage alone measures neither experimental activity nor safety. The example uses synthetic data. Its results are a check on the implementation and carry no empirical performance claim.

[Study protocol](experiment.md) · [Cross-language verification](verification.md)
