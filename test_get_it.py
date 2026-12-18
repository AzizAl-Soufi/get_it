"""Tests for the GetIt registry.

The suite covers registration, resolution, lifecycle behavior, errors,
concurrency, and integration patterns.
"""

import asyncio
import threading
import time
from typing import List

import pytest

from get_it import (
    DependencyNotRegisteredError,
    GetIt,
    InvalidDependencyTypeError,
    factory,
    lazy_singleton,
    singleton,
)

# Test Fixtures


@pytest.fixture
def clean_di():
    """Ensure clean GetIt state before and after each test."""
    GetIt.reset()
    yield GetIt()
    GetIt.reset()


@pytest.fixture
def sample_services():
    """Define sample service classes for testing."""

    class Config:
        """Immutable configuration service."""

        def __init__(self, env: str = "test"):
            self.env = env

    class Logger:
        """Simple logging service."""

        def __init__(self):
            self.messages: List[str] = []

        def log(self, msg: str):
            self.messages.append(msg)

    class Database:
        """Database service that requires initialization."""

        def __init__(self):
            self._initialized = False

        def connect(self):
            self._initialized = True

        @property
        def is_connected(self):
            return self._initialized

    class Repository:
        """Repository that depends on other services."""

        def __init__(self):
            self.logger = GetIt().get(Logger)
            self.db = GetIt().get(Database)
            self.logger.log("Repository initialized")

    class Service:
        """Service that depends on repository."""

        def __init__(self):
            self.repo = GetIt().get(Repository)

    return {
        "Config": Config,
        "Logger": Logger,
        "Database": Database,
        "Repository": Repository,
        "Service": Service,
    }


# Core Functionality Tests


class TestSingletonRegistration:
    """Test eager singleton registration and resolution."""

    def test_singleton_registration_and_retrieval(self, clean_di, sample_services):
        """Eager singleton should be immediately instantiated and cached."""
        Logger = sample_services["Logger"]
        logger = Logger()
        GetIt.register_singleton(logger)

        # Retrieve the same instance
        retrieved = GetIt().get(Logger)
        assert retrieved is logger

    def test_singleton_same_instance_on_multiple_calls(self, clean_di, sample_services):
        """Multiple calls should return the exact same instance."""
        Logger = sample_services["Logger"]
        logger = Logger()
        GetIt.register_singleton(logger)

        instance1 = GetIt().get(Logger)
        instance2 = GetIt().get(Logger)
        instance3 = GetIt().get(Logger)

        assert instance1 is instance2 is instance3

    def test_singleton_overwrite_warning(self, clean_di, sample_services):
        """Registering the same type twice should log a warning."""
        Logger = sample_services["Logger"]
        logger1 = Logger()
        logger2 = Logger()

        GetIt.register_singleton(logger1)
        # Second registration should succeed with warning
        GetIt.register_singleton(logger2)

        # Should return the second instance
        retrieved = GetIt().get(Logger)
        assert retrieved is logger2

    def test_singleton_decorator(self, clean_di, sample_services):
        """@singleton decorator should work correctly."""

        @singleton
        class SingletonService:
            pass

        instance1 = GetIt().get(SingletonService)
        instance2 = GetIt().get(SingletonService)

        assert instance1 is instance2

    def test_singleton_decorator_with_initialization(self, clean_di):
        """@singleton should capture the instantiated object."""
        initialization_count = [0]

        @singleton
        class CountedService:
            def __init__(self):
                initialization_count[0] += 1

        # Instantiation happens at decoration time
        assert initialization_count[0] == 1

        # Subsequent accesses reuse the same instance
        instance1 = GetIt().get(CountedService)
        instance2 = GetIt().get(CountedService)

        assert initialization_count[0] == 1  # No additional instantiation
        assert instance1 is instance2


class TestLazySingletonRegistration:
    """Test lazy singleton registration with deferred initialization."""

    def test_lazy_singleton_deferred_initialization(self, clean_di, sample_services):
        """Lazy singleton should not instantiate until first access."""
        Logger = sample_services["Logger"]
        initialization_count = [0]

        def create_logger():
            initialization_count[0] += 1
            return Logger()

        GetIt.register_lazy_singleton(Logger, create_logger)

        # Registration should not trigger initialization
        assert initialization_count[0] == 0

        # First access should trigger initialization
        logger1 = GetIt().get(Logger)
        assert initialization_count[0] == 1

        # Subsequent accesses should reuse cached instance
        logger2 = GetIt().get(Logger)
        assert initialization_count[0] == 1  # No additional instantiation
        assert logger1 is logger2

    def test_lazy_singleton_decorator(self, clean_di):
        """@lazy_singleton decorator should defer initialization."""
        initialization_count = [0]

        @lazy_singleton
        class LazyService:
            def __init__(self):
                initialization_count[0] += 1

        # Decoration should not instantiate
        assert initialization_count[0] == 0

        # First access instantiates
        GetIt().get(LazyService)
        assert initialization_count[0] == 1

    def test_lazy_singleton_decorator_with_parameters(self, clean_di):
        """@lazy_singleton() with parameters should work."""
        initialization_count = [0]

        @lazy_singleton()
        class LazyService:
            def __init__(self):
                initialization_count[0] += 1

        assert initialization_count[0] == 0
        GetIt().get(LazyService)
        assert initialization_count[0] == 1


