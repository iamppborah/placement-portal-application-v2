from __future__ import annotations

from backend.cache_store import (
    ADMIN_COMPANY_SEARCH_NAMESPACE,
    ADMIN_STUDENT_SEARCH_NAMESPACE,
    STUDENT_JOB_LISTINGS_NAMESPACE,
)
from backend.extensions import cache


def load_cached_admin_student_results(search_text: str, loader):
    return cache.get_or_set_json(
        ADMIN_STUDENT_SEARCH_NAMESPACE,
        {"student_q": search_text},
        loader,
        ttl=cache_timeout("SEARCH_CACHE_TIMEOUT_SECONDS"),
    )


def load_cached_admin_company_results(search_text: str, loader):
    return cache.get_or_set_json(
        ADMIN_COMPANY_SEARCH_NAMESPACE,
        {"company_q": search_text},
        loader,
        ttl=cache_timeout("SEARCH_CACHE_TIMEOUT_SECONDS"),
    )


def load_cached_student_job_listings(company_query: str, title_query: str, skill_query: str, loader):
    return cache.get_or_set_json(
        STUDENT_JOB_LISTINGS_NAMESPACE,
        {
            "company_q": company_query,
            "title_q": title_query,
            "skill_q": skill_query,
        },
        loader,
        ttl=cache_timeout("JOB_LISTING_CACHE_TIMEOUT_SECONDS"),
    )


def invalidate_admin_student_search_cache() -> None:
    cache.invalidate_namespaces(ADMIN_STUDENT_SEARCH_NAMESPACE)


def invalidate_admin_company_search_cache() -> None:
    cache.invalidate_namespaces(ADMIN_COMPANY_SEARCH_NAMESPACE)


def invalidate_student_job_listing_cache() -> None:
    cache.invalidate_namespaces(STUDENT_JOB_LISTINGS_NAMESPACE)


def cache_timeout(setting_name: str) -> int:
    from flask import current_app

    return int(current_app.config[setting_name])
