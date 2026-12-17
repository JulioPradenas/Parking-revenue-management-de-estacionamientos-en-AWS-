"""Minimal Socrata SoQL client with bounded retries and offset pagination."""

from __future__ import annotations

import time
from collections.abc import Iterator
from typing import Any

import requests

RETRYABLE_STATUS = {429}


class SocrataClient:
    def __init__(
        self,
        domain: str,
        dataset_id: str,
        app_token: str | None = None,
        timeout: float = 30.0,
        session: requests.Session | None = None,
        max_retries: int = 5,
        backoff_base: float = 1.0,
    ) -> None:
        self.domain = domain
        self.dataset_id = dataset_id
        self.app_token = app_token
        self.timeout = timeout
        self.session = session or requests.Session()
        self.max_retries = max_retries
        self.backoff_base = backoff_base

    @property
    def resource_url(self) -> str:
        return f"https://{self.domain}/resource/{self.dataset_id}.json"

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.app_token:
            headers["X-App-Token"] = self.app_token
        return headers

    def _request(self, params: dict[str, str], raise_for_status: bool = True) -> Any:
        for attempt in range(self.max_retries + 1):
            response = self.session.get(
                self.resource_url,
                params=params,
                headers=self._headers(),
                timeout=self.timeout,
            )
            status = response.status_code
            if status in RETRYABLE_STATUS or status >= 500:
                if attempt == self.max_retries:
                    if raise_for_status:
                        response.raise_for_status()
                    return None
                delay = self.backoff_base * (2**attempt)
                retry_after = response.headers.get("Retry-After")
                if retry_after:
                    delay = min(float(retry_after), 60.0)
                time.sleep(delay)
                continue
            if raise_for_status:
                response.raise_for_status()
            return response.json()
        return None

    def count(self, where: str | None = None) -> int:
        params = {"$select": "count(*) as n"}
        if where:
            params["$where"] = where
        rows = self._request(params)
        if not rows:
            return 0
        row = rows[0]
        value = row.get("n", next(iter(row.values())))
        return int(value)

    def pages(
        self,
        where: str | None = None,
        select: str | None = None,
        order: str | None = None,
        limit: int = 50_000,
    ) -> Iterator[list[dict[str, Any]]]:
        if limit <= 0:
            raise ValueError("limit must be positive")
        offset = 0
        while True:
            params: dict[str, str] = {
                "$limit": str(limit),
                "$offset": str(offset),
            }
            if where:
                params["$where"] = where
            if select:
                params["$select"] = select
            if order:
                params["$order"] = order
            rows = self._request(params)
            if not rows:
                return
            yield rows
            if len(rows) < limit:
                return
            offset += len(rows)
