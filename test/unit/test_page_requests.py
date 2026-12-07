"""Unit tests for page request models."""

import pytest

from notion_py_client.requests.page_requests import (
    CreatePageParameters,
    InsertContentMarkdownCommand,
    MovePageParameters,
    UpdatePageParameters,
)


class TestUpdatePageParameters:
    """Test page update parameters."""

    def test_in_trash_serializes(self):
        params = UpdatePageParameters(page_id="page_123", in_trash=True)

        payload = params.model_dump(exclude_none=True, by_alias=True)

        assert payload["in_trash"] is True

    def test_template_and_erase_content_serialize(self):
        params = UpdatePageParameters(
            page_id="page_123",
            template={"type": "default", "timezone": "Asia/Tokyo"},
            erase_content=True,
        )

        payload = params.model_dump(exclude_none=True, by_alias=True)

        assert payload["template"]["type"] == "default"
        assert payload["template"]["timezone"] == "Asia/Tokyo"
        assert payload["erase_content"] is True


class TestMovePageParameters:
    """Test move page parameters."""

    def test_missing_properties_serializes(self):
        params = MovePageParameters(
            page_id="page_123",
            parent={"type": "data_source_id", "data_source_id": "ds_123"},
            missing_properties="omit",
        )

        payload = params.model_dump(exclude_none=True, by_alias=True)

        assert payload["missing_properties"] == "omit"


class TestCreatePageParameters:
    """Test page create parameters."""

    def test_markdown_mode_serializes(self):
        params = CreatePageParameters(
            parent={"type": "page_id", "page_id": "page_123"},
            properties={},
            markdown="# Heading\n\nBody",
            position={"type": "page_end"},
        )

        payload = params.model_dump(exclude_none=True, by_alias=True)

        assert payload["markdown"] == "# Heading\n\nBody"
        assert payload["position"]["type"] == "page_end"

    def test_template_serializes(self):
        params = CreatePageParameters(
            parent={"type": "data_source_id", "data_source_id": "ds_123"},
            properties={},
            template={
                "type": "template_id",
                "template_id": "template_123",
                "timezone": "America/New_York",
            },
        )

        payload = params.model_dump(exclude_none=True, by_alias=True)

        assert payload["template"]["template_id"] == "template_123"
        assert payload["template"]["timezone"] == "America/New_York"

    def test_markdown_cannot_mix_with_children(self):
        with pytest.raises(ValueError, match="markdown cannot be used"):
            CreatePageParameters(
                parent={"type": "page_id", "page_id": "page_123"},
                properties={},
                markdown="# Heading",
                children=[{"object": "block", "type": "paragraph", "paragraph": {}}],
            )


class TestPageMarkdownCommands:
    """Test page markdown command payloads."""

    def test_insert_content_serializes_position(self):
        command = InsertContentMarkdownCommand(
            insert_content={
                "content": "## Prepended section",
                "position": {"type": "start"},
            }
        )

        payload = command.model_dump(exclude_none=True, by_alias=True)

        assert payload == {
            "type": "insert_content",
            "insert_content": {
                "content": "## Prepended section",
                "position": {"type": "start"},
            },
        }

    def test_insert_content_serializes_end_position(self):
        command = InsertContentMarkdownCommand(
            insert_content={
                "content": "## Closing section",
                "position": {"type": "end"},
            }
        )

        payload = command.model_dump(exclude_none=True, by_alias=True)

        assert payload["insert_content"]["position"] == {"type": "end"}

    def test_insert_content_rejects_position_and_after(self):
        with pytest.raises(ValueError, match="after cannot be used with position"):
            InsertContentMarkdownCommand(
                insert_content={
                    "content": "## Section",
                    "position": {"type": "start"},
                    "after": "Existing section",
                }
            )

    def test_insert_content_rejects_unknown_position_type(self):
        with pytest.raises(ValueError):
            InsertContentMarkdownCommand(
                insert_content={
                    "content": "## Section",
                    "position": {"type": "after_block"},
                }
            )

    def test_insert_content_serializes_after_content_anchor(self):
        command = InsertContentMarkdownCommand(
            insert_content={
                "content": "- [ ] Send the launch email",
                "position": {
                    "type": "after_content",
                    "anchor": "## Action items",
                },
            }
        )

        payload = command.model_dump(exclude_none=True, by_alias=True)

        assert payload["insert_content"]["position"] == {
            "type": "after_content",
            "anchor": "## Action items",
        }

    def test_insert_content_requires_anchor_for_anchored_positions(self):
        with pytest.raises(ValueError, match="anchor is required"):
            InsertContentMarkdownCommand(
                insert_content={
                    "content": "## Section",
                    "position": {"type": "before_content"},
                }
            )

    def test_insert_content_rejects_anchor_on_edge_position(self):
        with pytest.raises(ValueError, match="anchor is only valid"):
            InsertContentMarkdownCommand(
                insert_content={
                    "content": "## Section",
                    "position": {"type": "start", "anchor": "## Action items"},
                }
            )

    def test_template_cannot_mix_with_children(self):
        with pytest.raises(ValueError, match="template cannot be used"):
            CreatePageParameters(
                parent={"type": "data_source_id", "data_source_id": "ds_123"},
                properties={},
                template={"type": "default"},
                children=[{"object": "block", "type": "paragraph", "paragraph": {}}],
            )