class TestFactoryRegistration:
    """Test factory registration producing fresh instances."""

    def test_factory_creates_new_instance_each_call(self, clean_di, sample_services):
        """Factory should create a new instance on each access."""
        Logger = sample_services["Logger"]

        GetIt.register_factory(Logger, lambda: Logger())

        instance1 = GetIt().get(Logger)
        instance2 = GetIt().get(Logger)
        instance3 = GetIt().get(Logger)

        assert instance1 is not instance2
        assert instance2 is not instance3
        assert instance1 is not instance3

    def test_factory_decorator(self, clean_di):
        """@factory decorator should create new instances."""

        @factory
        class FactoryService:
            pass

        instance1 = GetIt().get(FactoryService)
        instance2 = GetIt().get(FactoryService)

        assert instance1 is not instance2

    def test_factory_with_state_isolation(self, clean_di):
        """Each factory instance should have isolated state."""

        @factory
        class RequestContext:
            def __init__(self):
                self.data = {}

        ctx1 = GetIt().get(RequestContext)
        ctx2 = GetIt().get(RequestContext)

        ctx1.data["user"] = "alice"
        ctx2.data["user"] = "bob"

        assert ctx1.data["user"] == "alice"
        assert ctx2.data["user"] == "bob"


class TestDependencyResolution:
    """Test dependency resolution and injection patterns."""

    def test_dependency_chain_resolution(self, clean_di, sample_services):
        """Complex dependency chains should resolve correctly."""
        Logger = sample_services["Logger"]
        Database = sample_services["Database"]
        Repository = sample_services["Repository"]
        Service = sample_services["Service"]

        logger = Logger()
        db = Database()
        db.connect()

        GetIt.register_singleton(logger)
        GetIt.register_singleton(db)
        GetIt.register_lazy_singleton(Repository, lambda: Repository())
        GetIt.register_lazy_singleton(Service, lambda: Service())

        # Resolve the service, which should pull in full dependency chain
        service = GetIt().get(Service)

        assert service.repo is not None
        assert service.repo.db is db
        assert service.repo.logger is logger
        assert len(logger.messages) > 0

    def test_dot_notation_resolution(self, clean_di, sample_services):
        """Dot-notation should resolve by class name."""
        Logger = sample_services["Logger"]
        logger = Logger()
        GetIt.register_singleton(logger)

        # Access via dot notation
        retrieved = GetIt().Logger
        assert retrieved is logger

    def test_dot_notation_case_sensitive(self, clean_di, sample_services):
        """Dot-notation resolution should be case-sensitive."""
        Logger = sample_services["Logger"]
        logger = Logger()
        GetIt.register_singleton(logger)

        # Correct case works
        retrieved = GetIt().Logger
        assert retrieved is logger

        # Incorrect case fails
        with pytest.raises(AttributeError, match="No registered type named 'logger'"):
            GetIt().logger


class TestErrorHandling:
    """Test error detection and reporting."""

    def test_dependency_not_registered_error(self, clean_di, sample_services):
        """Resolving unregistered type should raise specific error."""
        Logger = sample_services["Logger"]

        with pytest.raises(
            DependencyNotRegisteredError, match="is not registered"
        ):
            GetIt().get(Logger)

    def test_invalid_type_registration_error(self, clean_di):
        """Registering non-type should raise error."""
        with pytest.raises(InvalidDependencyTypeError):
            GetIt.register_lazy_singleton("not_a_type", lambda: None)  # type: ignore

    def test_invalid_factory_error(self, clean_di, sample_services):
        """Non-callable factory should raise error."""
        Logger = sample_services["Logger"]

        with pytest.raises(InvalidDependencyTypeError):
            GetIt.register_lazy_singleton(Logger, "not_callable")  # type: ignore

    def test_invalid_singleton_instance_error(self, clean_di):
        """Registering None as singleton should raise error."""
        with pytest.raises(InvalidDependencyTypeError):
            GetIt.register_singleton(None)  # type: ignore

    def test_error_message_includes_available_types(self, clean_di, sample_services):
        """Error messages should list available types for debugging."""
        Logger = sample_services["Logger"]
        logger = Logger()
        GetIt.register_singleton(logger)

        Config = sample_services["Config"]

        try:
            GetIt().get(Config)
            assert False, "Should have raised"
        except DependencyNotRegisteredError as e:
            assert "Logger" in str(e)


