"""
Publish Markdown files to Confluence wiki.

Copyright 2022-2026, Levente Hunyadi

:see: https://github.com/hunyadi/md2conf
"""

import json
import unittest
from contextlib import ExitStack
from datetime import datetime, timezone
from unittest.mock import MagicMock, Mock, patch

import requests

from md2conf.api import ConfluenceAttachment, ConfluenceContentVersion, ConfluenceSession, ConfluenceStatus
from tests.utility import TypedTestCase, temporary_file


class TestAPI(TypedTestCase):
    def _upload_existing_svg(self, *, raw: bool = False) -> tuple[MagicMock, MagicMock]:
        session = requests.Session()
        api = ConfluenceSession(
            session,
            api_url="https://api.atlassian.com/ex/confluence/cloud-id/",
            domain="example.atlassian.net",
            base_path="/wiki/",
            space_key="ENG",
        )
        attachment = ConfluenceAttachment(
            id="att123",
            status=ConfluenceStatus.CURRENT,
            title="diagram.svg",
            createdAt=datetime.now(timezone.utc),
            pageId="page-id",
            mediaType="image/svg+xml",
            mediaTypeDescription=None,
            comment=None,
            fileId="file-id",
            fileSize=1,
            webuiLink="",
            downloadLink="",
            version=ConfluenceContentVersion(number=1),
        )
        post_response = Mock(spec=requests.Response)
        post_response.json.return_value = {"id": "att123", "version": {"number": 1}}
        put_response = Mock(spec=requests.Response)
        put_response.text = ""

        with ExitStack() as stack:
            stack.enter_context(patch.object(api, "get_attachment_by_name", return_value=attachment))
            post = stack.enter_context(patch.object(session, "post", return_value=post_response))
            put = stack.enter_context(patch.object(session, "put", return_value=put_response))
            if raw:
                api.upload_attachment("page-id", "diagram.svg", raw_data=b"<svg/>", comment="diagram", force=True)
            else:
                path = stack.enter_context(temporary_file(b"<svg/>", suffix=".svg"))
                api.upload_attachment("page-id", "diagram.svg", attachment_path=path, comment="diagram", force=True)

        return post, put

    def test_upload_existing_svg_uses_octet_stream(self) -> None:
        for raw in (False, True):
            with self.subTest(raw=raw):
                post, _ = self._upload_existing_svg(raw=raw)

                self.assertEqual(post.call_args.kwargs["files"]["file"][2], "application/octet-stream")

    def test_upload_existing_svg_preserves_media_type(self) -> None:
        _, put = self._upload_existing_svg()

        payload = json.loads(put.call_args.kwargs["data"])
        self.assertEqual(payload.get("metadata"), {"mediaType": "image/svg+xml"})


if __name__ == "__main__":
    unittest.main()
