# Data Sources API

Data sources contain actual data (pages) and schema (properties). They are equivalent to databases in the old Notion API.

## Overview

The Data Sources API provides methods to:

- Query pages (data rows) with filters and sorting
- Retrieve schema (property configurations)
- Create new data sources in existing databases
- Update schema and settings

## Methods

### query

Query pages from a data source.

```python
async def query(
    *,
    data_source_id: str,
    filter: FilterCondition | None = None,
    sorts: list[DatabaseQuerySort] | None = None,
    start_cursor: str | None = None,
    page_size: int | None = None,
    archive_status: Literal["active", "archived", "all"] | None = None,
    auth: AuthParam | None = None
) -> QueryDataSourceResponse
```

**Parameters**:

- `data_source_id` (str): Data source ID
- `filter` (optional): Filter conditions (`FilterCondition`)
- `sorts` (optional): Sort criteria (`list[DatabaseQuerySort]`)
- `start_cursor` (optional): Pagination cursor
- `page_size` (optional): Results per page (max 100)
- `archive_status` (optional): `active` (default), `archived`, or `all`. Applied before filters, sorts, and pagination. Trashed pages stay excluded. Use the same value on every page of a paginated query.

**Returns**: `QueryDataSourceResponse` with:

- `results`: List of `NotionPage` or `PartialPage`
- `has_more`: Whether more results exist
- `next_cursor`: Cursor for next page
- `request_status`: Present when Notion reports an incomplete result set, such as `query_result_limit_reached`

**Example**:

```python
from notion_py_client import NotionAsyncClient
from notion_py_client.filters import FilterCondition, create_and_filter
from notion_py_client.api_types import DatabaseQuerySort
from notion_py_client.responses.page import NotionPage

async with NotionAsyncClient(auth="secret_xxx") as client:
    # Basic query
    response = await client.dataSources.query(
        data_source_id="ds_abc123",
        page_size=50
    )

    for page in response.results:
        print(f"Page: {page.id}")

    # With filter (type-safe helpers)
    response = await client.dataSources.query(
        data_source_id="ds_abc123",
        filter=create_and_filter(
            {"property": "Status", "status": {"equals": "Done"}},
            {"timestamp": "created_time", "created_time": {"past_week": {}}},
        )
    )

    # With sorting
    response = await client.dataSources.query(
        data_source_id="ds_abc123",
        sorts=[{"property": "Created", "direction": "descending"}]
    )

    # Include archived pages as well as active pages
    response = await client.dataSources.query(
        data_source_id="ds_abc123",
        archive_status="all",
    )
    for page in response.results:
        if isinstance(page, NotionPage):
            print(page.id, page.is_archived)
```

### retrieve

Retrieve a data source with its schema.

```python
async def retrieve(
    *,
    data_source_id: str,
    auth: AuthParam | None = None
) -> DataSource
```

**Parameters**:

- `data_source_id` (str): Data source ID

**Returns**: `DataSource` object with properties schema

**Example**:

```python
async with NotionAsyncClient(auth="secret_xxx") as client:
    ds = await client.dataSources.retrieve(
        data_source_id="ds_abc123"
    )

    # Access schema
    for name, config in ds.properties.items():
        print(f"{name}: {config.type}")

        if config.type == "select":
            print(f"  Options: {[opt.name for opt in config.select.options]}")
```

### create

Create a new data source in an existing database.

```python
async def create(
    *,
    parent: dict[str, Any],
    title: list[dict[str, Any]] | None = None,
    properties: dict[str, Any],
    auth: AuthParam | None = None
) -> DataSource
```

**Parameters**:

- `parent`: Parent database (`{"type": "database_id", "database_id": "..."}`)
- `title` (optional): Data source title
- `properties`: Schema definition

**Returns**: Created `DataSource`

**Example**:

```python
async with NotionAsyncClient(auth="secret_xxx") as client:
    ds = await client.dataSources.create(
        parent={
            "type": "database_id",
            "database_id": "db_abc123"
        },
        title=[
            {"type": "text", "text": {"content": "Q4 Data"}}
        ],
        properties={
            "Task": {"title": {}},
            "Priority": {
                "select": {
                    "options": [
                        {"name": "High", "color": "red"},
                        {"name": "Medium", "color": "yellow"},
                        {"name": "Low", "color": "gray"}
                    ]
                }
            },
            "Assignee": {"people": {}}
        }
    )

    print(f"Created data source: {ds.id}")
```

### update

Update data source schema or title.

```python
async def update(
    *,
    data_source_id: str,
    title: list[dict[str, Any]] | None = None,
    properties: dict[str, Any] | None = None,
    auth: AuthParam | None = None
) -> DataSource
```

**Parameters**:

- `data_source_id` (str): Data source ID
- `title` (optional): New title
- `properties` (optional): Properties to add/update/delete

**Note**: To delete a property, set it to `None`

**Returns**: Updated `DataSource`

**Example**:

