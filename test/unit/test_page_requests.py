"""Unit tests for page request models."""

import pytest

from notion_py_client.requests.page_requests import (
    CreatePageParameters,
    InsertContentMarkdownCommand,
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

    def test_insert_content_serializes_after_content_position(self):
        command = InsertContentMarkdownCommand(
            markdown_version="v2",
            insert_content={
                "content": "- [ ] Send the launch email",
                "position": {
                    "type": "after_content",
                    "anchor": "## Action items",
                },
            },
        )

        payload = command.model_dump(exclude_none=True, by_alias=True)

        assert payload == {
            "type": "insert_content",
            "markdown_version": "v2",
            "insert_content": {
                "content": "- [ ] Send the launch email",
                "position": {
                    "type": "after_content",
                    "anchor": "## Action items",
                },
            },
        }

    def test_insert_content_serializes_before_content_position(self):
        command = InsertContentMarkdownCommand(
            markdown_version="v2",
            insert_content={
                "content": "## Context",
                "position": {
                    "type": "before_content",
                    "anchor": "## Action items",
                },
            },
        )

        payload = command.model_dump(exclude_none=True, by_alias=True)

        assert payload["insert_content"]["position"] == {
            "type": "before_content",
            "anchor": "## Action items",
        }
        assert payload["markdown_version"] == "v2"

    def test_anchored_insert_requires_markdown_version_v2(self):
        with pytest.raises(ValueError, match="require markdown_version 'v2'"):
            InsertContentMarkdownCommand(
                insert_content={
                    "content": "## Section",
                    "position": {
                        "type": "before_content",
                        "anchor": "## Action items",
                    },
                }
            )

        with pytest.raises(ValueError, match="require markdown_version 'v2'"):
            InsertContentMarkdownCommand(
                markdown_version="v1",
                insert_content={
                    "content": "## Section",
                    "position": {
                        "type": "after_content",
                        "anchor": "## Action items",
                    },
                },
            )

    def test_anchored_insert_rejects_missing_anchor(self):
        with pytest.raises(ValueError):
            InsertContentMarkdownCommand(
                markdown_version="v2",
                insert_content={
                    "content": "## Section",
                    "position": {"type": "after_content"},
                },
            )

    def test_insert_content_still_serializes_deprecated_after(self):
        command = InsertContentMarkdownCommand(
            insert_content={
                "content": "## Section",
                "after": "Existing heading...closing line",
            }
        )

        payload = command.model_dump(exclude_none=True, by_alias=True)

        assert payload["insert_content"]["after"] == "Existing heading...closing line"
        assert "position" not in payload["insert_content"]
        assert "markdown_version" not in payload

    def test_template_cannot_mix_with_children(self):
        with pytest.raises(ValueError, match="template cannot be used"):
            CreatePageParameters(
                parent={"type": "data_source_id", "data_source_id": "ds_123"},
                properties={},
                template={"type": "default"},
                children=[{"object": "block", "type": "paragraph", "paragraph": {}}],
            )
