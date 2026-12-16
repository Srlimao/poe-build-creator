"""GGG header-aware rate limiter matching PoB2's TradeQueryRateLimiter.lua."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable, Mapping

POLICY_MAP = {
    "search": "trade-search-request-limit",
    "fetch": "trade-fetch-request-limit",
}


@dataclass
class _Bucket:
    limit: int
    window: int
    timeout: int
    hits: int = 0
    state_timeout: int = 0


@dataclass
class _PolicyState:
    rules: dict[str, dict[int, _Bucket]] = field(default_factory=dict)
    timestamps: list[float] = field(default_factory=list)
    last_update: float = 0.0
    retry_after: float = 0.0
    max_window: int = 0


class TradeRateLimiter:
    """Tracks GGG `X-Rate-Limit-*` and `Retry-After` headers across `Ip`/`Account` buckets."""

    def __init__(
        self,
        limit_margin: int = 1,
        clock: Callable[[], float] = time.time,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.limit_margin = max(0, limit_margin)
        self._clock = clock
        self._sleep = sleep_fn
        self._policies: dict[str, _PolicyState] = {}

    @staticmethod
    def resolve_policy(policy_or_key: str) -> str:
        return POLICY_MAP.get(policy_or_key, policy_or_key)

    def _age_out(self, state: _PolicyState, now: float) -> None:
        if state.max_window > 0:
            cutoff = now - state.max_window
            state.timestamps = [ts for ts in state.timestamps if ts >= cutoff]

    def next_request_time(self, policy_or_key: str) -> float:
        policy = self.resolve_policy(policy_or_key)
        now = self._clock()
        state = self._policies.get(policy)
        if state is None:
            return now

        next_time = now
        if state.retry_after > now:
            next_time = max(next_time, state.retry_after)

        self._age_out(state, now)
        for buckets in state.rules.values():
            for window, bucket in buckets.items():
                if bucket.state_timeout > 0:
                    next_time = max(next_time, state.last_update + bucket.state_timeout + 1.0)
                effective_limit = max(bucket.limit - self.limit_margin, 1)
                recent_hits = sum(1 for ts in state.timestamps if ts >= now - window)
                hits = max(bucket.hits, recent_hits)
                if hits >= effective_limit:
                    window_ts = sorted(ts for ts in state.timestamps if ts >= now - window)
                    if len(window_ts) >= effective_limit:
                        oldest = window_ts[len(window_ts) - effective_limit]
                        next_time = max(next_time, oldest + window + 1.0)
                    else:
                        next_time = max(next_time, state.last_update + bucket.timeout + 1.0)
        return next_time

    def wait_if_needed(self, policy_or_key: str) -> float:
        now = self._clock()
        target = self.next_request_time(policy_or_key)
        wait_s = max(0.0, target - now)
        if wait_s > 0.0:
            self._sleep(wait_s)
        return wait_s

    def record_request(self, policy_or_key: str) -> None:
        policy = self.resolve_policy(policy_or_key)
        now = self._clock()
        state = self._policies.setdefault(policy, _PolicyState())
        state.timestamps.append(now)
        for buckets in state.rules.values():
            for bucket in buckets.values():
                bucket.hits += 1
        state.last_update = now

    def update_from_headers(self, headers: Mapping[str, str], policy_or_key: str) -> None:
        lower = {k.lower(): v for k, v in headers.items()}
        policy = lower.get("x-rate-limit-policy") or self.resolve_policy(policy_or_key)
        now = self._clock()
        state = self._policies.setdefault(policy, _PolicyState())

        retry_raw = lower.get("retry-after")
        if retry_raw:
            try:
                state.retry_after = now + float(retry_raw.strip())
            except ValueError:
                pass

        rules_raw = lower.get("x-rate-limit-rules", "")
        rule_names = [r.strip().lower() for r in rules_raw.split(",") if r.strip()]
        if not rule_names:
            return

        new_rules: dict[str, dict[int, _Bucket]] = {}
        max_window = state.max_window
        for rule in rule_names:
            limits_str = lower.get(f"x-rate-limit-{rule}", "")
            states_str = lower.get(f"x-rate-limit-{rule}-state", "")
            if not limits_str:
                continue
            rule_buckets: dict[int, _Bucket] = {}
            for chunk in limits_str.split(","):
                parts = [p.strip() for p in chunk.split(":")]
                if len(parts) != 3:
                    continue
                lim, win, tout = int(parts[0]), int(parts[1]), int(parts[2])
                rule_buckets[win] = _Bucket(limit=lim, window=win, timeout=tout)
                max_window = max(max_window, win)
            for chunk in states_str.split(","):
                parts = [p.strip() for p in chunk.split(":")]
                if len(parts) != 3:
                    continue
                hits, win, stout = int(parts[0]), int(parts[1]), int(parts[2])
                if win in rule_buckets:
                    rule_buckets[win].hits = hits
                    rule_buckets[win].state_timeout = stout
            if rule_buckets:
                new_rules[rule] = rule_buckets

        if new_rules:
            state.rules = new_rules
            state.max_window = max_window
            state.last_update = now
