"""
COMPREHENSIVE EXAMPLES AND USAGE PATTERNS

This module demonstrates staff-level usage patterns for the GetIt
dependency injection framework.

## BASIC PATTERNS

Pattern 1: Declarative Registration with Lazy Singletons

    from get_it import GetIt, lazy_singleton

    @lazy_singleton
    class DatabaseService:
        def __init__(self):
            self.connected = False
            print("DatabaseService initialized")

        def connect(self):
            self.connected = True
            return "Connected to database"

    @lazy_singleton
    class UserRepository:
        def __init__(self):
            self.db = GetIt().DatabaseService

        def get_user(self, user_id: int):
            return {"id": user_id, "name": "John", "db_connected": self.db.connected}

    # Usage
    def main():
        # Lazy initialization - DatabaseService and UserRepository
        # are NOT instantiated yet
        repo = GetIt().get(UserRepository)
        
        # First access triggers initialization of both services
        user = repo.get_user(1)
        print(user)

## ADVANCED PATTERNS

Pattern 2: Manual Registration with Testing

    import pytest
    from get_it import GetIt

    class AuthService:
        def verify_token(self, token: str) -> bool:
            # Complex verification logic
            return len(token) > 10

    class UserService:
        def __init__(self):
            self.auth = GetIt().get(AuthService)

        def authenticate(self, token: str):
            if self.auth.verify_token(token):
                return {"authenticated": True}
            return {"authenticated": False}

    @pytest.fixture
    def cleanup_di():
        """Ensure clean DI state for each test."""
        GetIt.reset()
        yield
        GetIt.reset()

    @pytest.fixture
    def auth_mock(cleanup_di):
        """Provide a mock AuthService."""
        mock = type('MockAuth', (), {'verify_token': lambda self, t: True})()
        GetIt.register_singleton(mock)
        return mock

    def test_user_authentication_success(auth_mock):
        user_service = UserService()
        result = user_service.authenticate("valid_token_here")
        assert result["authenticated"] is True

    def test_user_authentication_failure(cleanup_di):
        auth_service = AuthService()
        GetIt.register_singleton(auth_service)
        
        user_service = UserService()
        result = user_service.authenticate("short")
        assert result["authenticated"] is False


Pattern 3: Factory Registration for Stateless Handlers

    from get_it import GetIt, factory
    from dataclasses import dataclass
    from typing import Optional

    @factory
    class RequestContext:
        """Each HTTP request gets a fresh RequestContext."""
        def __init__(self):
            self.user_id: Optional[int] = None
            self.request_data: dict = {}
            self.response_headers: dict = {}

    @lazy_singleton
    class RequestProcessor:
        """Stateful processor shared across requests."""
        def process(self):
            # Each access gets a fresh context
            ctx1 = GetIt().get(RequestContext)
            ctx2 = GetIt().get(RequestContext)
            
            # Verify they are different instances
            assert ctx1 is not ctx2
            
            ctx1.user_id = 123
            ctx2.user_id = 456
            
            return [ctx1, ctx2]

    # In application code
    def handle_http_request(request_data):
        processor = GetIt().get(RequestProcessor)
        contexts = processor.process()
        # Each context is fresh with no cross-request contamination
        return contexts


Pattern 4: Error Handling and Debugging

    from get_it import GetIt, DependencyNotRegisteredError, InvalidDependencyTypeError

    class Logger:
        def log(self, msg: str):
            print(f"[LOG] {msg}")

    # Incorrect registration detection
    try:
        # This will raise InvalidDependencyTypeError
        GetIt.register_lazy_singleton("NotAType", lambda: Logger())
    except InvalidDependencyTypeError as e:
        print(f"Configuration error caught: {e}")

    # Missing dependency detection
    try:
        missing = GetIt().get(Logger)
    except DependencyNotRegisteredError as e:
        print(f"Dependency not registered: {e}")
        print(f"Available types: {GetIt._get_registry_snapshot()}")

    # Correct registration
    GetIt.register_singleton(Logger())
    logger = GetIt().get(Logger)
    logger.log("Success")


Pattern 5: Dependency Chain Resolution

    from get_it import GetIt, lazy_singleton

    @lazy_singleton
    class DatabaseConnection:
        def __init__(self):
            print("Connecting to database...")
            self.connected = True

    @lazy_singleton
    class UserRepository:
        def __init__(self):
            print("Initializing UserRepository")
            self.db = GetIt().get(DatabaseConnection)

    @lazy_singleton
    class UserService:
        def __init__(self):
            print("Initializing UserService")
            self.repo = GetIt().get(UserRepository)

    @lazy_singleton
    class AuthController:
        def __init__(self):
            print("Initializing AuthController")
            self.user_service = GetIt().get(UserService)

        def login(self, username: str):
            # Full chain initialized on first access
            return f"User {username} logged in"

    # Initialization chain is lazy and triggered on first access
    controller = GetIt().get(AuthController)
    print(controller.login("alice"))
    
    # Output:
    # Connecting to database...
    # Initializing UserRepository
    # Initializing UserService
    # Initializing AuthController
    # User alice logged in


Pattern 6: Conditional Registration Based on Environment

    import os
    from get_it import GetIt, lazy_singleton

    class DatabaseService:
        def __init__(self, config_path: str):
            self.config_path = config_path
            print(f"Connecting to {config_path}")

    def setup_di_for_environment():
        env = os.getenv("ENV", "development")
        
        if env == "production":
            db_config = "/etc/app/db_prod.conf"
        elif env == "staging":
            db_config = "/etc/app/db_staging.conf"
        else:
            db_config = "db_dev.conf"

        # Register based on environment
        GetIt.register_lazy_singleton(
            DatabaseService,
            lambda: DatabaseService(db_config)
        )

    # Call during application startup
    setup_di_for_environment()
    db = GetIt().get(DatabaseService)


Pattern 7: Performance-Critical Path Optimization

    from get_it import GetIt, lazy_singleton
    from typing import Type, TypeVar

    T = TypeVar('T')

    # Cache resolved types in hot paths
    @lazy_singleton
    class HighFrequencyService:
        pass

    def performance_critical_function():
        # Anti-pattern: creates overhead in tight loop
        for i in range(1000):
            service = GetIt().get(HighFrequencyService)  # O(1) but has overhead

        # Better: resolve once, reuse
        service = GetIt().get(HighFrequencyService)
        for i in range(1000):
            _ = service.some_method()  # Direct method call


Pattern 8: Decorators with and without Parameters

    from get_it import lazy_singleton

    # Implicit decorator (no parameters)
    @lazy_singleton
    class Service1:
        pass

    # Explicit decorator (with parameters)
    @lazy_singleton()
    class Service2:
        pass

    # Both patterns work identically
    s1 = GetIt().get(Service1)
    s2 = GetIt().get(Service2)


Pattern 9: Type Checking with TYPE_CHECKING

    from __future__ import annotations
    from typing import TYPE_CHECKING
    from get_it import GetIt, lazy_singleton

    if TYPE_CHECKING:
        # IDE sees these for autocomplete
        class _GetItServices:
            DatabaseService: DatabaseService
            UserRepository: UserRepository
            Logger: Logger

        # Type safe access
        _services: _GetItServices = GetIt()  # type: ignore

    @lazy_singleton
    class DatabaseService:
        pass

    @lazy_singleton
    class UserRepository:
        pass

    @lazy_singleton
    class Logger:
        pass

    # At runtime, this uses __getattr__ magic
    def main():
        db: DatabaseService = GetIt().DatabaseService  # type: ignore
        repo: UserRepository = GetIt().UserRepository  # type: ignore
        logger: Logger = GetIt().Logger  # type: ignore


## TESTING PATTERNS

Test Pattern 1: Fixture-Based Isolation

    import pytest
    from get_it import GetIt

    @pytest.fixture
    def di_container():
        """Fresh GetIt instance for each test."""
        GetIt.reset()
        yield GetIt()
        GetIt.reset()

    @pytest.fixture
    def mocked_services(di_container):
        """Register mocks for testing."""
        class MockDB:
            def query(self, sql):
                return [{"id": 1, "name": "Test"}]

        di_container.register_singleton(MockDB())
        return di_container

    def test_with_mocked_services(mocked_services):
        db = mocked_services.get(MockDB)
        results = db.query("SELECT * FROM users")
        assert len(results) == 1


Test Pattern 2: Parametrized Testing

    import pytest
    from get_it import GetIt

    @pytest.mark.parametrize("lifecycle,expected_same", [
        ("singleton", True),
        ("factory", False),
    ])
    def test_lifecycle_behavior(lifecycle, expected_same):
        GetIt.reset()

        class TestService:
            pass

        if lifecycle == "singleton":
            GetIt.register_lazy_singleton(TestService, lambda: TestService())
        else:
            GetIt.register_factory(TestService, lambda: TestService())

        instance1 = GetIt().get(TestService)
        instance2 = GetIt().get(TestService)

        if expected_same:
            assert instance1 is instance2
        else:
            assert instance1 is not instance2


Test Pattern 3: Dependency Verification

    import pytest
    from get_it import GetIt

    def test_dependency_registration_verification():
        GetIt.reset()

        class Service1:
            pass

        class Service2:
            pass

        GetIt.register_singleton(Service1())
        GetIt.register_lazy_singleton(Service2, lambda: Service2())

        registry = GetIt._get_registry_snapshot()
        
        assert "Service1" in registry["singletons"]
        assert "Service2" in registry["lazy_singletons"]
        assert len(registry["factories"]) == 0


## ANTI-PATTERNS TO AVOID

Anti-Pattern 1: Circular Dependencies

    # DO NOT DO THIS
    @lazy_singleton
    class ServiceA:
        def __init__(self):
            self.b = GetIt().get(ServiceB)

    @lazy_singleton
    class ServiceB:
        def __init__(self):
            self.a = GetIt().get(ServiceA)  # Circular!

    # FIX: Inject ServiceB into ServiceA's method, not constructor
    @lazy_singleton
    class ServiceA:
        def process(self):
            b = GetIt().get(ServiceB)
            return b.do_something()

    @lazy_singleton
    class ServiceB:
        def do_something(self):
            return "done"


Anti-Pattern 2: Registration in Hot Paths

    # DO NOT DO THIS
    def handle_request():
        # Registration happens on every request!
        service = Service()
        GetIt.register_singleton(service)  # WRONG
        return service.process()

    # FIX: Register once during setup
    if __name__ == "__main__":
        GetIt.register_singleton(Service())
        
        app = create_app()
        app.run()


Anti-Pattern 3: Blocking Operations in Singletons

    # DO NOT DO THIS
    from time import sleep

    @singleton  # Instantiates at import time
    class SlowDatabase:
        def __init__(self):
            sleep(5)  # Blocks server startup!
            self.connected = True

    # FIX: Use lazy_singleton for expensive initialization
    @lazy_singleton  # Instantiates on first access
    class SlowDatabase:
        def __init__(self):
            sleep(5)  # Only blocks first request, not startup
            self.connected = True
"""
