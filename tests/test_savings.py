"""Tests for savings core logic."""

import pytest

import savings

@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    """Point the JSON store at a temp file so tests never touch real data."""
    monkeypatch.setattr(savings, "DATA_FILE", str(tmp_path / "savings.json"))
    return tmp_path

def test_add_list_delete_goal():
    r = savings.add_goal(**{'name': 'Test Goal', 'target': 10.5, 'deadline': '2026-11-27', 'category': 'Test Category'})
    assert r["id"] == 1
    assert len(savings.list_goals()) == 1
    deleted = savings.delete_goal(1)
    assert deleted["id"] == 1
    assert savings.list_goals() == []

def test_delete_missing_goal_raises():
    with pytest.raises(savings.SavingsError):
        savings.delete_goal(999)

def test_add_goal_blank_required_raises():
    with pytest.raises(savings.SavingsError):
        savings.add_goal(**{'name': '   ', 'target': 10.5, 'deadline': '2026-11-27', 'category': 'Test Category'})

def test_add_goal_negative_raises():
    with pytest.raises(savings.SavingsError):
        savings.add_goal(**{'name': 'Test Goal', 'target': -1, 'deadline': '2026-11-27', 'category': 'Test Category'})

def test_add_list_delete_deposit():
    savings.add_goal(**{'name': 'Test Goal', 'target': 10.5, 'deadline': '2026-11-27', 'category': 'Test Category'})
    r = savings.add_deposit(**{'goal_id': 1, 'amount': 10.5, 'date': '2026-11-27', 'note': 'Test Note'})
    assert r["id"] == 1
    assert len(savings.list_deposits()) == 1
    deleted = savings.delete_deposit(1)
    assert deleted["id"] == 1
    assert savings.list_deposits() == []

def test_delete_missing_deposit_raises():
    with pytest.raises(savings.SavingsError):
        savings.delete_deposit(999)

def test_add_deposit_negative_raises():
    with pytest.raises(savings.SavingsError):
        savings.add_deposit(**{'goal_id': -1, 'amount': 10.5, 'date': '2026-11-27', 'note': 'Test Note'})


def test_goal_progress_math():
    savings.add_goal(name="Bike", target=100000.0, deadline="2027-01-01", category="Transport")
    savings.add_deposit(goal_id=1, amount=25000.0, date="2026-11-27", note="")
    p = savings.goal_progress(savings.get_goal(1))
    assert p["saved"] == 25000.0 and p["percent"] == 25.0 and p["remaining"] == 75000.0


def test_deposit_unknown_goal_raises():
    with pytest.raises(savings.SavingsError):
        savings.add_deposit(goal_id=99, amount=100.0, date="2026-11-27", note="")
