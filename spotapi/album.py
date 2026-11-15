from __future__ import annotations

import json
from typing import Any
from collections.abc import Mapping, Generator
from spotapi.types.annotations import enforce
from spotapi.exceptions import AlbumError
from spotapi.http.request import TLSClient
from spotapi.client import BaseClient

__all__ = ["PublicAlbum", "AlbumError"]


@enforce
class PublicAlbum:
    """
    Allows you to get all public information on an album.

    Parameters
    ----------
    album (str): The Spotify URI of the album.
    client (TLSClient): An instance of TLSClient to use for requests.
    """

    __slots__ = (
        "base",
        "album_id",
        "album_link",
    )

    def __init__(
        self,
        /,
        *,
        client: TLSClient = TLSClient("chrome_120", "", auto_retries=3),
    ) -> None:
        self.base = BaseClient(client=client)
    #    self.album_id = album.split("album/")[-1] if "album" in album else album
  #      self.album_link = f"https://open.spotify.com/album/{self.album_id}"

    def get_similar_albums_based_on_track(
        self,
        uri: str,
        /,
        limit: int = 50,
        *,
        albums_only: bool = True,
    ) -> Mapping[str, Any]:
        """
        Gets albums similar to the album containing the specified track.

        Parameters
        ----------
        uri : str
            Full Spotify track URI, for example
            "spotify:track:5yAfCVJwa3r9wAQSOfawqm".
            This operation expects a Spotify URI, not a bare track ID or URL.
        limit : int, default=50
            Maximum number of similar albums to request.
        albums_only : bool, default=True
            Whether to return only album results.

        Returns
        -------
        Mapping[str, Any]
            Raw Spotify Pathfinder response.
        """
        if not isinstance(uri, str) or not uri.startswith("spotify:track:"):
            raise ValueError(
                'uri must be a Spotify track URI, e.g. "spotify:track:5yAfCVJwa3r9wAQSOfawqm"'
            )
        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
            raise ValueError("limit must be a positive integer")
        if not isinstance(albums_only, bool):
            raise ValueError("albums_only must be a boolean")

        url = "https://api-partner.spotify.com/pathfinder/v1/query"
        params = {
            "operationName": "similarAlbumsBasedOnThisTrack",
            "variables": json.dumps(
                {
                    "uri": uri,
                    "limit": limit,
                    "albumsOnly": albums_only,
                }
            ),
            "extensions": json.dumps(
                {
                    "persistedQuery": {
                        "version": 1,
                        "sha256Hash": "1d1f93a737498adca2c892c73af87fc0b052afe4e1a33c989540c32413dfae17",
                    }
                }
            ),
        }

        resp = self.base.client.post(url, params=params, authenticate=True)

        if resp.fail:
            raise AlbumError(
                "Could not get similar albums", error=resp.error.string
            )

        if not isinstance(resp.response, Mapping):
            raise AlbumError("Invalid JSON")

        return resp.response

    def get_album_tracks(
        self,
        uri: str,
        /,
        limit: int = 50,
        *,
        offset: int = 0,
        locale: str = "",
    ) -> Mapping[str, Any]:
        """
        Gets tracks from an album.

        Parameters
        ----------
        uri : str
            Full Spotify album URI, for example
            "spotify:album:3dHJCR8EWaAreNPgYimm4y".
            This operation expects a Spotify URI, not a bare album ID or URL.
        limit : int, default=50
            Maximum number of tracks to request.
        offset : int, default=0
            Number of tracks to skip before returning results.
        locale : str, default=""
            Locale passed to Spotify. An empty string uses Spotify's default locale.

        Returns
        -------
        Mapping[str, Any]
            Raw Spotify Pathfinder response.
        """
        if not isinstance(uri, str) or not uri.startswith("spotify:album:"):
            raise ValueError(
                'uri must be a Spotify album URI, e.g. "spotify:album:3dHJCR8EWaAreNPgYimm4y"'
            )
        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
            raise ValueError("limit must be a positive integer")
        if not isinstance(offset, int) or isinstance(offset, bool) or offset < 0:
            raise ValueError("offset must be a non-negative integer")
        if not isinstance(locale, str):
            raise ValueError("locale must be a string")

        url = "https://api-partner.spotify.com/pathfinder/v1/query"
        params = {
            "operationName": "getAlbum",
            "variables": json.dumps(
                {
                    "uri": uri,
                    "locale": locale,
                    "offset": offset,
                    "limit": limit,
                }
            ),
            "extensions": json.dumps(
                {
                    "persistedQuery": {
                        "version": 1,
                        "sha256Hash": "0b6ce3511e1b02e4a40fa95440f992acbe85080eb308af9194322d708fc1914f",
                    }
                }
            ),
        }

        resp = self.base.client.post(url, params=params, authenticate=True)

        if resp.fail:
            raise AlbumError("Could not get album tracks", error=resp.error.string)

        if not isinstance(resp.response, Mapping):
            raise AlbumError("Invalid JSON")

        return resp.response

    def get_album_info(self, album_id: str, limit: int = 25, *, offset: int = 0) -> Mapping[str, Any]:
        """Gets the public public information"""
        url = "https://api-partner.spotify.com/pathfinder/v1/query"
        params = {
            "operationName": "getAlbum",
            "variables": json.dumps(
                {
                    "locale": "",
                    "uri": f"spotify:album:{album_id}",
                    "offset": offset,
                    "limit": limit,
                }
            ),
            "extensions": json.dumps(
                {
                    "persistedQuery": {
                        "version": 1,
                        "sha256Hash": "b9bfabef66ed756e5e13f68a942deb60bd4125ec1f1be8cc42769dc0259b4b10" #self.base.part_hash("getAlbum"),
                    }
                }
            ),
        }

        resp = self.base.client.post(url, params=params, authenticate=True)

        if resp.fail:
            raise AlbumError("Could not get album info", error=resp.error.string)

        if not isinstance(resp.response, Mapping):
            raise AlbumError("Invalid JSON")

        return resp.response

    def paginate_album(self) -> Generator[Mapping[str, Any], None, None]:
        """
        Generator that fetches playlist information in chunks

        NOTE: If total_count <= 343, then there is no need to paginate.
        """
        UPPER_LIMIT: int = 343
        album = self.get_album_info(limit=UPPER_LIMIT)
        total_count: int = album["data"]["albumUnion"]["tracksV2"]["totalCount"]

        yield album["data"]["albumUnion"]["tracksV2"]["items"]

        if total_count <= UPPER_LIMIT:
            return

        offset = UPPER_LIMIT
        while offset < total_count:
            yield self.get_album_info(limit=UPPER_LIMIT, offset=offset)["data"][
                "albumUnion"
            ]["tracksV2"]["items"]
            offset += UPPER_LIMIT
