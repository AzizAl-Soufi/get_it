"""Minimal getit-python application example."""

from get_it import GetIt, factory, lazy_singleton


@lazy_singleton
class Clock:
    def now(self) -> str:
        return "2026-01-01T00:00:00Z"


@factory
class Request:
    def __init__(self) -> None:
        self.request_id = id(self)


def main() -> None:
    clock = GetIt.get(Clock)
    request_a = GetIt.get(Request)
    request_b = GetIt.get(Request)
    print(clock.now())
    print(request_a.request_id != request_b.request_id)


if __name__ == "__main__":
    main()
