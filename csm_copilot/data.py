"""Load the synthetic book of business from ./data.

Kept deliberately simple (csv + json, no database) so anyone can open the
files and check what the agent saw.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from pathlib import Path

DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _read_csv(path: Path) -> list[dict]:
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k, v in r.items():
            if v == "":
                r[k] = None
            elif v.lstrip("-").isdigit():
                r[k] = int(v)
    return rows


@dataclass
class BookOfBusiness:
    accounts: list[dict]
    usage: list[dict]
    contacts: list[dict]
    tickets: list[dict]
    nps: list[dict]
    opportunities: list[dict]
    notes: list[dict]
    success_plans: dict
    meta: dict
    _by_id: dict = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        self._by_id = {a["account_id"]: a for a in self.accounts}

    @property
    def as_of(self) -> date:
        return date.fromisoformat(self.meta["as_of"])

    def resolve_account(self, ref: str) -> dict | None:
        """Find an account by id or (partial, case-insensitive) name."""
        ref = ref.strip()
        if ref.upper() in self._by_id:
            return self._by_id[ref.upper()]
        needle = ref.lower()
        matches = [a for a in self.accounts if needle in a["name"].lower()]
        if len(matches) == 1:
            return matches[0]
        exact = [a for a in matches if a["name"].lower() == needle]
        return exact[0] if exact else None

    def for_account(self, rows: list[dict], account_id: str) -> list[dict]:
        return [r for r in rows if r["account_id"] == account_id]


@lru_cache(maxsize=4)
def load_book(data_dir: str | None = None) -> BookOfBusiness:
    d = Path(data_dir) if data_dir else DEFAULT_DATA_DIR
    notes = [json.loads(line) for line in (d / "activity_notes.jsonl").read_text().splitlines() if line.strip()]
    return BookOfBusiness(
        accounts=_read_csv(d / "accounts.csv"),
        usage=_read_csv(d / "usage_monthly.csv"),
        contacts=_read_csv(d / "contacts.csv"),
        tickets=_read_csv(d / "support_tickets.csv"),
        nps=_read_csv(d / "nps_responses.csv"),
        opportunities=_read_csv(d / "opportunities.csv"),
        notes=notes,
        success_plans=json.loads((d / "success_plans.json").read_text()),
        meta=json.loads((d / "meta.json").read_text()),
    )