class TestThreadSafety:
    """Test thread-safety guarantees."""

    def test_concurrent_lazy_singleton_initialization(self, clean_di):
        """Multiple threads accessing lazy singleton should instantiate once."""
        initialization_count = [0]
        lock = threading.Lock()

        class TestService:
            def __init__(self):
                with lock:
                    initialization_count[0] += 1
                time.sleep(0.01)  # Simulate initialization work

        GetIt.register_lazy_singleton(TestService, lambda: TestService())

        results = []

        def worker():
            instance = GetIt().get(TestService)
            results.append(instance)

        threads = [threading.Thread(target=worker) for _ in range(10)]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        # All threads that succeeded should get the same instance
        assert all(result is results[0] for result in results)

        # Service should be initialized exactly once despite concurrent access
        assert initialization_count[0] == 1

    def test_concurrent_factory_isolation(self, clean_di):
        """Factory should create isolated instances for concurrent threads."""

        class TestService:
            def __init__(self):
                self.thread_id = threading.current_thread().ident

        GetIt.register_factory(TestService, lambda: TestService())

        results = []

        def worker():
            instance = GetIt().get(TestService)
            results.append(instance)

        threads = [threading.Thread(target=worker) for _ in range(10)]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        # Each thread should have gotten a different instance
        assert len(results) == 10
        assert len(set(id(r) for r in results)) == 10

        # Each instance should have captured its thread ID
        thread_ids = set(r.thread_id for r in results)
        assert len(thread_ids) >= len(set(t.ident for t in threads))

    def test_concurrent_registration_safety(self, clean_di):
        """Concurrent registrations should not cause race conditions."""

        class Service:
            def __init__(self, value: int):
                self.value = value

        def register_service(value: int):
            service = Service(value)
            GetIt.register_singleton(service)

        threads = [
            threading.Thread(target=register_service, args=(i,)) for i in range(5)
        ]

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        # Should have one service registered without errors
        retrieved = GetIt().get(Service)
        assert isinstance(retrieved, Service)


class TestReset:
    """Test container reset functionality."""

    def test_reset_clears_all_dependencies(self, sample_services):
        """Reset should clear all registered dependencies."""
        Logger = sample_services["Logger"]
        logger = Logger()

        GetIt.register_singleton(logger)
        assert GetIt().get(Logger) is logger

        GetIt.reset()

        with pytest.raises(DependencyNotRegisteredError):
            GetIt().get(Logger)

    def test_reset_enables_re_registration(self, sample_services):
        """After reset, dependencies can be re-registered."""
        Logger = sample_services["Logger"]
        logger1 = Logger()
        logger2 = Logger()

        GetIt.register_singleton(logger1)
        assert GetIt().get(Logger) is logger1

        GetIt.reset()

        GetIt.register_singleton(logger2)
        assert GetIt().get(Logger) is logger2


class TestRegistrySnapshot:
    """Test registry introspection for debugging."""

    def test_registry_snapshot_structure(self, clean_di, sample_services):
        """Registry snapshot should show correct structure."""
        Logger = sample_services["Logger"]
        Database = sample_services["Database"]
        Config = sample_services["Config"]

        GetIt.register_singleton(Logger())
        GetIt.register_lazy_singleton(Database, lambda: Database())
        GetIt.register_factory(Config, lambda: Config())

        snapshot = GetIt._get_registry_snapshot()

        assert "Logger" in snapshot["singletons"]
        assert "Database" in snapshot["lazy_singletons"]
        assert "Config" in snapshot["factories"]


class TestAliases:
    """Test decorator name aliases."""

    def test_singleton_aliases(self, clean_di):
        """Singleton aliases should work."""
        from get_it import Singleton

        @Singleton
        class Service:
            pass

        instance = GetIt().get(Service)
        assert isinstance(instance, Service)

    def test_lazy_singleton_aliases(self, clean_di):
        """LazySingleton aliases should work."""
        from get_it import LazySingleton

        initialization_count = [0]

        @LazySingleton
        class Service:
            def __init__(self):
                initialization_count[0] += 1

        assert initialization_count[0] == 0
        GetIt().get(Service)
        assert initialization_count[0] == 1

    def test_factory_aliases(self, clean_di):
        """Factory aliases should work."""
        from get_it import Factory

        @Factory
        class Service:
            pass

        instance1 = GetIt().get(Service)
        instance2 = GetIt().get(Service)
        assert instance1 is not instance2


