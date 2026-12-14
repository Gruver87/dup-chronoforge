"""Vacuity ledger — green with false antecedent is not coverage."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class VacuityRecord:
    name: str
    antecedent_true: int = 0
    checked: int = 0
    vacated: bool = False

    def note_check(self, antecedent: bool) -> None:
        self.checked += 1
        if antecedent:
            self.antecedent_true += 1

    def finalize(self) -> None:
        self.vacated = self.checked > 0 and self.antecedent_true == 0


@dataclass
class VacuityLedger:
    records: dict[str, VacuityRecord] = field(default_factory=dict)

    def ensure(self, name: str) -> VacuityRecord:
        if name not in self.records:
            self.records[name] = VacuityRecord(name=name)
        return self.records[name]

    def note(self, name: str, antecedent: bool) -> None:
        self.ensure(name).note_check(antecedent)

    def finalize(self) -> dict[str, Any]:
        for r in self.records.values():
            r.finalize()
        vacuous = [r.name for r in self.records.values() if r.vacated]
        return {
            "schema": "dup.chronoforge.vacuity/1",
            "records": {
                n: {
                    "checked": r.checked,
                    "antecedent_true": r.antecedent_true,
                    "vacuous": r.vacated,
                }
                for n, r in self.records.items()
            },
            "vacuous_names": vacuous,
            "any_vacuous": bool(vacuous),
            "ready": False,
            "honesty": "Vacuous green ≠ coverage. Not PASS.",
        }


def track_invariant(
    ledger: VacuityLedger,
    name: str,
    antecedent: bool,
    consequent: Callable[[], bool],
) -> bool:
    """Evaluate consequent only when antecedent is true; always record vacuity stats."""
    ledger.note(name, antecedent)
    if not antecedent:
        return True
    return bool(consequent())
