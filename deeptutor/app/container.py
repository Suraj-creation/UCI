"""Process-level dependency container and scoped runtime registry."""

from __future__ import annotations

import asyncio
import contextlib
from dataclasses import dataclass
import logging
import os
from pathlib import Path
import socket
from typing import Any
import uuid

from deeptutor.runtime.capability_catalog import get_capability_catalog
from deeptutor.runtime.coordination import (
    CoordinationSettings,
    MemoryCoordinator,
    RedisCoordinator,
    RuntimeConfigurationError,
    RuntimeCoordinator,
    TurnRecoveryService,
)
from deeptutor.runtime.registry.capability_registry import CapabilityRegistry
from deeptutor.runtime.turn_engine import TurnEngine
from deeptutor.services.config import load_integrations_settings, load_system_settings
from deeptutor.services.session import get_session_store
from deeptutor.services.session.protocol import SessionStoreProtocol
from deeptutor.services.session.scope import store_scope
from deeptutor.services.session.turn_runtime import TurnRuntimeManager

from .learning_offers import LearningOfferService
from .service import TurnApplicationService
from .study_review import StudyReviewService

logger = logging.getLogger(__name__)


@dataclass(frozen=True, repr=False)
class _NativeScope:
    user: Any
    workspace: Any


class NativeResponsibilityAccess:
    """Local native adapters. No HTTP request, credential, or context crosses the wire."""

    def __init__(self, *, entitlements_enabled: bool = False, entitlements=None) -> None:
        # The learner branch is a denial unless this flag is on, a caller names a ``work_kind``
        # and a live entitlement exists (FIRST_SLICE.md 12.2). No product caller names one in S1.
        self._entitlements_enabled = entitlements_enabled is True
        self._entitlements = entitlements

    def _entitled(self, account_id, workspace_id, work_kind) -> bool:
        if not self._entitlements_enabled or work_kind is None:
            return False
        try:
            entitlements = self._entitlements
            if entitlements is None:
                from deeptutor.multi_user.entitlements import EntitlementStore

                entitlements = self._entitlements = EntitlementStore()
            return entitlements.current(account_id, workspace_id, work_kind) is not None
        except Exception:
            return False  # an unreadable store is a denial, never an allowance

    @staticmethod
    def enabled():
        from deeptutor.services import auth

        return bool(auth.AUTH_ENABLED and not auth.POCKETBASE_ENABLED and auth.AUTH_SECRET)

    def capture_actor(self, verified_payload, token):
        from deeptutor.multi_user.context import get_current_user_or_none
        from deeptutor.services import auth
        from deeptutor.services.responsibility.access import AccessError, capture_actor
        from deeptutor.services.workspace.context import get_workspace_scope

        user = get_current_user_or_none()
        workspace = get_workspace_scope()
        if (
            not self.enabled()
            or not isinstance(verified_payload, auth.TokenPayload)
            or verified_payload.device_credential_id
            or verified_payload.device_session_nonce
            or user is None
            or workspace is None
            or not token
            or not verified_payload.user_id
            or (user.id, user.username, user.role)
            != (verified_payload.user_id, verified_payload.username, verified_payload.role)
            or user.scope.root != workspace.account_root
        ):
            raise AccessError("authentication_required")
        return capture_actor(
            principal_id=user.id,
            workspace_id=workspace.workspace_id,
            token=token,
            trusted_scope=_NativeScope(user, workspace),
        )

    def verified_native_account(self, proof):
        """Recheck the original native login without granting access to any work."""
        from jose import JWTError, jwt

        from deeptutor.multi_user import identity
        from deeptutor.multi_user.paths import scope_for_user
        from deeptutor.services import auth
        from deeptutor.services.responsibility.access import AccessError

        scope = proof.trusted_scope
        if not self.enabled() or not isinstance(scope, _NativeScope):
            raise AccessError("authentication_required")
        user = scope.user
        try:
            # Native decoding only. The legacy decoder can infer a missing UID
            # from mutable usernames or select a device/PocketBase session.
            claims = jwt.decode(
                proof.token.get_secret_value(),
                auth.AUTH_SECRET,
                algorithms=[auth._ALGORITHM],
                options={"require_exp": True},
            )
        except (ValueError, JWTError, TypeError):
            raise AccessError("authentication_required") from None
        if (
            claims.get("uid") != proof.principal_id
            or proof.principal_id != user.id
            or claims.get("sub") != user.username
            or claims.get("role") != user.role
            or claims.get("dcid")
            or claims.get("dcs")
        ):
            raise AccessError("authentication_required")
        try:
            existing = identity.read_current_native_record(user.id)
            if (
                not existing
                or existing[0] != user.username
                or existing[1]["disabled"]
                or existing[1]["role"] != user.role
                or user.scope != scope_for_user(user.id, is_admin=user.is_admin)
            ):
                raise AccessError("access_denied")
            return existing[1]
        except (identity.NativeIdentityStorageError, OSError, ValueError):
            raise AccessError("native_source_unavailable") from None

    @contextlib.contextmanager
    def current(self, proof, *, write, work_kind=None):
        from deeptutor.multi_user import grants
        from deeptutor.multi_user.paths import user_context
        from deeptutor.services.responsibility.access import AccessError
        from deeptutor.services.workspace.activity import data_activity
        from deeptutor.services.workspace.context import workspace_context
        from deeptutor.services.workspace.data_migration import assert_no_pending_recovery
        from deeptutor.services.workspace.models import WorkspaceError

        record = self.verified_native_account(proof)
        scope = proof.trusted_scope
        user = scope.user
        try:
            if (
                record["preset"] == "learner"
                or grants.load_grant(user.id)["learning_policy"] is not None
            ) and not self._entitled(user.id, proof.workspace_id, work_kind):
                raise AccessError("access_denied")
        except (grants.GrantStorageError, OSError, ValueError):
            raise AccessError("native_source_unavailable") from None
        with contextlib.ExitStack() as active:
            try:
                active.enter_context(user_context(user))
                active.enter_context(workspace_context(scope.workspace))
                active.enter_context(data_activity())
                current = active.enter_context(workspace_context(proof.workspace_id))
                assert_no_pending_recovery(reject_unreadable=True)
                if (
                    current.workspace_id != scope.workspace.workspace_id
                    or current.account_root != scope.workspace.account_root
                    or current.content_root != scope.workspace.content_root
                    or (write and current.archived)
                ):
                    raise AccessError("access_denied")
            except (WorkspaceError, OSError):
                raise AccessError("workspace_unavailable") from None
            yield current

    @contextlib.contextmanager
    def current_approval(self, proof, *, write):
        """The exact original native JWT, with all current native predicates.

        Token-free planning access intentionally cannot implement this port.
        Only detached expiry and a one-way session hash leave the adapter.
        """
        from datetime import UTC, datetime
        import hashlib

        from jose import JWTError, jwt

        from deeptutor.services import auth
        from deeptutor.services.responsibility.access import AccessError, ApprovalSession

        with self.current(proof, write=write) as scope:
            try:
                token = proof.token.get_secret_value()
                claims = jwt.decode(
                    token,
                    auth.AUTH_SECRET,
                    algorithms=[auth._ALGORITHM],
                    options={"require_exp": True},
                )
                expiry = claims["exp"]
                if type(expiry) not in (int, float):
                    raise ValueError()
                stamp = datetime.fromtimestamp(expiry, UTC)
                if stamp <= datetime.now(UTC):
                    raise ValueError()
                session_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
            except (ValueError, TypeError, KeyError, OverflowError, JWTError):
                raise AccessError("authentication_required") from None
            yield ApprovalSession(
                scope,
                session_hash,
                stamp.isoformat().replace("+00:00", "Z"),
                distinct_session=isinstance(claims.get("jti"), str) and bool(claims["jti"]),
            )

    def classroom_course_current(self, account, workspace, course):
        from deeptutor.multi_user.context import get_current_user_or_none
        from deeptutor.services.courses import CourseNotFoundError, get_course_service
        from deeptutor.services.responsibility.access import AccessError

        try:
            with self.current_account(account, workspace, write=False) as scope:
                actor = get_current_user_or_none()
                return (
                    not scope.archived
                    and actor is not None
                    and actor.role == "teacher"
                    and get_course_service().get(course).status == "active"
                )
        except (AccessError, CourseNotFoundError, OSError, ValueError):
            return False

    @contextlib.contextmanager
    def current_account(self, account_id, workspace_id, *, write, work_kind=None):
        """Token-free recheck for planner handoff: no JWT is read, so an expired
        browser session does not stop planning; a disabled or removed account does."""
        from deeptutor.multi_user import grants, identity
        from deeptutor.multi_user.models import CurrentUser
        from deeptutor.multi_user.paths import scope_for_user, user_context
        from deeptutor.services.responsibility.access import AccessError
        from deeptutor.services.workspace import get_content_workspace_service
        from deeptutor.services.workspace.activity import data_activity
        from deeptutor.services.workspace.context import workspace_context
        from deeptutor.services.workspace.data_migration import assert_no_pending_recovery
        from deeptutor.services.workspace.models import WorkspaceError

        if not self.enabled():
            raise AccessError("native_source_unavailable")
        try:
            existing = identity.read_current_native_record(account_id)
            if not existing or existing[1]["disabled"]:
                raise AccessError("access_denied")
            if (
                existing[1]["preset"] == "learner"
                or grants.load_grant(account_id)["learning_policy"] is not None
            ) and not self._entitled(account_id, workspace_id, work_kind):
                raise AccessError("access_denied")
            role = existing[1]["role"]
            user = CurrentUser(
                id=account_id,
                username=existing[0],
                role=role,
                scope=scope_for_user(account_id, is_admin=role == "admin"),
            )
        except (identity.NativeIdentityStorageError, grants.GrantStorageError, OSError, ValueError):
            raise AccessError("native_source_unavailable") from None
        with contextlib.ExitStack() as active:
            try:
                active.enter_context(user_context(user))
                active.enter_context(data_activity())
                if workspace_id and not any(
                    row["workspace_id"] == workspace_id and row.get("kind") == "workspace"
                    for row in get_content_workspace_service()._catalog()
                ):
                    raise AccessError("access_denied")
                current = active.enter_context(workspace_context(workspace_id))
                assert_no_pending_recovery(reject_unreadable=True)
                if current.workspace_id != workspace_id or (write and current.archived):
                    raise AccessError("access_denied")
            except (WorkspaceError, OSError):
                raise AccessError("workspace_unavailable") from None
            yield current

    @contextlib.contextmanager
    def bookkeeping_account(self, account_id, workspace_id, *, write=False):
        """Read-only scope in the owner's own workspace for content-free bookkeeping.

        It carries no authority: a disabled account, a learner preset, a learning policy or an
        archived workspace still opens, so a refusal can ask Practice whether the event under a
        key exists before it is refused (FIRST_SLICE.md 6.9, AC-67). A missing account record
        or workspace is a definite denial, but never proof that no event exists. A workspace with
        a migration in progress or needing recovery is `workspace_unavailable` (transient). The
        caller reads identifiers, rating, correctness and due date only, and never returns
        learner content.
        """
        from deeptutor.multi_user import identity
        from deeptutor.multi_user.models import CurrentUser
        from deeptutor.multi_user.paths import scope_for_user, user_context
        from deeptutor.services.responsibility.access import AccessError
        from deeptutor.services.workspace import get_content_workspace_service
        from deeptutor.services.workspace.activity import data_activity
        from deeptutor.services.workspace.context import workspace_context
        from deeptutor.services.workspace.data_migration import assert_no_pending_recovery
        from deeptutor.services.workspace.models import WorkspaceError

        if write or not self.enabled():
            raise AccessError("native_source_unavailable")
        try:
            existing = identity.read_current_native_record(account_id)
            if not existing:
                raise AccessError("access_denied")
            role = existing[1]["role"]
            user = CurrentUser(
                id=account_id,
                username=existing[0],
                role=role,
                scope=scope_for_user(account_id, is_admin=role == "admin"),
            )
        except (identity.NativeIdentityStorageError, OSError, ValueError):
            raise AccessError("native_source_unavailable") from None
        try:
            with user_context(user), data_activity():
                if workspace_id and not any(
                    row["workspace_id"] == workspace_id and row.get("kind") == "workspace"
                    for row in get_content_workspace_service()._catalog()
                ):
                    raise AccessError("access_denied")
                with workspace_context(workspace_id) as current:
                    # A store under migration or recovery is not evidence that no event exists.
                    assert_no_pending_recovery(reject_unreadable=True)
                    if current.workspace_id != workspace_id:
                        raise AccessError("access_denied")
                    yield current
        except (WorkspaceError, OSError):
            raise AccessError("workspace_unavailable") from None


