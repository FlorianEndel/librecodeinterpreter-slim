"""Event-driven cleanup scheduler.

This module provides event-driven cleanup that schedules container and resource
cleanup shortly after execution completes, rather than relying solely on polling.

Note: With the simplified pool (no session tracking), containers are destroyed
immediately after execution by the orchestrator. This scheduler handles:
- File cleanup when sessions are explicitly deleted
- Legacy cleanup for non-pooled containers
"""

import asyncio
from typing import Dict, Set

import structlog

from ..core.events import event_bus, ExecutionCompleted, SessionDeleted

logger = structlog.get_logger(__name__)


class CleanupScheduler:
    """Schedules cleanup operations after execution events.

    With the simplified container pool architecture:
    - Containers are destroyed immediately after execution (no TTL tracking)
    - This scheduler handles file cleanup and session-level resource cleanup
    """

    def __init__(self, delay_seconds: int = 5):
        """Initialize cleanup scheduler.

        Args:
            delay_seconds: How long to wait after execution before cleanup
        """
        self.delay_seconds = delay_seconds
        self._pending_cleanups: Dict[str, asyncio.Task] = {}
        self._cleaned_sessions: Set[str] = set()
        self._execution_service = None
        self._file_service = None
        self._lock = asyncio.Lock()
        self._started = False

    def set_services(self, execution_service, file_service):
        """Set service references for cleanup operations."""
        self._execution_service = execution_service
        self._file_service = file_service

    def set_sandbox_pool(self, pool):
        """Set sandbox pool reference.

        Note: With simplified pool, sandboxes are destroyed immediately
        after execution. Pool reference is no longer used for cleanup.
        """
        logger.debug(
            "Cleanup scheduler initialized (sandboxes destroyed after each execution)"
        )

    def start(self):
        """Start listening for events."""
        if self._started:
            return

        # Register event handlers
        event_bus.register_handler(ExecutionCompleted, self._on_execution_completed)
        event_bus.register_handler(SessionDeleted, self._on_session_deleted)

        self._started = True
        logger.info("Cleanup scheduler started", delay_seconds=self.delay_seconds)

    def stop(self):
        """Stop the scheduler and cancel pending cleanups."""
        if not self._started:
            return

        # Unregister handlers
        event_bus.unregister_handler(ExecutionCompleted, self._on_execution_completed)
        event_bus.unregister_handler(SessionDeleted, self._on_session_deleted)

        # Cancel pending cleanups
        for session_id, task in self._pending_cleanups.items():
            task.cancel()
        self._pending_cleanups.clear()
        self._cleaned_sessions.clear()
        self._started = False
        logger.info("Cleanup scheduler stopped")

    async def _on_execution_completed(self, event: ExecutionCompleted):
        """Handle execution completed event.

        With simplified pool, containers are destroyed immediately by orchestrator.
        This handler just logs the event for metrics purposes.
        """
        session_id = event.session_id

        # Containers are now destroyed immediately after execution
        # No deferred cleanup needed for containers
        logger.debug(
            "Execution completed (container already destroyed)",
            session_id=session_id[:12] if session_id else None,
            execution_id=event.execution_id[:8] if event.execution_id else None,
        )

    async def _on_session_deleted(self, event: SessionDeleted):
        """Handle session deleted event - cleanup file resources."""
        session_id = event.session_id

        async with self._lock:
            # Cancel pending cleanup if any
            if session_id in self._pending_cleanups:
                self._pending_cleanups[session_id].cancel()
                del self._pending_cleanups[session_id]

            # Mark as cleaned
            self._cleaned_sessions.add(session_id)

            # Limit set size
            if len(self._cleaned_sessions) > 1000:
                self._cleaned_sessions.clear()

        # Cleanup files for deleted session
        if self._file_service:
            try:
                await self._file_service.cleanup_session_files(session_id)
                logger.debug(
                    "Cleaned up files for deleted session",
                    session_id=session_id[:12] if session_id else None,
                )
            except Exception as e:
                logger.warning(
                    "Failed to cleanup session files",
                    session_id=session_id[:12] if session_id else None,
                    error=str(e),
                )

    def schedule_cleanup(self, session_id: str, delay_seconds: int = None):
        """Manually schedule cleanup for a session.

        Args:
            session_id: Session to clean up
            delay_seconds: Optional override for delay
        """
        if delay_seconds is None:
            delay_seconds = self.delay_seconds

        async def do_schedule():
            event = ExecutionCompleted(
                execution_id="manual", session_id=session_id, success=True
            )
            await self._on_execution_completed(event)

        asyncio.create_task(do_schedule())

    @property
    def pending_count(self) -> int:
        """Number of pending cleanup operations."""
        return len(self._pending_cleanups)


# Global cleanup scheduler instance
cleanup_scheduler = CleanupScheduler(delay_seconds=5)