class TestIntegration:
    """Integration tests with realistic scenarios."""

    def test_web_framework_integration_pattern(self, clean_di):
        """Realistic web framework DI setup."""

        @lazy_singleton
        class Database:
            def __init__(self):
                self.connected = True

        @lazy_singleton
        class UserRepository:
            def __init__(self):
                self.db = GetIt().get(Database)

            def get_user(self, user_id: int):
                return {"id": user_id, "name": f"User {user_id}"}

        @factory
        class RequestContext:
            def __init__(self):
                self.user_repo = GetIt().get(UserRepository)
                self.data = {}

        # Simulate request handling
        def handle_request(user_id: int):
            ctx = GetIt().get(RequestContext)
            user = ctx.user_repo.get_user(user_id)
            return user

        user = handle_request(123)
        assert user["id"] == 123

    def test_test_isolation_pattern(self, sample_services):
        """Test isolation using reset."""

        def test_1():
            Logger = sample_services["Logger"]
            GetIt.register_singleton(Logger())
            logger = GetIt().get(Logger)
            logger.log("Test 1")
            GetIt.reset()

        def test_2():
            Logger = sample_services["Logger"]
            # Fresh container for test 2
            GetIt.register_singleton(Logger())
            logger = GetIt().get(Logger)
            # Should be empty, isolated from test 1
            assert len(logger.messages) == 0
            GetIt.reset()

        test_1()
        test_2()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])


class TestReliabilityRegressions:
    """Regression coverage for lifecycle and concurrency edge cases."""

    def test_sync_resolution_rejects_async_provider_without_coroutine_leak(self, clean_di):
        from get_it import AsyncDependencyError

        class Service:
            pass

        async def create():
            return Service()

        GetIt.register_factory(Service, create)
        with pytest.raises(AsyncDependencyError, match="asynchronous"):
            GetIt.get(Service)