class StoreProvider:
    def get(self) -> SessionStoreProtocol:
        return get_session_store()


class RuntimeRegistry:
    def __init__(
        self,
        coordinator: RuntimeCoordinator,
        worker_id: str,
        turn_engine: TurnEngine | None = None,
    ) -> None:
        self.coordinator = coordinator
        self.worker_id = worker_id
        self.turn_engine = turn_engine
        self._runtimes: dict[str, TurnRuntimeManager] = {}

    def get(self, store: SessionStoreProtocol) -> TurnRuntimeManager:
        key = store_scope(store).cache_key
        runtime = self._runtimes.get(key)
        if runtime is None:
            runtime = TurnRuntimeManager(
                store,
                coordinator=self.coordinator,
                owner_id=self.worker_id,
                turn_engine=self.turn_engine,
            )
            self._runtimes[key] = runtime
        return runtime

    async def close(self, *, drain_timeout_seconds: float = 60.0) -> None:
        runtimes = list(self._runtimes.values())
        self._runtimes.clear()
        if runtimes:
            await asyncio.gather(
                *(
                    runtime.close(drain_timeout_seconds=drain_timeout_seconds)
                    for runtime in runtimes
                ),
                return_exceptions=True,
            )

    def owner_turn_count(self) -> int:
        return sum(len(runtime._executions) for runtime in self._runtimes.values())


