"""Server tests for the upload cache cleanup after a failed upload or draft write.

The client is a double; only the files uploaded in the failed call are removed.
"""

from pathlib import Path
from typing import Any
from unittest.mock import Mock

import pytest

from tests.drafts_support import open_reply_box, save_shared_draft_with


def test_second_upload_failure_deletes_first_item(
    draft_tools: dict[str, Any], draft_client: Mock, draft_pdf: Path, tmp_path: Path
) -> None:
    other = tmp_path / "b.pdf"
    other.write_bytes(b"%PDF-1.4 b")
    draft_client.upload_cache_add.side_effect = [{"id": 11, "filename": "offer.pdf"}, RuntimeError("boom")]
    with pytest.raises(RuntimeError, match="boom"):
        save_shared_draft_with(draft_tools, draft_pdf, other)
    form_id = draft_client.upload_cache_add.call_args_list[0].args[0]
    draft_client.upload_cache_delete.assert_called_once_with(form_id, item_id=11)
    draft_client.save_ticket_shared_draft.assert_not_called()


def test_draft_write_failure_deletes_uploaded_items(
    draft_tools: dict[str, Any], draft_client: Mock, draft_pdf: Path
) -> None:
    draft_client.upload_cache_add.side_effect = None
    draft_client.upload_cache_add.return_value = {"id": 12, "filename": "offer.pdf"}
    draft_client.save_ticket_shared_draft.side_effect = RuntimeError("write failed")
    with pytest.raises(RuntimeError, match="write failed"):
        save_shared_draft_with(draft_tools, draft_pdf)
    form_id = draft_client.upload_cache_add.call_args.args[0]
    draft_client.upload_cache_delete.assert_called_once_with(form_id, item_id=12)


def test_reply_taskbar_failure_deletes_only_new_items(
    draft_tools: dict[str, Any], draft_client: Mock, draft_pdf: Path
) -> None:
    old = {"id": 5, "filename": "old.pdf"}
    open_reply_box(draft_client, {"form_id": "abc", "attachments": [old]})
    draft_client.update_taskbar.side_effect = RuntimeError("taskbar down")
    with pytest.raises(RuntimeError, match="taskbar down"):
        draft_tools["zammad_save_reply_in_progress"](ticket_id=7, body="x", attachments=[str(draft_pdf)])
    draft_client.upload_cache_delete.assert_called_once_with("abc", item_id=1)


def test_cleanup_never_empties_the_whole_cache(
    draft_tools: dict[str, Any], draft_client: Mock, draft_pdf: Path
) -> None:
    open_reply_box(draft_client, {"form_id": "abc", "attachments": [{"id": 5, "filename": "old.pdf"}]})
    draft_client.upload_cache_add.side_effect = None
    draft_client.upload_cache_add.return_value = {"id": None}
    draft_client.update_taskbar.side_effect = RuntimeError("taskbar down")
    with pytest.raises(RuntimeError, match="taskbar down"):
        draft_tools["zammad_save_reply_in_progress"](ticket_id=7, body="x", attachments=[str(draft_pdf)])
    draft_client.upload_cache_delete.assert_not_called()


def test_cleanup_failure_does_not_mask_original_error(
    draft_tools: dict[str, Any], draft_client: Mock, draft_pdf: Path
) -> None:
    draft_client.save_ticket_shared_draft.side_effect = RuntimeError("write failed")
    draft_client.upload_cache_delete.side_effect = RuntimeError("cleanup failed")
    with pytest.raises(RuntimeError, match="write failed"):
        save_shared_draft_with(draft_tools, draft_pdf)
    draft_client.upload_cache_delete.assert_called_once()