```python
async with NotionAsyncClient(auth="secret_xxx") as client:
    # Add new property
    ds = await client.dataSources.update(
        data_source_id="ds_abc123",
        properties={
            "Deadline": {"date": {}}
        }
    )

    # Remove property
    ds = await client.dataSources.update(
        data_source_id="ds_abc123",
        properties={
            "Old Field": None
        }
    )

    # Update select options
    ds = await client.dataSources.update(
        data_source_id="ds_abc123",
        properties={
            "Status": {
                "select": {
                    "options": [
                        {"name": "Todo", "color": "gray"},
                        {"name": "Done", "color": "green"}
                    ]
                }
            }
        }
    )
```

## Filtering

### Type-Safe Filters

Use filter builders for type safety (TypedDict + helpers):

```python
from notion_py_client.filters import create_and_filter

# Combine filters
filter_dict = create_and_filter(
    {"property": "Status", "status": {"equals": "In Progress"}},
    {"property": "Due Date", "date": {"on_or_before": "2025-12-31"}},
)

# Use in query
response = await client.dataSources.query(
    data_source_id="ds_abc123",
    filter=filter_dict
)
```

### Raw Filter Format

Alternatively, use raw dictionaries:

```python
# Property filter
filter = {
    "property": "Status",
    "select": {"equals": "Done"}
}

# Compound filter
filter = {
    "and": [
        {"property": "Status", "select": {"equals": "In Progress"}},
        {"property": "Priority", "select": {"equals": "High"}}
    ]
}
```

## Sorting

```python
# Single sort
response = await client.dataSources.query(
    data_source_id="ds_abc123",
    sorts=[
        {"property": "Created", "direction": "descending"}
    ]
)

# Multiple sorts
response = await client.dataSources.query(
    data_source_id="ds_abc123",
    sorts=[
        {"property": "Priority", "direction": "ascending"},
        {"property": "Created", "direction": "descending"}
    ]
)

# Sort by timestamp
response = await client.dataSources.query(
    data_source_id="ds_abc123",
    sorts=[
        {"timestamp": "last_edited_time", "direction": "descending"}
    ]
)
```

## Pagination

```python
async with NotionAsyncClient(auth="secret_xxx") as client:
    all_pages = []
    cursor = None

    while True:
        response = await client.dataSources.query(
            data_source_id="ds_abc123",
            start_cursor=cursor,
            page_size=100
        )

        all_pages.extend(response.results)

        if not response.has_more:
            break

        cursor = response.next_cursor

    print(f"Total pages: {len(all_pages)}")
```

> Tip: Use pagination helpers

You can avoid manual cursor handling using `iterate_paginated_api` or collect all results at once with `collect_paginated_api`.

```python
from notion_py_client.utils import iterate_paginated_api, collect_paginated_api

# Iterate
async for page in iterate_paginated_api(
    client.dataSources.query,
    {"data_source_id": "ds_abc123", "page_size": 100},
):
    print(page.id)

# Collect
all_pages = await collect_paginated_api(
    client.dataSources.query,
    {"data_source_id": "ds_abc123", "page_size": 100},
)
```

## Property Types

Common property configurations:

```python
properties = {
    # Text
    "Title": {"title": {}},
    "Description": {"rich_text": {}},

    # Number
    "Price": {"number": {"format": "dollar"}},

    # Select
    "Status": {
        "select": {
            "options": [
                {"name": "Todo", "color": "gray"},
                {"name": "Done", "color": "green"}
            ]
        }
    },

    # Multi-select
    "Tags": {
        "multi_select": {
            "options": [
                {"name": "Important", "color": "red"},
                {"name": "Review", "color": "blue"}
            ]
        }
    },

    # Date
    "Due Date": {"date": {}},

    # People
    "Assignee": {"people": {}},

    # Files
    "Attachments": {"files": {}},

    # Checkbox
    "Done": {"checkbox": {}},

    # URL
    "Website": {"url": {}},

    # Email
    "Contact": {"email": {}},

    # Phone
    "Phone": {"phone_number": {}},

    # Relation
    "Related Tasks": {
        "relation": {
            "database_id": "db_other",
            "type": "dual_property",
            "dual_property": {"synced_property_name": "Back Reference"}
        }
    },

    # Rollup
    "Total Cost": {
        "rollup": {
            "relation_property_name": "Related Items",
            "rollup_property_name": "Price",
            "function": "sum"
        }
    },
}
```

## Type Reference

```python
from notion_py_client.responses.datasource import DataSource

# Data source object
data_source: DataSource = {
    "object": "data_source",
    "id": "ds_abc123",
    "name": "Main Data",
    "properties": {
        "Name": {
            "id": "title",
            "type": "title",
            "title": {}
        },
        "Status": {
            "id": "abc123",
            "type": "select",
            "select": {
                "options": [...]
            }
        }
    }
}
```

## Related

- [Databases API](databases.md) - Manage database containers
- [Pages API](pages.md) - Create and update pages
- [Filters](../types/filters.md) - Filter type reference
