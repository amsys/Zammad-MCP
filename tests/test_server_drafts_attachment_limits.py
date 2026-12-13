"""Server tests for the attachment limits: the confined directory, symlinks and the size cap.

The client is a double; ``draft_pdf`` makes its directory the allowed one.
"""

from pathlib import Path
from typing import Any
from unittest.mock import Mock

import pytest

from mcp_zammad.server import DEFAULT_ATTACHMENT_MAX_BYTES
from tests.drafts_support import save_shared_draft_with


def test_attachments_disabled_without_dir(
    draft_tools: dict[str, Any], draft_client: Mock, draft_pdf: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ZAMMAD_ATTACHMENT_DIR")
    with pytest.raises(ValueError, match="ZAMMAD_ATTACHMENT_DIR is not set"):
        save_shared_draft_with(draft_tools, draft_pdf)
    draft_client.upload_cache_add.assert_not_called()
    draft_client.save_ticket_shared_draft.assert_not_called()


def test_attachment_outside_dir_rejected(
    draft_tools: dict[str, Any],
    draft_client: Mock,
    draft_pdf: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    monkeypatch.setenv("ZAMMAD_ATTACHMENT_DIR", str(allowed))
    with pytest.raises(ValueError, match="outside"):
        save_shared_draft_with(draft_tools, draft_pdf)
    draft_client.upload_cache_add.assert_not_called()


def test_attachment_symlink_escape_rejected(
    draft_tools: dict[str, Any],
    draft_client: Mock,
    draft_pdf: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    link = allowed / "innocent.pdf"
    link.symlink_to(draft_pdf)
    monkeypatch.setenv("ZAMMAD_ATTACHMENT_DIR", str(allowed))
    with pytest.raises(ValueError, match="outside"):
        save_shared_draft_with(draft_tools, link)
    draft_client.upload_cache_add.assert_not_called()


def test_attachment_inside_dir_uploads_resolved_path(
    draft_tools: dict[str, Any], draft_client: Mock, draft_pdf: Path
) -> None:
    draft_client.save_ticket_shared_draft.return_value = {"shared_draft_id": 9}
    assert save_shared_draft_with(draft_tools, draft_pdf)["attachments"] == 1
    assert draft_client.upload_cache_add.call_args.args[1] == str(draft_pdf.resolve())


def test_attachment_over_default_cap_rejected_before_upload(
    draft_tools: dict[str, Any], draft_client: Mock, draft_pdf: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("mcp_zammad.server.DEFAULT_ATTACHMENT_MAX_BYTES", 5)
    with pytest.raises(ValueError, match="exceeds"):
        save_shared_draft_with(draft_tools, draft_pdf)
    draft_client.upload_cache_add.assert_not_called()


def test_attachment_cap_from_env(
    draft_tools: dict[str, Any], draft_client: Mock, draft_pdf: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ZAMMAD_ATTACHMENT_MAX_BYTES", "5")
    with pytest.raises(ValueError, match="ZAMMAD_ATTACHMENT_MAX_BYTES"):
        save_shared_draft_with(draft_tools, draft_pdf)
    monkeypatch.setenv("ZAMMAD_ATTACHMENT_MAX_BYTES", "lots")
    with pytest.raises(ValueError, match="ZAMMAD_ATTACHMENT_MAX_BYTES"):
        save_shared_draft_with(draft_tools, draft_pdf)
    draft_client.upload_cache_add.assert_not_called()


def test_attachment_cap_of_zero_rejected(
    draft_tools: dict[str, Any], draft_client: Mock, draft_pdf: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ZAMMAD_ATTACHMENT_MAX_BYTES", "0")
    with pytest.raises(ValueError, match="positive integer"):
        save_shared_draft_with(draft_tools, draft_pdf)
    draft_client.upload_cache_add.assert_not_called()


def test_attachment_dir_that_is_a_file_rejected(
    draft_tools: dict[str, Any], draft_client: Mock, draft_pdf: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ZAMMAD_ATTACHMENT_DIR", str(draft_pdf))
    with pytest.raises(ValueError, match="not a directory"):
        save_shared_draft_with(draft_tools, draft_pdf)
    draft_client.upload_cache_add.assert_not_called()


def test_default_attachment_cap_is_10_mib() -> None:
    assert DEFAULT_ATTACHMENT_MAX_BYTES == 10485760
