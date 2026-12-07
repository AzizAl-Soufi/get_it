"""Testing pattern: reset the global registry and install a fake service."""

from typing import Dict

from get_it import GetIt


class UserRepository:
    def get_user(self, user_id: int) -> Dict[str, object]:
        return {"id": user_id, "name": "real"}


class FakeUserRepository(UserRepository):
    def get_user(self, user_id: int) -> Dict[str, object]:
        return {"id": user_id, "name": "fake"}


def test_service_with_fake() -> None:
    GetIt.reset()
    try:
        fake = FakeUserRepository()
        GetIt.register_singleton(fake)
        assert GetIt.get(FakeUserRepository) is fake
    finally:
        GetIt.reset()