class ApplicationContainer:
    def __init__(
        self,
        *,
        settings: CoordinationSettings,
        coordinator: RuntimeCoordinator,
        worker_id: str,
        system_settings: dict | None = None,
    ) -> None:
        from deeptutor.runtime.home import get_runtime_home
        from deeptutor.services.responsibility.owner import ResponsibilityOwner

        system = system_settings if system_settings is not None else {}
        entitlements_enabled = system.get("learner_entitlements_enabled") is True
        from deeptutor.multi_user.study_permissions import StudyPermissions

        self.study_permissions = StudyPermissions()
        if entitlements_enabled:
            logger.warning(
                "entitlements.flag",
                extra={"event": "entitlements.flag", "enabled": True},
            )
        self.responsibility_access = NativeResponsibilityAccess(
            entitlements_enabled=entitlements_enabled, entitlements=self.study_permissions
        )
        # Keep the original runtime home spelling for symlink/junction checks.
        configured_home = os.environ.get("DEEPTUTOR_HOME")
        home = Path(configured_home).absolute() if configured_home else get_runtime_home()
        self.responsibility_owner = ResponsibilityOwner(
            home,
            system.get("responsibility_lifecycle", {"mode": "off", "profile": None}),
            native_enabled=self.responsibility_access.enabled,
            workers=system.get("backend_workers", 1),
            reload=os.getenv("DEEPTUTOR_DEV_RELOAD", "").strip().lower()
            in {"1", "on", "true", "yes"},
            access=self.responsibility_access,
        )
        self.settings = settings
        self.coordinator = coordinator
        self.worker_id = worker_id
        self.capability_catalog = get_capability_catalog()
        self.capability_registry = CapabilityRegistry(self.capability_catalog)
        self.capability_registry.load_builtins()
        self.capability_registry.load_plugins()
        self.turn_engine = TurnEngine(self.capability_registry)
        self.store_provider = StoreProvider()
        self.study_reviews = StudyReviewService(
            home,
            self.responsibility_owner,
            self.responsibility_access,
            self.store_provider,
            self.turn_engine,
        )
        self.responsibility_owner.bind_study_review_writer(self.study_reviews.writer_scope)
        self.learning_offers = LearningOfferService(home, self.responsibility_access)
        from deeptutor.services.course_feed import CourseFeed

        self.course_feed = CourseFeed(home / "data" / "system" / "aven-course-feed")

        from deeptutor.services.responsibility.classroom_effect import classroom_store

        self.classroom = classroom_store(home, access=self.responsibility_access)
        self.runtime_registry = RuntimeRegistry(coordinator, worker_id, self.turn_engine)
        self.turns = TurnApplicationService(
            self.store_provider,
            self.runtime_registry,
            coordinator,
        )
        self._recovery_services: dict[str, TurnRecoveryService] = {}
        self._started = False

    @classmethod
    def build(cls) -> "ApplicationContainer":
        system = load_system_settings()
        settings = CoordinationSettings.from_runtime_settings(system, load_integrations_settings())
        coordinator: RuntimeCoordinator
        if settings.backend == "redis":
            coordinator = RedisCoordinator(
                settings.redis_url,
                key_prefix=settings.key_prefix,
                lease_ttl_seconds=settings.lease_ttl_seconds,
                stream_retention_seconds=settings.stream_retention_seconds,
            )
        else:
            coordinator = MemoryCoordinator(lease_ttl_seconds=settings.lease_ttl_seconds)
        worker_id = f"{socket.gethostname()}:{os.getpid()}:{uuid.uuid4().hex[:8]}"
        return cls(
            settings=settings, coordinator=coordinator, worker_id=worker_id, system_settings=system
        )

    async def start(self) -> None:
        if self._started:
            return
        if not await self.coordinator.health():
            raise RuntimeConfigurationError(
                "Turn coordination backend is unavailable; refusing to start"
            )
        try:
            await self.responsibility_owner.start()
        except BaseException:
            await self.responsibility_owner.close()
            raise
        self._started = True

    async def close(self) -> None:
        await self.learning_offers.close()
        await self.study_reviews.close()
        await self.responsibility_owner.close()
        if not self._started:
            return
        await self.runtime_registry.close(drain_timeout_seconds=60.0)
        with contextlib.suppress(Exception):
            await self.coordinator.close()
        self._started = False

    async def recover_once(self) -> None:
        """Recover expired turns across every registered user repository.

        Missing turns are deliberately not acknowledged by a repository's
        recovery service; the next user scope therefore still gets a chance
        to claim and recover them.
        """

        from deeptutor.app.course_feed import check_subscribed_courses
        from deeptutor.multi_user.paths import user_context
        from deeptutor.services.workspace.activity import acquire_activity
        from deeptutor.services.workspace.models import WorkspaceError

        await asyncio.to_thread(
            check_subscribed_courses, self.course_feed, self.responsibility_access
        )
        seen: set[str] = set()
        for user in self._local_users():
            with user_context(user):
                try:
                    activity = acquire_activity()
                except WorkspaceError:
                    continue
                try:
                    await self._recover_user_workspaces(seen)
                finally:
                    activity.close()

    async def _recover_user_workspaces(self, seen: set[str]) -> None:
        from deeptutor.services.workspace import get_content_workspace_service
        from deeptutor.services.workspace.context import workspace_context
        from deeptutor.services.workspace.models import WorkspaceError

        workspace_ids = [""] + [
            row["workspace_id"]
            for row in get_content_workspace_service()._catalog()
            if row.get("kind") == "workspace" and os.path.isdir(row["path"])
        ]
        for workspace_id in workspace_ids:
            try:
                with workspace_context(workspace_id):
                    store = self.store_provider.get()
                    scope_key = store_scope(store).cache_key
                    if scope_key in seen:
                        continue
                    seen.add(scope_key)
                    recovery = self._recovery_services.get(scope_key)
                    if recovery is None:
                        recovery = TurnRecoveryService(self.coordinator, store)
                        self._recovery_services[scope_key] = recovery
                    await recovery.recover_once()
            except WorkspaceError:
                continue

    @staticmethod
    def _local_users() -> list[Any]:
        """Return the admin plus every registered local user scope."""

        from deeptutor.multi_user.identity import list_user_info
        from deeptutor.multi_user.models import CurrentUser
        from deeptutor.multi_user.paths import local_admin_user, scope_for_user

        users = [local_admin_user()]
        for record in list_user_info():
            user_id = str(record.get("id") or "").strip()
            role = str(record.get("role") or "user")
            if not user_id or role == "admin":
                continue
            users.append(
                CurrentUser(
                    id=user_id,
                    username=str(record.get("username") or user_id),
                    role="user",
                    scope=scope_for_user(user_id, is_admin=False),
                )
            )
        return users

    async def migrate_legacy_chat(self, *, dry_run: bool = False) -> dict[str, Any]:
        """Migrate the current scope's removed v1 JSON chat store."""

        from deeptutor.services.path_service import get_path_service
        from deeptutor.services.session.legacy_migration import (
            LegacyChatSessionMigrator,
        )

        paths = get_path_service()
        migrator = LegacyChatSessionMigrator(
            self.store_provider.get(),
            paths.get_session_file("chat"),
            paths.get_user_root() / "archive" / "legacy-chat",
        )
        return (await migrator.migrate(dry_run=dry_run)).to_dict()

    async def migrate_all_legacy_chats(self, *, dry_run: bool = False) -> list[dict[str, Any]]:
        """Migrate admin and every registered local user scope."""

        from deeptutor.services.session.legacy_migration import (
            migrate_all_legacy_chat_scopes,
        )

        return await migrate_all_legacy_chat_scopes(dry_run=dry_run)

    async def migrate_all_workspace_preferences(self) -> list[dict[str, Any]]:
        """Upgrade legacy Reading/Mastery metadata in every account scope."""

        from deeptutor.multi_user.identity import list_user_info
        from deeptutor.multi_user.models import CurrentUser
        from deeptutor.multi_user.paths import local_admin_user, scope_for_user, user_context

        users = [local_admin_user()]
        users.extend(
            CurrentUser(
                id=str(record.get("id") or ""),
                username=str(record.get("username") or record.get("id") or ""),
                role="admin" if str(record.get("role") or "user") == "admin" else "user",
                scope=scope_for_user(
                    str(record.get("id") or ""),
                    is_admin=str(record.get("role") or "user") == "admin",
                ),
            )
            for record in list_user_info()
            if str(record.get("id") or "").strip()
        )

        reports: list[dict[str, Any]] = []
        seen_users: set[str] = set()
        for user in users:
            if user.id in seen_users:
                continue
            seen_users.add(user.id)
            with user_context(user):
                from deeptutor.services.workspace.activity import acquire_activity
                from deeptutor.services.workspace.models import WorkspaceError

                try:
                    activity = acquire_activity()
                except WorkspaceError as exc:
                    reports.append({"user_id": user.id, "skipped": str(exc)})
                    continue
                try:
                    migrated = await self.store_provider.get().migrate_workspace_preferences()
                finally:
                    activity.close()
            reports.append(
                {
                    "user_id": user.id,
                    "scope": user.scope.cache_key,
                    "migrated": migrated,
                }
            )
        return reports

    async def run_startup_data_migrations(self) -> dict[str, list[dict[str, Any]]]:
        """Run every idempotent migration shared by all server launch modes."""

        result = {
            "legacy_chat": await self.migrate_all_legacy_chats(),
            "workspace_preferences": await self.migrate_all_workspace_preferences(),
        }
        from deeptutor.multi_user.paths import user_context
        from deeptutor.services.workspace.session_move import migrate_legacy_bindings

        reports = []
        for user in self._local_users():
            with user_context(user):
                from deeptutor.services.workspace.models import WorkspaceError

                try:
                    reports.append(
                        {
                            "user_id": user.id,
                            "migrated": await asyncio.to_thread(migrate_legacy_bindings),
                        }
                    )
                except WorkspaceError as exc:
                    reports.append({"user_id": user.id, "skipped": str(exc)})
        result["workspace_data"] = reports
        return result

    async def runtime_report(self) -> dict[str, Any]:
        report = self.settings.runtime_report()
        coordinator_healthy = await self.coordinator.health()
        report.update(
            {
                "worker_id": self.worker_id,
                "redis_status": (
                    "ok"
                    if self.settings.backend == "redis" and coordinator_healthy
                    else ("unavailable" if self.settings.backend == "redis" else "not_configured")
                ),
                "leader_id": await self.coordinator.leader_id(),
                "owner_turn_count": self.runtime_registry.owner_turn_count(),
                "recovery_backlog": sum(
                    recovery.backlog for recovery in self._recovery_services.values()
                ),
            }
        )
        return report


_default_container: ApplicationContainer | None = None


def get_application_container() -> ApplicationContainer:
    global _default_container
    if _default_container is None:
        _default_container = ApplicationContainer.build()
    return _default_container


def set_application_container(container: ApplicationContainer | None) -> None:
    global _default_container
    _default_container = container


__all__ = [
    "ApplicationContainer",
    "RuntimeRegistry",
    "StoreProvider",
    "get_application_container",
    "set_application_container",
]
