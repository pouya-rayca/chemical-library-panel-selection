"""Versioned FreeSolv reader and structure-only study splits."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from urllib.request import urlopen

import numpy as np
from rdkit import Chem

from paneldiversity.model import prepare

REVISION = "134cd763f95d54d818fc0618095aa01cbe470fc3"
URL = f"https://raw.githubusercontent.com/MobleyLab/FreeSolv/{REVISION}/database.txt"
DIGEST = "2d13f095713bc39b85f85dd7b4e5483fbb12fc694bf253bb1d92a4c4d484f260"


@dataclass(frozen=True)
class Library:
    ids: tuple[str, ...]
    smiles: tuple[str, ...]
    experimental: np.ndarray
    calculated: np.ndarray

    def kernel(self):
        matrix, _ = prepare(
            {
                "smiles": self.smiles,
                "size": 1,
                "groups": ["all"] * len(self.ids),
            }
        )
        return matrix


def parse(raw: bytes) -> Library:
    """Parse only the measured endpoint and a published computational baseline."""
    ids, structures, observed, predicted = [], [], [], []
    for line_number, line in enumerate(raw.decode("utf8").splitlines(), start=1):
        if line.startswith("#") or not line.strip():
            continue
        fields = [x.strip() for x in line.split(";")]
        if len(fields) < 7 or not fields[0]:
            raise ValueError(f"Missing columns on line {line_number}")
        name, smi = fields[:2]
        molecule = Chem.MolFromSmiles(smi)
        if not molecule or len(Chem.GetMolFrags(molecule)) != 1:
            raise ValueError(f"Invalid record {name}")
        key = Chem.MolToSmiles(molecule, isomericSmiles=True)
        if name in ids or key in structures:
            raise ValueError(f"Duplicate identifier or structure {name}")
        ids.append(name)
        structures.append(key)
        observed.append(float(fields[3]))
        predicted.append(float(fields[5]))
    if not ids or not np.isfinite([observed, predicted]).all():
        raise ValueError("Empty or nonfinite endpoint table")
    return Library(
        tuple(ids), tuple(structures), np.asarray(observed), np.asarray(predicted)
    )


def read(path: Path | None) -> Library:
    if path is None:
        with urlopen(URL, timeout=30) as response:
            raw = response.read(2_000_000)
    else:
        raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Source differs from the pinned FreeSolv table")
    return parse(raw)


def partition(
    kernel: np.ndarray, folds: int, seed: int, threshold: float
) -> np.ndarray:
    """Assign similarity-connected components to approximately equal-sized folds.

    All compounds are known when defining the task. Selection inside a fold
    only sees the training submatrix. Threshold 1 keeps fingerprint aliases
    on the same side of each boundary.
    """
    if not 0 < threshold <= 1 or not 2 <= folds <= len(kernel):
        raise ValueError("Invalid cutoff or fold count")
    if kernel.shape != (len(kernel), len(kernel)) or not np.all(np.isfinite(kernel)):
        raise ValueError("Expected finite square matrix")
    if not np.allclose(kernel, kernel.T) or not np.allclose(kernel.diagonal(), 1):
        raise ValueError("Kernel must be symmetric with unit diagonal")
    free = np.ones(len(kernel), dtype=bool)
    components = []
    rng = np.random.default_rng(seed)
    for root in rng.permutation(len(kernel)):
        if not free[root]:
            continue
        free[root] = False
        group, pending = [], [root]
        while pending:
            vertex = pending.pop()
            group.append(vertex)
            neighbors = (kernel[vertex] >= threshold) & free
            pending.extend(np.flatnonzero(neighbors))
            free[neighbors] = False
        components.append(group)
    if len(components) < folds:
        raise ValueError("Too few independent components for requested folds")
    counts = np.zeros(folds, dtype=int)
    assignment = np.empty(len(kernel), dtype=int)
    for members in sorted(components, key=len, reverse=True):
        fold = counts.argmin()
        counts[fold] += len(members)
        assignment[members] = fold
    return assignment
