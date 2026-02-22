"""Memory store for past planning runs.

This module defines an interface for storing and retrieving previous planning
runs, explanations, and metadata. Backends may include in-memory, file-based,
or simple SQLite implementations.
"""
from __future__ import annotations

import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, Iterable, Optional

from .logging_util import get_logger

logger = get_logger(__name__)


class MemoryStore(ABC):
    """Abstract memory store interface."""

    @abstractmethod
    def add_run(self, run_id: str, data: Dict[str, Any]) -> None:
        """Persist a planning run.

        Args:
            run_id: unique run identifier
            data: arbitrary metadata including inputs and outputs
        """
        pass

    @abstractmethod
    def get_runs(self, limit: int = 10) -> Iterable[Dict[str, Any]]:
        """Return the most recent runs.

        Args:
            limit: maximum number of runs to return.

        Yields:
            Run data dicts in reverse chronological order.
        """
        pass


class InMemoryStore(MemoryStore):
    """Simple in-memory store for planning runs."""

    def __init__(self) -> None:
        """Initialize an empty in-memory store."""
        self.runs: Dict[str, Dict[str, Any]] = {}
        self.run_order: list[str] = []

    def add_run(self, run_id: str, data: Dict[str, Any]) -> None:
        """Persist a planning run to memory.

        Args:
            run_id: unique run identifier
            data: arbitrary metadata including inputs and outputs
        """
        if run_id in self.runs:
            logger.warning("Overwriting existing run: %s", run_id)
        self.runs[run_id] = data
        if run_id in self.run_order:
            self.run_order.remove(run_id)
        self.run_order.append(run_id)
        logger.info("Added run %s to memory", run_id)

    def get_runs(self, limit: int = 10) -> Iterable[Dict[str, Any]]:
        """Return the most recent runs from memory.

        Args:
            limit: maximum number of runs to return.

        Yields:
            Run data dicts in reverse chronological order.
        """
        recent_ids = self.run_order[-limit:][::-1]  # Last 'limit' in reverse
        for run_id in recent_ids:
            yield self.runs[run_id]


class JsonFileStore(MemoryStore):
    """File-based store using JSON for persistence."""

    def __init__(self, storage_dir: str | Path = ".promo_runs") -> None:
        """Initialize a file-based store.

        Args:
            storage_dir: directory to store JSON run files.
        """
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(exist_ok=True, parents=True)
        logger.info("Initialized JsonFileStore at %s", self.storage_dir)

    def add_run(self, run_id: str, data: Dict[str, Any]) -> None:
        """Persist a planning run to a JSON file.

        Args:
            run_id: unique run identifier (used as filename)
            data: arbitrary metadata to serialize as JSON
        """
        run_file = self.storage_dir / f"{run_id}.json"
        try:
            with open(run_file, "w") as f:
                json.dump(data, f, indent=2, default=str)
            logger.info("Persisted run %s to %s", run_id, run_file)
        except (OSError, json.JSONDecodeError) as e:
            logger.error("Failed to persist run %s: %s", run_id, e)
            raise

    def get_runs(self, limit: int = 10) -> Iterable[Dict[str, Any]]:
        """Return the most recent runs from storage directory.

        Loads JSON files and sorts by modification time.

        Args:
            limit: maximum number of runs to return.

        Yields:
            Run data dicts in reverse chronological order.

        Raises:
            json.JSONDecodeError: if a JSON file is malformed.
        """
        json_files = sorted(
            self.storage_dir.glob("*.json"),
            key=lambda f: f.stat().st_mtime,
            reverse=True,
        )
        for json_file in json_files[:limit]:
            try:
                with open(json_file) as f:
                    data = json.load(f)
                    yield data
            except json.JSONDecodeError as e:
                logger.error("Failed to load %s: %s", json_file, e)
