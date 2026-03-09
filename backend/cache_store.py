from __future__ import annotations

import hashlib
import json
import time
from typing import Any

from redis import Redis
from redis.exceptions import RedisError


ADMIN_STUDENT_SEARCH_NAMESPACE = "admin_student_search"
ADMIN_COMPANY_SEARCH_NAMESPACE = "admin_company_search"
STUDENT_JOB_LISTINGS_NAMESPACE = "student_job_listings"


class MemoryCacheBackend:
    def __init__(self) -> None:
        self._values: dict[str, tuple[str, float | None]] = {}
        self._counters: dict[str, int] = {}

    def get(self, key: str) -> str | None:
        entry = self._values.get(key)
        if entry is None:
            return None

        payload, expires_at = entry
        if expires_at is not None and expires_at <= time.time():
            self._values.pop(key, None)
            return None

        return payload

    def set(self, key: str, value: str, ttl: int) -> None:
        expires_at = None if ttl <= 0 else time.time() + ttl
        self._values[key] = (value, expires_at)

    def get_counter(self, key: str) -> int | None:
        return self._counters.get(key)

    def set_counter_if_missing(self, key: str, value: int) -> None:
        self._counters.setdefault(key, value)

    def increment_counter(self, key: str) -> int:
        next_value = self._counters.get(key, 1) + 1
        self._counters[key] = next_value
        return next_value


class RedisCacheBackend:
    def __init__(self, redis_url: str) -> None:
        self._client = Redis.from_url(redis_url, decode_responses=True)

    def get(self, key: str) -> str | None:
        try:
            return self._client.get(key)
        except RedisError:
            return None

    def set(self, key: str, value: str, ttl: int) -> None:
        try:
            if ttl > 0:
                self._client.set(key, value, ex=ttl)
            else:
                self._client.set(key, value)
        except RedisError:
            return None

    def get_counter(self, key: str) -> int | None:
        try:
            raw_value = self._client.get(key)
        except RedisError:
            return None

        return int(raw_value) if raw_value is not None else None

    def set_counter_if_missing(self, key: str, value: int) -> None:
        try:
            self._client.set(key, value, nx=True)
        except RedisError:
            return None

    def increment_counter(self, key: str) -> int:
        try:
            return int(self._client.incr(key))
        except RedisError:
            current_value = self.get_counter(key) or 1
            return current_value + 1


class CacheStore:
    def __init__(self) -> None:
        self._backend: MemoryCacheBackend | RedisCacheBackend = MemoryCacheBackend()
        self._backend_name = "memory"
        self._key_prefix = "placement_portal_application_v2"
        self._default_timeout_seconds = 300

    @property
    def backend_name(self) -> str:
        return self._backend_name

    def init_app(self, app) -> None:
        self._backend_name = app.config.get("CACHE_BACKEND", "redis")
        self._key_prefix = app.config.get("CACHE_KEY_PREFIX", "placement_portal_application_v2")
        self._default_timeout_seconds = int(app.config.get("CACHE_DEFAULT_TIMEOUT_SECONDS", 300))

        if self._backend_name == "memory":
            self._backend = MemoryCacheBackend()
        else:
            self._backend = RedisCacheBackend(app.config["CACHE_REDIS_URL"])

        app.extensions["cache"] = self

    def get_or_set_json(self, namespace: str, params: dict[str, Any], loader, ttl: int | None = None):
        version = self._get_namespace_version(namespace)
        cache_key = self._build_payload_key(namespace, version, params)
        cached_payload = self._backend.get(cache_key)
        if cached_payload is not None:
            return json.loads(cached_payload)

        payload = loader()
        encoded_payload = json.dumps(payload, sort_keys=True)
        self._backend.set(cache_key, encoded_payload, ttl or self._default_timeout_seconds)
        return json.loads(encoded_payload)

    def invalidate_namespaces(self, *namespaces: str) -> None:
        for namespace in {name for name in namespaces if name}:
            version_key = self._version_key(namespace)
            self._backend.set_counter_if_missing(version_key, 1)
            self._backend.increment_counter(version_key)

    def _get_namespace_version(self, namespace: str) -> int:
        version_key = self._version_key(namespace)
        version = self._backend.get_counter(version_key)
        if version is not None:
            return version

        self._backend.set_counter_if_missing(version_key, 1)
        return self._backend.get_counter(version_key) or 1

    def _version_key(self, namespace: str) -> str:
        return f"{self._key_prefix}:namespace:{namespace}:version"

    def _build_payload_key(self, namespace: str, version: int, params: dict[str, Any]) -> str:
        normalized = json.dumps(params, sort_keys=True, separators=(",", ":"))
        digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
        return f"{self._key_prefix}:payload:{namespace}:v{version}:{digest}"
