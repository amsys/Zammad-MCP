"""Client tests for the upload cache that holds draft attachments.

No test reaches a real Zammad: the ``draft_transport`` double is the session under the client.
"""

from pathlib import Path
from unittest.mock import Mock

import pytest

from mcp_zammad.client import ZammadAPIError, ZammadClient
from tests.drafts_support import URL, last_request, response


def test_upload_cache_add(draft_zammad: ZammadClient, draft_transport: Mock, tmp_path: Path) -> None:
    f = tmp_path / "scan.pdf"
    f.write_bytes(b"%PDF")
    draft_transport.request.return_value = response(
        {"success": True, "data": {"id": 4, "filename": "scan.pdf", "size": "4", "contentType": "application/pdf"}}
    )
    result = draft_zammad.upload_cache_add("form-1", str(f))
    assert result["id"] == 4
    assert result["filename"] == "scan.pdf"
    method, url, kwargs = last_request(draft_transport)
    assert (method, url) == ("POST", f"{URL}/upload_caches/form-1")
    name, _handle = kwargs["files"]["File"]
    assert name == "scan.pdf"
    assert "json" not in kwargs


def test_upload_cache_add_encodes_form_id(draft_zammad: ZammadClient, draft_transport: Mock, tmp_path: Path) -> None:
    f = tmp_path / "a.txt"
    f.write_text("a")
    draft_transport.request.return_value = response({"success": True, "data": {"id": 4}})
    draft_zammad.upload_cache_add("../x?y", str(f))
    assert last_request(draft_transport)[1] == f"{URL}/upload_caches/..%2Fx%3Fy"


@pytest.mark.parametrize("answer", [{"success": True}, {"success": True, "data": {}}, {"success": True, "data": [4]}])
def test_upload_cache_add_rejects_an_answer_without_item_id(
    draft_zammad: ZammadClient, draft_transport: Mock, tmp_path: Path, answer: dict[str, object]
) -> None:
    f = tmp_path / "a.txt"
    f.write_text("a")
    draft_transport.request.return_value = response(answer)
    with pytest.raises(ZammadAPIError) as exc:
        draft_zammad.upload_cache_add("form-1", str(f))
    assert "data.id" in str(exc.value.body)


def test_upload_cache_add_missing_file(draft_zammad: ZammadClient, draft_transport: Mock, tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        draft_zammad.upload_cache_add("form-1", str(tmp_path / "nope.pdf"))
    draft_transport.request.assert_not_called()


def test_upload_cache_add_error(draft_zammad: ZammadClient, draft_transport: Mock, tmp_path: Path) -> None:
    f = tmp_path / "a.txt"
    f.write_text("a")
    draft_transport.request.return_value = response({"error": "too large"}, status=413)
    with pytest.raises(ZammadAPIError) as exc:
        draft_zammad.upload_cache_add("form-1", str(f))
    assert exc.value.status_code == 413


def test_upload_cache_delete_one_item(draft_zammad: ZammadClient, draft_transport: Mock) -> None:
    """With item_id only that cached file is removed, not the whole cache of the form."""
    draft_transport.request.return_value = response({"success": True})
    assert draft_zammad.upload_cache_delete("form-1", item_id=5) == {"success": True}
    assert last_request(draft_transport)[:2] == ("DELETE", f"{URL}/upload_caches/form-1/items/5")


def test_upload_cache_delete(draft_zammad: ZammadClient, draft_transport: Mock) -> None:
    draft_transport.request.return_value = response({"success": True})
    assert draft_zammad.upload_cache_delete("form-1") == {"success": True}
    assert last_request(draft_transport)[:2] == ("DELETE", f"{URL}/upload_caches/form-1")
