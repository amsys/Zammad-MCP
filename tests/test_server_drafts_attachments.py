"""Server tests for draft attachments: upload order, form id reuse and merge, and path checks.

The client is a double; the files live in the ``draft_pdf`` directory.
"""

import uuid
from pathlib import Path
from typing import Any
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from tests.drafts_support import open_reply_box


def test_save_ticket_shared_draft_uploads_before_draft_write(
    draft_tools: dict[str, Any], draft_client: Mock, draft_pdf: Path
) -> None:
    draft_client.save_ticket_shared_draft.return_value = {"shared_draft_id": 9}
    order = Mock()
    order.attach_mock(draft_client.upload_cache_add, "upload")
    order.attach_mock(draft_client.save_ticket_shared_draft, "save")
    result = draft_tools["zammad_save_ticket_shared_draft"](ticket_id=7, body="hi", attachments=[str(draft_pdf)])
    assert [c[0] for c in order.mock_calls] == ["upload", "save"]
    form_id = draft_client.upload_cache_add.call_args.args[0]
    assert draft_client.upload_cache_add.call_args.args[1] == str(draft_pdf)
    assert draft_client.save_ticket_shared_draft.call_args.kwargs["form_id"] == form_id
    assert draft_client.save_ticket_shared_draft.call_args.args[1]["form_id"] == form_id
    assert result["attachments"] == 1


def test_save_ticket_shared_draft_missing_file_writes_nothing(
    draft_tools: dict[str, Any], draft_client: Mock, draft_pdf: Path
) -> None:
    paths = [str(draft_pdf), str(draft_pdf) + ".nope"]
    with pytest.raises(ValueError, match="not found"):
        draft_tools["zammad_save_ticket_shared_draft"](ticket_id=7, body="hi", attachments=paths)
    draft_client.upload_cache_add.assert_not_called()
    draft_client.save_ticket_shared_draft.assert_not_called()


def test_relative_attachment_path_rejected(draft_tools: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        draft_tools["zammad_save_ticket_shared_draft"](ticket_id=7, body="hi", attachments=["offer.pdf"])


def test_save_new_ticket_draft_updates_with_attachment_upload_first(
    draft_tools: dict[str, Any], draft_client: Mock, draft_pdf: Path
) -> None:
    draft_client.update_new_ticket_draft.return_value = {"shared_draft_id": 6}
    order = Mock()
    order.attach_mock(draft_client.upload_cache_add, "upload")
    order.attach_mock(draft_client.update_new_ticket_draft, "update")
    result = draft_tools["zammad_save_new_ticket_draft"](name="n", group="2", attachments=[str(draft_pdf)], draft_id=6)
    assert [c[0] for c in order.mock_calls] == ["upload", "update"]
    assert draft_client.update_new_ticket_draft.call_args.args[0] == 6
    form_id = draft_client.upload_cache_add.call_args.args[0]
    assert draft_client.update_new_ticket_draft.call_args.kwargs["form_id"] == form_id
    draft_client.create_new_ticket_draft.assert_not_called()
    assert result["attachments"] == 1


def test_reply_attachments_upload_before_taskbar_write(
    draft_tools: dict[str, Any], draft_client: Mock, draft_pdf: Path
) -> None:
    open_reply_box(draft_client, None)
    order = Mock()
    order.attach_mock(draft_client.upload_cache_add, "upload")
    order.attach_mock(draft_client.update_taskbar, "write")
    draft_tools["zammad_save_reply_in_progress"](ticket_id=7, body="x", attachments=[str(draft_pdf)])
    assert [c[0] for c in order.mock_calls] == ["upload", "write"]


def test_reply_attachments_reuse_existing_form_id_and_merge(
    draft_tools: dict[str, Any], draft_client: Mock, draft_pdf: Path
) -> None:
    old = {"id": 5, "filename": "old.pdf"}
    open_reply_box(draft_client, {"form_id": "abc", "attachments": [old]})
    draft_tools["zammad_save_reply_in_progress"](ticket_id=7, body="x", attachments=[str(draft_pdf)])
    assert draft_client.upload_cache_add.call_args.args[0] == "abc"
    article = draft_client.update_taskbar.call_args.args[1]["state"]["article"]
    assert article["form_id"] == "abc"
    assert article["attachments"] == [old, {"id": 1, "filename": draft_pdf.name}]


def test_reply_attachments_new_uuid_when_no_form_id(
    draft_tools: dict[str, Any], draft_client: Mock, draft_pdf: Path
) -> None:
    draft_client.list_taskbar.return_value = []
    draft_client.create_taskbar.return_value = {"id": 3}
    draft_tools["zammad_save_reply_in_progress"](ticket_id=7, body="x", attachments=[str(draft_pdf)])
    form_id = draft_client.upload_cache_add.call_args.args[0]
    assert uuid.UUID(form_id).version == 4
    article = draft_client.create_taskbar.call_args.args[0]["state"]["article"]
    assert article["form_id"] == form_id
    assert article["attachments"] == [{"id": 1, "filename": draft_pdf.name}]


def test_reply_without_attachments_has_no_form_id(draft_tools: dict[str, Any], draft_client: Mock) -> None:
    open_reply_box(draft_client, {"cc": "k@example.com"})
    draft_tools["zammad_save_reply_in_progress"](ticket_id=7, body="x")
    draft_client.upload_cache_add.assert_not_called()
    article = draft_client.update_taskbar.call_args.args[1]["state"]["article"]
    assert article == {"cc": "k@example.com", "body": "x"}
