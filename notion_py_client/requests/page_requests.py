"""Page creation and update request types.

Page作成・更新用のリクエストパラメータ型定義。
"""

from typing import Any, Literal

from pydantic import BaseModel, StrictBool, model_validator

from ..models.parent import DataSourceParent, NotionParent, PageParent
from .common import (
    IdRequest,
    PageCoverRequest,
    PageIconRequest,
    PagePositionRequest,
    PageTemplateRequest,
)
from .property_requests import PropertyRequest


class CreatePageParameters(BaseModel):
    """Page作成用パラメータ.

    Examples:
        >>> params = CreatePageParameters(
        ...     parent={"database_id": "xxx"},
        ...     properties={
        ...         "Name": {"title": [{"text": {"content": "My Page"}}]},
        ...         "Status": {"select": {"name": "In Progress"}},
        ...     }
        ... )
    """

    parent: NotionParent
    properties: dict[str, PropertyRequest]
    icon: PageIconRequest | None = None
    cover: PageCoverRequest | None = None
    template: PageTemplateRequest | None = None
    position: PagePositionRequest | None = None
    markdown: str | None = None
    content: list[Any] | None = None  # BlockObjectRequest
    children: list[Any] | None = None  # BlockObjectRequest
    allow_async: StrictBool | None = None

    @model_validator(mode="after")
    def validate_body_modes(self) -> "CreatePageParameters":
        if self.markdown is not None and (
            self.content is not None or self.children is not None
        ):
            raise ValueError("markdown cannot be used with content or children")
        if self.template is not None and (
            self.content is not None or self.children is not None
        ):
            raise ValueError("template cannot be used with content or children")
        if self.allow_async and self.markdown is None:
            raise ValueError("allow_async is only supported when markdown is provided")
        return self


class UpdatePageParameters(BaseModel):
    """Page更新用パラメータ.

    Examples:
        >>> params = UpdatePageParameters(
        ...     page_id="page-id-here",
        ...     properties={
        ...         "Status": {"select": {"name": "Done"}},
        ...         "Checkbox": {"checkbox": True},
        ...     }
        ... )
    """

    page_id: IdRequest
    properties: dict[str, PropertyRequest] | None = None
    icon: PageIconRequest | None = None
    cover: PageCoverRequest | None = None
    template: PageTemplateRequest | None = None
    erase_content: StrictBool | None = None
    is_locked: StrictBool | None = None
    in_trash: StrictBool | None = None


class MovePageParameters(BaseModel):
    """Move a page to a new parent (POST /pages/{page_id}/move).

    Examples:
        >>> params = MovePageParameters(
        ...     page_id="page-id-here",
        ...     parent={"type": "page_id", "page_id": "new-parent-id"},
        ... )
    """

    page_id: IdRequest
    parent: PageParent | DataSourceParent


class MarkdownContentUpdateRequest(BaseModel):
    """Search-and-replace operation for markdown page updates."""

    old_str: str
    new_str: str
    replace_all_matches: StrictBool | None = None


class UpdateContentMarkdownRequest(BaseModel):
    """Update markdown content using targeted replacements."""

    content_updates: list[MarkdownContentUpdateRequest]
    allow_deleting_content: StrictBool | None = None


class UpdateContentMarkdownCommand(BaseModel):
    """PATCH /pages/{page_id}/markdown with update_content."""

    type: Literal["update_content"] = "update_content"
    update_content: UpdateContentMarkdownRequest
    allow_async: StrictBool | None = None


class ReplaceContentMarkdownRequest(BaseModel):
    """Replace the entire page markdown content."""

    new_str: str
    allow_deleting_content: StrictBool | None = None


class ReplaceContentMarkdownCommand(BaseModel):
    """PATCH /pages/{page_id}/markdown with replace_content."""

    type: Literal["replace_content"] = "replace_content"
    replace_content: ReplaceContentMarkdownRequest
    allow_async: StrictBool | None = None


class MarkdownInsertEdgePositionRequest(BaseModel):
    """Insert markdown at the start or end of the page."""

    type: Literal["start", "end"]


class MarkdownInsertAnchorPositionRequest(BaseModel):
    """Insert markdown beside the block that ``anchor`` matches.

    ``after_content`` inserts after the block where the anchor ends, at that
    block's nesting level. ``before_content`` inserts before the block where
    the anchor starts. Both require ``markdown_version="v2"``.
    """

    type: Literal["after_content", "before_content"]
    anchor: str


MarkdownInsertPositionRequest = (
    MarkdownInsertEdgePositionRequest | MarkdownInsertAnchorPositionRequest
)


class InsertContentMarkdownRequest(BaseModel):
    """Insert markdown content into a page.

    ``after`` is the deprecated ellipsis selection (``"start text...end text"``).
    Use ``position`` with ``after_content`` instead. The API still accepts
    ``after`` on the current Notion-Version, and it cannot be combined with
    ``position``.
    """

    content: str
    position: MarkdownInsertPositionRequest | None = None
    after: str | None = None

    @model_validator(mode="after")
    def validate_insert_target(self) -> "InsertContentMarkdownRequest":
        if self.after is not None and self.position is not None:
            raise ValueError("insert_content.after cannot be used with position")
        return self


class InsertContentMarkdownCommand(BaseModel):
    """PATCH /pages/{page_id}/markdown with insert_content."""

    type: Literal["insert_content"] = "insert_content"
    insert_content: InsertContentMarkdownRequest
    allow_async: StrictBool | None = None
    markdown_version: Literal["v1", "v2"] | None = None

    @model_validator(mode="after")
    def validate_anchored_markdown_version(self) -> "InsertContentMarkdownCommand":
        position = self.insert_content.position
        if isinstance(position, MarkdownInsertAnchorPositionRequest) and (
            self.markdown_version != "v2"
        ):
            raise ValueError(
                "after_content and before_content positions require markdown_version 'v2'"
            )
        return self


class ReplaceContentRangeMarkdownRequest(BaseModel):
    """Legacy replace_content_range markdown command."""

    content: str
    content_range: str
    allow_deleting_content: StrictBool | None = None


class ReplaceContentRangeMarkdownCommand(BaseModel):
    """PATCH /pages/{page_id}/markdown with replace_content_range."""

    type: Literal["replace_content_range"] = "replace_content_range"
    replace_content_range: ReplaceContentRangeMarkdownRequest
    allow_async: StrictBool | None = None


PageMarkdownCommand = (
    UpdateContentMarkdownCommand
    | ReplaceContentMarkdownCommand
    | InsertContentMarkdownCommand
    | ReplaceContentRangeMarkdownCommand
)
