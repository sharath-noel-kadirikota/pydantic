"""Tests for concurrent schema building, mostly relevant on free-threaded Python builds."""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from typing_extensions import TypedDict

from pydantic import TypeAdapter

NUM_THREADS = 8
NUM_ROUNDS = 10
NUM_EXTRA_ATTRIBUTES = 50


def _make_typed_dict() -> type:
    class Record(TypedDict):
        value: int

    for index in range(NUM_EXTRA_ATTRIBUTES):
        setattr(Record, f'metadata_{index}', index)

    # Resolve the (lazily evaluated) annotations up front so every thread sees the same class state.
    Record.__annotations__
    return Record


@pytest.mark.thread_unsafe(reason='Spawns its own threads')
def test_concurrent_type_adapter_construction_typed_dict() -> None:
    for _ in range(NUM_ROUNDS):
        record = _make_typed_dict()
        barrier = threading.Barrier(NUM_THREADS)

        def build(_: int) -> dict:
            barrier.wait()
            return TypeAdapter(record).validate_python({'value': '42'})

        with ThreadPoolExecutor(max_workers=NUM_THREADS) as executor:
            results = list(executor.map(build, range(NUM_THREADS)))

        assert results == [{'value': 42}] * NUM_THREADS
