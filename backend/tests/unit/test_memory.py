"""Unit tests for per-user memory isolation and reset (FR-016, FR-016a)."""

from agent.memory import MemoryStore


def test_one_thread_per_user_is_stable():
    store = MemoryStore()
    t1 = store.thread_id("u1")
    t2 = store.thread_id("u1")
    assert t1 == t2


def test_users_are_isolated():
    store = MemoryStore()
    store.set_commitment("u1", "Decline one recurring meeting")
    assert store.get_commitment("u1") is not None
    assert store.get_commitment("u2") is None
    assert store.thread_id("u1") != store.thread_id("u2")


def test_reset_wipes_only_that_user():
    store = MemoryStore()
    store.set_commitment("u1", "commit A")
    store.set_commitment("u2", "commit B")
    store.reset("u1")
    assert store.get_commitment("u1") is None
    assert store.get_commitment("u2") is not None


def test_standing_commitment_roundtrip():
    store = MemoryStore()
    commitment = store.set_commitment("u1", "Block two focus slots")
    assert store.get_commitment("u1").text == "Block two focus slots"
    assert commitment.status == "open"