class TestApplicationContainer:
    def test_scoped_and_transient_registration_helpers(self):
        from get_it import Container

        class Resource:
            pass

        container = Container()
        container.register_scoped(Resource, Resource, owned=False)

        with container.scope("first"):
            first = container.get(Resource)
            assert first is container.get(Resource)

        with container.scope("second"):
            second = container.get(Resource)
            assert second is not first

        container.register_transient(Resource, Resource, owned=False)
        assert container.get(Resource) is not container.get(Resource)

    def test_named_registration_and_constructor_autowiring(self):
        from get_it import Container

        class Repository:
            pass

        class Service:
            def __init__(self, repository: Repository):
                self.repository = repository

        container = Container()
        repository = Repository()
        container.register_named("repository", lambda: repository, owned=False)
        assert container.get_named("repository") is repository
        container.register_singleton(repository, owned=False)
        container.register_auto(Service, owned=False)

        service = container.get(Service)
        assert service.repository is repository

    def test_graph_validation_reports_missing_auto_binding(self):
        from get_it import Container, MissingDependencyError

        class Repository:
            pass

        class Service:
            def __init__(self, repository: Repository):
                self.repository = repository

        container = Container()
        container.register_auto(Service, owned=False)
        with pytest.raises(MissingDependencyError, match="Repository"):
            container.validate_graph()

    def test_graph_validation_reports_auto_binding_cycle(self):
        from get_it import CircularDependencyError, Container

        class First:
            def __init__(self, second: "Second"):
                self.second = second

        class Second:
            def __init__(self, first: First):
                self.first = first

        container = Container()
        container.register_auto(First, owned=False)
        container.register_auto(Second, owned=False)
        with pytest.raises(CircularDependencyError, match="First.*Second.*First"):
            container.validate_graph()

    def test_graph_validation_allows_missing_default_binding(self):
        from get_it import Container

        class Service:
            def __init__(self, label: str = "default"):
                self.label = label

        container = Container()
        container.register_auto(Service, owned=False)
        container.validate()
        assert container.get(Service).label == "default"

    def test_graph_validation_reports_deep_cycle_with_full_path(self):
        from get_it import CircularDependencyError, Container

        class NodeA:
            def __init__(self, node: "NodeB"):
                self.node = node

        class NodeB:
            def __init__(self, node: "NodeC"):
                self.node = node

        class NodeC:
            def __init__(self, node: "NodeD"):
                self.node = node

        class NodeD:
            def __init__(self, node: "NodeE"):
                self.node = node

        class NodeE:
            def __init__(self, node: "NodeB"):
                self.node = node

        container = Container()
        for node in (NodeA, NodeB, NodeC, NodeD, NodeE):
            container.register_auto(node, owned=False)

        with pytest.raises(CircularDependencyError, match="NodeB.*NodeC.*NodeD.*NodeE.*NodeB"):
            container.validate_graph()

    def test_graph_validation_reports_missing_binding_at_end_of_deep_chain(self):
        from get_it import Container, MissingDependencyError

        class Root:
            def __init__(self, service: "ServiceA"):
                self.service = service

        class ServiceA:
            def __init__(self, service: "ServiceB"):
                self.service = service

        class ServiceB:
            def __init__(self, service: "ServiceC"):
                self.service = service

        class MissingService:
            pass

        class ServiceC:
            def __init__(self, service: "MissingService"):
                self.service = service

        container = Container()
        for node in (Root, ServiceA, ServiceB, ServiceC):
            container.register_auto(node, owned=False)

        with pytest.raises(MissingDependencyError, match="MissingService"):
            container.validate_graph()

    def test_graph_validation_accepts_deep_acyclic_chain(self):
        from get_it import Container

        class Leaf:
            pass

        class Level4:
            def __init__(self, leaf: Leaf):
                self.leaf = leaf

        class Level3:
            def __init__(self, value: Level4):
                self.value = value

        class Level2:
            def __init__(self, value: Level3):
                self.value = value

        class Level1:
            def __init__(self, value: Level2):
                self.value = value

        container = Container()
        container.register_singleton(Leaf(), owned=False)
        for node in (Level4, Level3, Level2, Level1):
            container.register_auto(node, owned=False)

        container.validate_graph()
        assert isinstance(container.get(Level1).value.value.value.leaf, Leaf)

    def test_graph_validation_collects_missing_bindings_and_cycles(self):
        from get_it import Container, DependencyGraphError

        class MissingOne:
            pass

        class MissingTwo:
            pass

        class MissingRoot:
            def __init__(self, first: MissingOne, second: MissingTwo):
                self.first = first
                self.second = second

        class CycleA:
            def __init__(self, value: "CycleB"):
                self.value = value

        class CycleB:
            def __init__(self, value: "CycleA"):
                self.value = value

        container = Container()
        container.register_auto(MissingRoot, owned=False)
        container.register_auto(CycleA, owned=False)
        container.register_auto(CycleB, owned=False)

        report = container.validate_graph(raise_on_error=False)
        assert report.is_valid is False
        missing_owner = next(key for key in report.missing if key.endswith("MissingRoot"))
        assert report.missing[missing_owner] == [
            "TestApplicationContainer.test_graph_validation_collects_missing_bindings_and_cycles.<locals>.MissingOne",
            "TestApplicationContainer.test_graph_validation_collects_missing_bindings_and_cycles.<locals>.MissingTwo",
        ]
        assert any(
            cycle[-1] == cycle[0]
            and all(item.endswith(name) for item, name in zip(cycle, ("CycleA", "CycleB", "CycleA")))
            for cycle in report.cycles
        )
        assert report.as_dict()["is_valid"] is False

        with pytest.raises(DependencyGraphError, match="Missing dependencies.*cycles"):
            container.validate_graph()

    def test_describe_graph_returns_registration_metadata(self):
        from get_it import Container

        class Repository:
            pass

        class Service:
            def __init__(self, repository: Repository):
                self.repository = repository

        container = Container()
        container.register_singleton(Repository(), owned=False)
        container.register_auto(Service, owned=False)
        container.register_named("config", lambda: {"debug": True}, owned=False)

        graph = container.describe_graph()
        repository_key = next(key for key in graph if key.endswith("Repository"))
        service_key = next(key for key in graph if key.endswith("Service"))
        assert graph[repository_key] == {
            "lifetime": "singleton",
            "owned": False,
            "dependencies": [],
            "dependencies_known": False,
        }
        assert graph[service_key]["dependencies"] == [repository_key]
        assert graph[service_key]["dependencies_known"] is True
        assert graph["config"]["dependencies_known"] is False

    def test_named_async_resolution(self):
        async def scenario():
            from get_it import Container

            class Client:
                pass

            container = Container()

            async def create_client():
                return Client()

            container.register_named("client", create_client)
            first = await container.async_get_named("client")
            second = await container.async_get_named("client")
            assert first is second

        asyncio.run(scenario())

    def test_async_singleton_is_shared_and_scoped_values_are_isolated(self):
        async def scenario():
            from get_it import Container

            class Resource:
                def __init__(self):
                    self.closed = 0

                async def aclose(self):
                    self.closed += 1

            calls = 0
            container = Container()

            async def create_resource():
                nonlocal calls
                calls += 1
                await asyncio.sleep(0)
                return Resource()

            container.register(Resource, create_resource, lifetime="singleton")
            first, second = await asyncio.gather(
                container.async_get(Resource), container.async_get(Resource)
            )
            assert first is second
            assert calls == 1
            await container.aclose()
            assert first.closed == 1

        asyncio.run(scenario())

    def test_fastapi_adapter_resolves_and_closes_application_resource(self):
        async def scenario():
            pytest.importorskip("fastapi")
            from fastapi import Depends, FastAPI
            from httpx import ASGITransport, AsyncClient

            from get_it import Container
            from get_it.integrations.fastapi import GetItFastAPI, depends

            class Service:
                closed = False

                async def aclose(self):
                    self.closed = True

            container = Container()
            service = Service()
            container.register_singleton(service, owned=True)
            app = FastAPI()

            @app.get("/health")
            async def health(item: Service = Depends(depends(container, Service))):
                return {"closed": item.closed}

            async with GetItFastAPI(container):
                async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                    response = await client.get("/health")
                    assert response.json() == {"closed": False}
            assert service.closed

        asyncio.run(scenario())

    def test_fastapi_request_scope_middleware_shares_and_disposes_scoped_values(self):
        async def scenario():
            pytest.importorskip("fastapi")
            from fastapi import Depends, FastAPI
            from httpx import ASGITransport, AsyncClient

            from get_it import Container
            from get_it.integrations.fastapi import add_request_scope_middleware, depends

            class RequestResource:
                def __init__(self):
                    self.closed = False

                async def aclose(self):
                    self.closed = True

            container = Container()
            created = []

            def create_resource():
                resource = RequestResource()
                created.append(resource)
                return resource

            container.register_scoped(RequestResource, create_resource, owned=True)
            app = add_request_scope_middleware(FastAPI(), container)

            @app.get("/scope")
            async def scope(
                first: RequestResource = Depends(depends(container, RequestResource)),
                second: RequestResource = Depends(depends(container, RequestResource)),
            ):
                return {"same": first is second, "closed": first.closed}

            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                first_response = await client.get("/scope")
                second_response = await client.get("/scope")

            assert first_response.json() == {"same": True, "closed": False}
            assert second_response.json() == {"same": True, "closed": False}
            assert len(created) == 2
            assert all(resource.closed for resource in created)

        asyncio.run(scenario())

    def test_fastapi_request_scope_is_disposed_when_route_raises(self):
        async def scenario():
            pytest.importorskip("fastapi")
            from fastapi import Depends, FastAPI
            from httpx import ASGITransport, AsyncClient

            from get_it import Container
            from get_it.integrations.fastapi import add_request_scope_middleware, depends

            class Resource:
                def __init__(self):
                    self.closed = False

                async def aclose(self):
                    self.closed = True

            created = []
            container = Container()

            def create_resource():
                resource = Resource()
                created.append(resource)
                return resource

            container.register_scoped(Resource, create_resource, owned=True)
            app = add_request_scope_middleware(FastAPI(), container)

            @app.get("/error")
            async def error(_: Resource = Depends(depends(container, Resource))):
                raise RuntimeError("route failed")

            async with AsyncClient(
                transport=ASGITransport(app=app, raise_app_exceptions=False),
                base_url="http://test",
            ) as client:
                response = await client.get("/error")

            assert response.status_code == 500
            assert len(created) == 1
            assert created[0].closed

        asyncio.run(scenario())

    def test_fastapi_request_scope_is_disposed_when_request_is_cancelled(self):
        async def scenario():
            pytest.importorskip("fastapi")
            from fastapi import Depends, FastAPI

            from get_it import Container
            from get_it.integrations.fastapi import add_request_scope_middleware, depends

            class Resource:
                def __init__(self):
                    self.closed = False

                async def aclose(self):
                    self.closed = True

            started = asyncio.Event()
            created = []
            container = Container()

            def create_resource():
                resource = Resource()
                created.append(resource)
                return resource

            container.register_scoped(Resource, create_resource, owned=True)
            app = add_request_scope_middleware(FastAPI(), container)

            @app.get("/wait")
            async def wait(_: Resource = Depends(depends(container, Resource))):
                started.set()
                await asyncio.Event().wait()

            scope = {
                "type": "http",
                "asgi": {"version": "3.0", "spec_version": "2.3"},
                "http_version": "1.1",
                "method": "GET",
                "scheme": "http",
                "path": "/wait",
                "raw_path": b"/wait",
                "query_string": b"",
                "headers": [],
                "client": ("test", 1),
                "server": ("test", 80),
            }
            messages = []

            async def receive():
                return {"type": "http.request", "body": b"", "more_body": False}

            async def send(message):
                messages.append(message)

            request = asyncio.create_task(app(scope, receive, send))
            await started.wait()
            request.cancel()
            with pytest.raises(asyncio.CancelledError):
                await request

            assert messages == []
            assert len(created) == 1
            assert created[0].closed

        asyncio.run(scenario())

    def test_fastapi_request_scopes_are_isolated_for_concurrent_requests(self):
        async def scenario():
            pytest.importorskip("fastapi")
            from fastapi import Depends, FastAPI
            from httpx import ASGITransport, AsyncClient

            from get_it import Container
            from get_it.integrations.fastapi import add_request_scope_middleware, depends

            class Resource:
                def __init__(self):
                    self.closed = False

                async def aclose(self):
                    self.closed = True

            created = []
            container = Container()

            def create_resource():
                resource = Resource()
                created.append(resource)
                return resource

            container.register_scoped(Resource, create_resource, owned=True)
            app = add_request_scope_middleware(FastAPI(), container)

            @app.get("/identity")
            async def identity(resource: Resource = Depends(depends(container, Resource))):
                await asyncio.sleep(0)
                return {"identity": id(resource)}

            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                responses = await asyncio.gather(
                    client.get("/identity"), client.get("/identity")
                )

            identities = [response.json()["identity"] for response in responses]
            assert len(set(identities)) == 2
            assert len(created) == 2
            assert all(resource.closed for resource in created)

        asyncio.run(scenario())

    def test_scope_is_task_local_and_disposes_in_reverse_order(self):
        async def scenario():
            from get_it import Container

            class RequestResource:
                def __init__(self, marker):
                    self.marker = marker
                    self.closed = False

                async def aclose(self):
                    self.closed = True

            container = Container()
            counter = 0

            def create():
                nonlocal counter
                counter += 1
                return RequestResource(counter)

            container.register(RequestResource, create, lifetime="scoped")

            async def resolve():
                async with container.scope("request"):
                    item = await container.async_get(RequestResource)
                    assert item is await container.async_get(RequestResource)
                    return item

            left, right = await asyncio.gather(resolve(), resolve())
            assert left is not right
            assert left.closed and right.closed

        asyncio.run(scenario())

    def test_owned_transient_is_rejected_instead_of_leaking(self):
        from get_it import Container, InvalidDependencyTypeError

        class Resource:
            pass

        container = Container()
        with pytest.raises(InvalidDependencyTypeError, match="Transient dependencies"):
            container.register_transient(Resource, Resource, owned=True)

    def test_container_close_disposes_open_scope(self):
        async def scenario():
            from get_it import Container

            class Resource:
                def __init__(self):
                    self.closed = False

                async def aclose(self):
                    self.closed = True

            container = Container()
            container.register_scoped(Resource, Resource, owned=True)
            scope = container.scope("request")
            await scope.__aenter__()
            resource = await container.async_get(Resource)

            await container.aclose()
            assert resource.closed
            await scope.__aexit__(None, None, None)
            assert resource.closed

        asyncio.run(scenario())

    def test_aclose_waits_for_inflight_provider_and_disposes_late_value(self):
        async def scenario():
            from get_it import Container, ContainerClosedError

            class Resource:
                def __init__(self):
                    self.closed = False

                async def aclose(self):
                    self.closed = True

            started = asyncio.Event()
            release = asyncio.Event()
            created = []
            container = Container()

            async def create():
                started.set()
                await release.wait()
                resource = Resource()
                created.append(resource)
                return resource

            container.register(Resource, create, owned=True)
            resolving = asyncio.create_task(container.async_get(Resource))
            await started.wait()
            closing = asyncio.create_task(container.aclose())
            await asyncio.sleep(0)
            release.set()

            await closing
            with pytest.raises(ContainerClosedError):
                await resolving
            assert created[0].closed

        asyncio.run(scenario())

    def test_lazy_singleton_waiters_do_not_observe_empty_registry(self, clean_di):
        barrier = threading.Barrier(10)
        calls = [0]
        calls_lock = threading.Lock()

        class Service:
            def __init__(self):
                with calls_lock:
                    calls[0] += 1
                time.sleep(0.01)

        GetIt.register_lazy_singleton(Service, Service)
        results = []
        errors = []

        def worker():
            try:
                barrier.wait()
                results.append(GetIt.get(Service))
            except BaseException as exc:  # make thread failures visible to pytest
                errors.append(exc)

        threads = [threading.Thread(target=worker) for _ in range(10)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        assert errors == []
        assert len(results) == 10
        assert len({id(item) for item in results}) == 1
        assert calls[0] == 1

    def test_failed_lazy_initialization_can_be_retried(self, clean_di):
        attempts = [0]

        class Service:
            pass

        def create():
            attempts[0] += 1
            if attempts[0] == 1:
                raise RuntimeError("temporary failure")
            return Service()

        GetIt.register_lazy_singleton(Service, create)
        with pytest.raises(RuntimeError, match="temporary failure"):
            GetIt.get(Service)
        assert isinstance(GetIt.get(Service), Service)
        assert attempts[0] == 2

    def test_circular_dependency_is_reported(self, clean_di):
        class A:
            def __init__(self):
                GetIt.get(B)

        class B:
            def __init__(self):
                GetIt.get(A)

        from get_it import CircularDependencyError

        GetIt.register_lazy_singleton(A, A)
        GetIt.register_lazy_singleton(B, B)
        with pytest.raises(CircularDependencyError, match="A.*B.*A"):
            GetIt.get(A)

    def test_override_emits_public_warning(self, clean_di):
        from get_it import DependencyOverrideWarning

        class Service:
            pass

        GetIt.register_singleton(Service())
        with pytest.warns(DependencyOverrideWarning):
            GetIt.register_factory(Service, Service)

    def test_reset_during_lazy_initialization_does_not_republish(self, clean_di):
        started = threading.Event()

        class Service:
            pass

        def create():
            started.set()
            GetIt.reset()
            return Service()

        GetIt.register_lazy_singleton(Service, create)
        assert isinstance(GetIt.get(Service), Service)
        with pytest.raises(DependencyNotRegisteredError):
            GetIt.get(Service)
        assert started.is_set()

    def test_reregistration_during_lazy_initialization_wins(self, clean_di):
        from get_it import DependencyOverrideWarning

        class Service:
            def __init__(self, value: str):
                self.value = value

        def replacement():
            return Service("new")

        def create():
            with pytest.warns(DependencyOverrideWarning):
                GetIt.register_lazy_singleton(Service, replacement)
            return Service("old")

        GetIt.register_lazy_singleton(Service, create)
        assert GetIt.get(Service).value == "old"
        assert GetIt.get(Service).value == "new"

    def test_factory_resolution_does_not_block_unrelated_singleton(self, clean_di):
        started = threading.Event()
        release = threading.Event()
        singleton_ready = threading.Event()

        class SlowService:
            pass

        class FastService:
            pass

        def create_slow():
            started.set()
            release.wait(timeout=2)
            return SlowService()

        GetIt.register_lazy_singleton(SlowService, create_slow)
        GetIt.register_singleton(FastService())

        slow_thread = threading.Thread(target=lambda: GetIt.get(SlowService))
        slow_thread.start()
        assert started.wait(timeout=1)

        def resolve_fast():
            GetIt.get(FastService)
            singleton_ready.set()

        fast_thread = threading.Thread(target=resolve_fast)
        fast_thread.start()
        assert singleton_ready.wait(timeout=1)
        release.set()
        slow_thread.join(timeout=1)
        fast_thread.join(timeout=1)
        assert not slow_thread.is_alive()

    def test_cross_thread_circular_dependency_does_not_deadlock(self, clean_di):
        from get_it import CircularDependencyError

        ready = threading.Barrier(2)
        errors = []

        class A:
            pass

        class B:
            pass

        def create_a():
            ready.wait(timeout=2)
            GetIt.get(B)
            return A()

        def create_b():
            ready.wait(timeout=2)
            GetIt.get(A)
            return B()

        GetIt.register_lazy_singleton(A, create_a)
        GetIt.register_lazy_singleton(B, create_b)

        def resolve(service):
            try:
                GetIt.get(service)
            except BaseException as exc:
                errors.append(exc)

        threads = [
            threading.Thread(target=resolve, args=(A,)),
            threading.Thread(target=resolve, args=(B,)),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=2)

        assert all(not thread.is_alive() for thread in threads)
        assert len(errors) == 2
        assert all(isinstance(error, CircularDependencyError) for error in errors)

    def test_lazy_factory_failure_wakes_all_waiters(self, clean_di):
        calls = [0]
        calls_lock = threading.Lock()

        class Service:
            pass

        def create():
            with calls_lock:
                calls[0] += 1
            time.sleep(0.01)
            raise RuntimeError("shared failure")

        GetIt.register_lazy_singleton(Service, create)
        errors = []

        def resolve():
            try:
                GetIt.get(Service)
            except BaseException as exc:
                errors.append(exc)

        threads = [threading.Thread(target=resolve) for _ in range(10)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=2)

        assert all(not thread.is_alive() for thread in threads)
        assert calls[0] == 1
        assert len(errors) == 10
        assert all(str(error) == "shared failure" for error in errors)

    def test_reset_cancels_lazy_waiters(self, clean_di):
        started = threading.Event()
        release = threading.Event()
        errors = []

        class Service:
            pass

        def create():
            started.set()
            release.wait(timeout=2)
            return Service()

        GetIt.register_lazy_singleton(Service, create)
        owner = threading.Thread(target=lambda: GetIt.get(Service))
        owner.start()
        assert started.wait(timeout=1)

        def wait_for_service():
            try:
                GetIt.get(Service)
            except BaseException as exc:
                errors.append(exc)

        waiter = threading.Thread(target=wait_for_service)
        waiter.start()
        time.sleep(0.01)
        GetIt.reset()
        waiter.join(timeout=1)
        release.set()
        owner.join(timeout=1)

        assert not waiter.is_alive()
        assert not owner.is_alive()
        assert len(errors) == 1
        assert isinstance(errors[0], DependencyNotRegisteredError)

    def test_concurrent_registration_and_reset_stress(self, clean_di):
        class Service:
            pass

        errors = []
        errors_lock = threading.Lock()

        def worker(seed):
            try:
                for index in range(100):
                    if (index + seed) % 3 == 0:
                        GetIt.register_singleton(Service())
                    elif (index + seed) % 3 == 1:
                        GetIt.register_factory(Service, Service)
                    else:
                        GetIt.register_lazy_singleton(Service, Service)
                    if index % 5 == 0:
                        GetIt.reset()
            except BaseException as exc:
                with errors_lock:
                    errors.append(exc)

        for round_number in range(5):
            threads = [
                threading.Thread(target=worker, args=(round_number + seed,))
                for seed in range(8)
            ]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=3)
            assert all(not thread.is_alive() for thread in threads)

        assert errors == []
