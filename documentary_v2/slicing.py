"""Which frames belong to one slice of a film."""
from __future__ import annotations

from typing import Any


def shard_range(total: int, shard: int, shards: int) -> tuple[int, int]:
    return total * shard // shards, total * (shard + 1) // shards


def span(v: dict[str, Any], c: dict[str, Any]) -> tuple[int, int]:
    """A slice of a film that became longer while it was drawn says itself where it begins and ends."""
    return (c["frames"][0], c["frames"][1]) if c.get("frames") else shard_range(v["frames"], c["shard"], c["shards"])
