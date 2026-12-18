"""Reproducible local benchmark for dependency resolution.

The numbers depend on the Python version, machine, and workload. They are
useful for comparing changes made on the same setup; they are not a general
performance claim.
"""

from __future__ import annotations

import os
import statistics
import sys
import timeit
from typing import Callable, List, Tuple

from get_it import Container, GetIt

NUMBER = int(os.getenv("BENCHMARK_NUMBER", "100_000"))
REPEAT = int(os.getenv("BENCHMARK_REPEAT", "5"))


class SingletonService:
    pass


class ScopedService:
    pass


class TransientService:
    pass


def benchmark(name: str, operation: Callable[[], object]) -> Tuple[str, List[float]]:
    samples = timeit.repeat(operation, number=NUMBER, repeat=REPEAT)
    return name, samples


# Legacy process-global registry.
GetIt.reset()
GetIt.register_singleton(SingletonService())
GetIt.register_factory(TransientService, TransientService)

# Application-owned container.
container = Container()
container.register_singleton(SingletonService(), owned=False)
container.register_scoped(ScopedService, ScopedService, owned=False)
container.register_transient(TransientService, TransientService, owned=False)

with container.scope("benchmark"):
    cases = [
        ("GetIt.get singleton", lambda: GetIt.get(SingletonService)),
        ("GetIt.get factory", lambda: GetIt.get(TransientService)),
        ("Container.get singleton", lambda: container.get(SingletonService)),
        ("Container.get scoped", lambda: container.get(ScopedService)),
        ("Container.get transient", lambda: container.get(TransientService)),
    ]

    results = [benchmark(name, operation) for name, operation in cases]

print(sys.version)
print(f"number={NUMBER} repeat={REPEAT}")
print("name\tmedian_seconds_per_batch\tmedian_nanoseconds_per_call")
for name, samples in results:
    median_seconds = statistics.median(samples)
    median_ns = median_seconds * 1_000_000_000 / NUMBER
    print(f"{name}\t{median_seconds:.6f}\t{median_ns:.2f}")
