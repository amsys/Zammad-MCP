"""Parameter models of the draft tools.

No model here describes a send, or the creation of a ticket or an article.
"""

import os
from typing import Annotated, Literal

from pydantic import AfterValidator, Field

from .models import StrictBaseModel

MAX_DRAFT_ATTACHMENTS = 10


def _absolute_paths(paths: list[str]) -> list[str]:
    """Reject relative attachment paths; the server reads local files and must not guess a directory.

    Args:
        paths: Attachment paths of the caller.

    Returns:
        The paths, unchanged.

    Raises:
        ValueError: A path is not absolute.
    """
    for path in paths:
        if not os.path.isabs(path):
            msg = f"attachment path must be absolute: {path}"
            raise ValueError(msg)
    return paths


DraftAttachmentPaths = Annotated[
    list[str],
    Field(
        max_length=MAX_DRAFT_ATTACHMENTS,
        description="Absolute paths inside ZAMMAD_ATTACHMENT_DIR (size-capped); each is uploaded to Zammad's upload cache first",
    ),
    AfterValidator(_absolute_paths),
]


BodyContentType = Annotated[
    Literal["text/html", "text/plain"], Field(description="text/plain is escaped to HTML before it is stored")
]


class DraftTicketIdParams(StrictBaseModel):
    """Parameters that name one existing ticket, for the tools that take nothing else."""

    ticket_id: int = Field(gt=0, description="Internal ticket ID (NOT the display number)")


class TicketSharedDraftWriteParams(DraftTicketIdParams):
    """Parameters for saving (replacing) the shared draft of a ticket. Never sends."""

    body: str = Field(min_length=1, description="Draft text")
    content_type: BodyContentType = "text/plain"
    type: Literal["email", "note"] = Field(default="email", description="Article type of the reply form")
    internal: bool = Field(default=False, description="Internal note (agents only)")
    to: str | None = Field(default=None, description="Recipient(s) for an email draft")
    cc: str | None = Field(default=None, description="CC recipient(s)")
    subject: str | None = Field(default=None, description="Subject for an email draft")
    attachments: DraftAttachmentPaths = Field(default=[])


class NewTicketDraftListParams(StrictBaseModel):
    """Parameters for listing new-ticket shared drafts."""

    group: str | None = Field(default=None, description="Group name or ID; only drafts of this group")


class NewTicketDraftIdParams(StrictBaseModel):
    """Parameters for reading or deleting one new-ticket shared draft."""

    draft_id: int = Field(gt=0, description="Shared draft ID")


class NewTicketDraftWriteParams(StrictBaseModel):
    """Parameters for saving a shared draft on the new-ticket screen. Never creates a ticket."""

    name: str = Field(min_length=1, description="Draft name shown in the draft list")
    group: str = Field(min_length=1, description="Group name or ID")
    title: str | None = Field(default=None, description="Ticket title")
    customer: str | None = Field(default=None, description="Customer email or user ID")
    to: str | None = Field(default=None, description="Recipient(s) for an email-out draft")
    cc: str | None = Field(default=None, description="CC recipient(s)")
    subject: str | None = Field(default=None, description="Article subject")
    body: str | None = Field(default=None, description="Article text")
    content_type: BodyContentType = "text/plain"
    article_type: Literal["email-out", "phone-in", "note"] = Field(
        default="email-out", description="Kind of ticket the form is set to (the form's sender type)"
    )
    attachments: DraftAttachmentPaths = Field(default=[])
    draft_id: int | None = Field(default=None, gt=0, description="Update this draft instead of creating one")


class ReplyInProgressSaveParams(DraftTicketIdParams):
    """Parameters for writing the reply in progress (taskbar draft) of the current user. Never sends."""

    body: str = Field(min_length=1, description="Reply text")
    content_type: BodyContentType = "text/plain"
    to: str | None = Field(default=None, description="Recipient(s)")
    cc: str | None = Field(default=None, description="CC recipient(s)")
    subject: str | None = Field(default=None, description="Subject")
    type: Literal["email", "note"] | None = Field(
        default=None, description="Article type; kept from the existing reply box when omitted (a new one is email)"
    )
    internal: bool | None = Field(
        default=None,
        description="Internal note flag; kept from the existing reply box when omitted (a new one is false)",
    )
    reply_to_article_id: int | None = Field(
        default=None,
        gt=0,
        description="Email article this reply answers; to, cc, subject and threading are filled from it. "
        "Omitted: the latest customer email of the ticket",
    )
    attachments: DraftAttachmentPaths = Field(
        default=[],
        description="Absolute paths inside ZAMMAD_ATTACHMENT_DIR (size-capped); uploaded first, then added to the reply box",
    )
