from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from spotapi.client import BaseClient
from spotapi.http.request import TLSClient
from spotapi.types.annotations import enforce

from spotapi.exceptions.errors import SearchError

__all__ = ["Search"]


@enforce
class Search:
    """
    Search Spotify using the findTopResults operation used by Spotify Web.
    """

    __slots__ = ("base",)

    def __init__(
        self,
        *,
        client: TLSClient = TLSClient("chrome_120", "", auto_retries=3),
    ) -> None:
        self.base = BaseClient(client=client)

    def query_search(
        self,
        query: str,
        /,
        limit: int = 20,
        *,
        offset: int = 0,
        number_of_top_results: int | None = None,
        include_pre_releases: bool = True,
        include_album_pre_releases: bool = True,
    ) -> Mapping[str, Any]:
        """
        Search Spotify.

        Both limit and number_of_top_results are accepted for compatibility.
        number_of_top_results, when supplied, takes precedence over limit.
        """
        if not query:
            raise ValueError("Search query cannot be empty")

        result_limit = (
            number_of_top_results
            if number_of_top_results is not None
            else limit
        )

        if result_limit < 1:
            raise ValueError("limit must be greater than 0")

        if offset < 0:
            raise ValueError("offset cannot be negative")

        url = "https://api-partner.spotify.com/pathfinder/v2/query"

        payload = {
            "variables": {
                "query": query,
                "numberOfTopResults": result_limit,
                "offset": offset,
                "includePreReleases": include_pre_releases,
                "includeAlbumPreReleases": include_album_pre_releases,
            },
            "operationName": "findTopResults",
            "extensions": {
                "persistedQuery": {
                    "version": 1,
                    "sha256Hash": "d29c93cfb365f4e2b9502275d11cddbe752ceec13e2295c65a0b43c6a79823c2",
                }
            },
        }

        resp = self.base.client.post(
            url,
            json=payload,
            authenticate=True,
        )

        if resp.fail:
            raise SearchError(
                "Could not search Spotify",
                resp.error.string,
            )

        if not isinstance(resp.response, Mapping):
            raise SearchError("Invalid JSON response")

        return resp.response

    def search(
        self,
        query: str,
        /,
        limit: int = 20,
        *,
        offset: int = 0,
        number_of_top_results: int | None = None,
    ) -> Mapping[str, Any]:
        """Convenience alias for query_search."""
        try:
            return self.query_search(
                query,
                limit=limit,
                offset=offset,
                number_of_top_results=number_of_top_results,
            )
        except SearchError as e:
            if e.status_code == 401:
                raise SearchError(
                    "Re-authentication required",
                    e.status_code,
                ) from e
            raise SearchError(
                "Search error occurred",
                e.error,
            ) from e
