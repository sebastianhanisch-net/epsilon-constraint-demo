"""Gemeinsame Fixtures: die Mini-Instanz, an der jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from helpers import hand_instanz  # noqa: E402


@pytest.fixture
def mini():
    """Handbeispiel: 8 Sendungen (Ladevolumen 6 6 4 7 4 3 7 1), Erlös 9 5 3 1 1 2 2 2, Pünktlichkeit 5 6 2 8 1 9 3 7, Kapazität 19.
    Von Hand: 132 zulässige Teilmengen, Front (10, 30) (14, 29) (18, 27) (19, 22)."""
    return hand_instanz()
