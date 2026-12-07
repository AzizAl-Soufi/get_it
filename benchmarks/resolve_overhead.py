"""Small reproducible smoke benchmark; not a performance claim."""

import statistics
import sys
import timeit

from get_it import GetIt


class Service:
    pass


GetIt.reset()
GetIt.register_singleton(Service())
samples = timeit.repeat("GetIt.get(Service)", globals=globals(), number=100_000, repeat=5)
print(sys.version)
print(f"samples_seconds={samples}")
print(f"median_seconds_per_100k={statistics.median(samples):.6f}")
