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
    Search Spotify using the findTopResults and searchDesktop operations.
    """

    __slots__ = ("base",)

    _URL = "https://api-partner.spotify.com/pathfinder/v2/query"
    _SEARCH_DESKTOP_HASH = (
        "dd4baf2c2759133c5422531bda654eadd8363589991778e0496abb8b9d9a40bc"
    )
    _FIND_TOP_RESULTS_HASH = (
        "d29c93cfb365f4e2b9502275d11cddbe752ceec13e2295c65a0b43c6a79823c2"
    )

    def __init__(
        self,
        *,
        client: TLSClient = TLSClient("chrome_120", "", auto_retries=3),
    ) -> None:
        self.base = BaseClient(client=client)

    def _post_search(self, payload: dict[str, Any]) -> Mapping[str, Any]:
        resp = self.base.client.post(
            self._URL,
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
        Search Spotify using findTopResults (Spotify Web).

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
                    "sha256Hash": self._FIND_TOP_RESULTS_HASH,
                }
            },
        }

        return self._post_search(payload)

    def search_desktop(
        self,
        query: str,
        /,
        limit: int = 10,
        *,
        offset: int = 0,
        number_of_top_results: int = 5,
        include_audiobooks: bool = True,
        include_artist_has_concerts_field: bool = False,
        include_pre_releases: bool = True,
        include_album_pre_releases: bool = False,
        include_authors: bool = False,
        include_episode_content_ratings_v2: bool = True,
        is_prefix: bool | None = None,
        section_filters: list[str] | None = None,
    ) -> Mapping[str, Any]:
        """
        Search Spotify using the searchDesktop operation.

        Returns the full search response, including available sections such as
        tracksV2, albumsV2, artists and playlists.

        The default arguments match the captured Spotify Desktop request.
        """
        if not query or not query.strip():
            raise ValueError("Search query cannot be empty")

        if limit < 1:
            raise ValueError("limit must be greater than 0")

        if number_of_top_results < 0:
            raise ValueError("number_of_top_results cannot be negative")

        if offset < 0:
            raise ValueError("offset cannot be negative")

        payload = {
            "variables": {
                "searchTerm": query,
                "offset": offset,
                "limit": limit,
                "numberOfTopResults": number_of_top_results,
                "includeAudiobooks": include_audiobooks,
                "includeArtistHasConcertsField": (
                    include_artist_has_concerts_field
                ),
                "includePreReleases": include_pre_releases,
                "includeAlbumPreReleases": include_album_pre_releases,
                "includeAuthors": include_authors,
                "includeEpisodeContentRatingsV2": (
                    include_episode_content_ratings_v2
                ),
                "isPrefix": is_prefix,
                "sectionFilters": (
                    section_filters if section_filters is not None else ["GENERIC"]
                ),
            },
            "operationName": "searchDesktop",
            "extensions": {
                "persistedQuery": {
                    "version": 1,
                    "sha256Hash": self._SEARCH_DESKTOP_HASH,
                }
            },
        }

        return self._post_search(payload)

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

    def desktop_search(
        self,
        query: str,
        /,
        limit: int = 10,
        *,
        offset: int = 0,
        number_of_top_results: int = 5,
        **kwargs: Any,
    ) -> Mapping[str, Any]:
        """Alias for search_desktop."""
        try:
            return self.search_desktop(
                query,
                limit=limit,
                offset=offset,
                number_of_top_results=number_of_top_results,
                **kwargs,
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
