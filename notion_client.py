"""
notion_client.py — Notion API integration for the YouTube Content Pipeline

Adds a full ContentPackage to a Notion database as a structured page
with proper blocks: callouts, toggles, code blocks, and bulleted lists.

Notion API reference: https://developers.notion.com/reference
"""

import os
import json
import logging
from typing import Optional
import requests
from dotenv import load_dotenv

from pipeline import ContentPackage

load_dotenv()

logger = logging.getLogger(__name__)

NOTION_API_VERSION = "2022-06-28"
NOTION_BASE_URL = "https://api.notion.com/v1"


class NotionContentClient:
    """
    Adds YouTube content packages to a Notion database.

    The database must exist with these properties:
    - Name (title)
    - Status (select: Draft, In Progress, Published)
    - Topic (rich_text)
    - Audience (rich_text)
    - Best Title (rich_text)
    - Tags (multi_select)
    - Video Length (number)
    - Created (date)

    Usage:
        client = NotionContentClient()
        page_url = client.add_content_package(package)
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        database_id: Optional[str] = None,
    ):
        """
        Initialize the Notion client.

        Args:
            api_key: Notion integration token. Defaults to NOTION_API_KEY env var.
            database_id: Notion database ID. Defaults to NOTION_DATABASE_ID env var.
        """
        self.api_key = api_key or os.getenv("NOTION_API_KEY")
        self.database_id = database_id or os.getenv("NOTION_DATABASE_ID")

        if not self.api_key:
            raise ValueError(
                "NOTION_API_KEY is required. Create an integration at https://www.notion.so/my-integrations"
            )
        if not self.database_id:
            raise ValueError(
                "NOTION_DATABASE_ID is required. Share your Notion database with the integration."
            )

        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Notion-Version": NOTION_API_VERSION,
        }

    def _post(self, endpoint: str, body: dict) -> dict:
        """Make a POST request to the Notion API."""
        url = f"{NOTION_BASE_URL}/{endpoint}"
        response = requests.post(url, headers=self.headers, json=body, timeout=30)

        if not response.ok:
            logger.error("Notion API error %d: %s", response.status_code, response.text[:500])
            response.raise_for_status()

        return response.json()

    def add_content_package(self, package: ContentPackage) -> str:
        """
        Add a ContentPackage to the Notion database as a full structured page.

        Args:
            package: The ContentPackage to add.

        Returns:
            URL of the created Notion page.
        """
        # Build page properties (database fields)
        properties = self._build_properties(package)

        # Build page content blocks
        children = self._build_blocks(package)

        body = {
            "parent": {"database_id": self.database_id},
            "properties": properties,
            "children": children,
        }

        result = self._post("pages", body)
        page_url = result.get("url", "")
        logger.info("Created Notion page: %s", page_url)
        return page_url

    def _build_properties(self, package: ContentPackage) -> dict:
        """Build the Notion database properties for the content package."""
        # Tags as multi_select (max 30 chars each, Notion limit)
        tag_options = [{"name": t[:30]} for t in package.tags[:20]]

        return {
            "Name": {
                "title": [{"text": {"content": package.best_title[:2000]}}]
            },
            "Status": {
                "select": {"name": "Draft"}
            },
            "Topic": {
                "rich_text": [{"text": {"content": package.topic[:2000]}}]
            },
            "Audience": {
                "rich_text": [{"text": {"content": package.audience[:2000]}}]
            },
            "Best Title": {
                "rich_text": [{"text": {"content": package.best_title[:2000]}}]
            },
            "Video Length": {
                "number": package.video_length_min
            },
            "Created": {
                "date": {"start": package.created_at[:10]}
            },
        }

    def _build_blocks(self, package: ContentPackage) -> list[dict]:
        """Build Notion page content blocks for the content package."""
        blocks = []

        # Title options — Callout block
        titles_text = "\n".join(f"{i}. {t}" for i, t in enumerate(package.titles, 1))
        blocks.append({
            "object": "block",
            "type": "callout",
            "callout": {
                "rich_text": [{"type": "text", "text": {"content": f"Title Options:\n{titles_text}"}}],
                "icon": {"emoji": "🎬"},
                "color": "blue_background",
            },
        })

        # Divider
        blocks.append({"object": "block", "type": "divider", "divider": {}})

        # Script Outline heading
        blocks.append({
            "object": "block",
            "type": "heading_2",
            "heading_2": {"rich_text": [{"text": {"content": "Script Outline"}}]},
        })

        outline = package.script_outline

        # Hook
        if "hook" in outline:
            blocks.append({
                "object": "block",
                "type": "callout",
                "callout": {
                    "rich_text": [{"type": "text", "text": {"content": f"HOOK\n{outline['hook']}"}}],
                    "icon": {"emoji": "🪝"},
                    "color": "yellow_background",
                },
            })

        # Sections as toggle blocks
        for section in outline.get("sections", []):
            ts = section.get("timestamp", "")
            title = section.get("title", "")
            points = section.get("talking_points", [])

            toggle_children = [
                {
                    "object": "block",
                    "type": "bulleted_list_item",
                    "bulleted_list_item": {
                        "rich_text": [{"text": {"content": str(pt)}}]
                    },
                }
                for pt in points
            ]

            blocks.append({
                "object": "block",
                "type": "toggle",
                "toggle": {
                    "rich_text": [{"type": "text", "text": {"content": f"{ts} — {title}"}}],
                    "children": toggle_children,
                },
            })

        # CTA
        if "cta" in outline:
            blocks.append({
                "object": "block",
                "type": "callout",
                "callout": {
                    "rich_text": [{"type": "text", "text": {"content": f"CTA: {outline['cta']}"}}],
                    "icon": {"emoji": "👉"},
                    "color": "green_background",
                },
            })

        # Divider
        blocks.append({"object": "block", "type": "divider", "divider": {}})

        # Description — code block
        blocks.append({
            "object": "block",
            "type": "heading_2",
            "heading_2": {"rich_text": [{"text": {"content": "YouTube Description"}}]},
        })
        # Code blocks have a 2000 char limit — chunk if needed
        desc = package.description
        chunk_size = 1990
        for i in range(0, len(desc), chunk_size):
            blocks.append({
                "object": "block",
                "type": "code",
                "code": {
                    "rich_text": [{"text": {"content": desc[i:i+chunk_size]}}],
                    "language": "plain text",
                },
            })

        # Tags
        blocks.append({"object": "block", "type": "divider", "divider": {}})
        blocks.append({
            "object": "block",
            "type": "heading_2",
            "heading_2": {"rich_text": [{"text": {"content": "Tags"}}]},
        })
        blocks.append({
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [{"text": {"content": ", ".join(package.tags)}}]
            },
        })

        # Thumbnail concepts
        blocks.append({"object": "block", "type": "divider", "divider": {}})
        blocks.append({
            "object": "block",
            "type": "heading_2",
            "heading_2": {"rich_text": [{"text": {"content": "Thumbnail Concepts"}}]},
        })

        for i, concept in enumerate(package.thumbnail_concepts, 1):
            concept_text = (
                f"Style: {concept.get('style', '')} | Emotion: {concept.get('emotion', '')}\n"
                f"Visual: {concept.get('visual_concept', '')}\n"
                f"Main Text: {concept.get('main_text', '')}\n"
                f"Subtext: {concept.get('subtext', '')}\n"
                f"Colors: {', '.join(concept.get('color_scheme', []))}"
            )
            blocks.append({
                "object": "block",
                "type": "toggle",
                "toggle": {
                    "rich_text": [{"text": {"content": f"Concept {i}: {concept.get('concept_name', '')}"}}],
                    "children": [
                        {
                            "object": "block",
                            "type": "paragraph",
                            "paragraph": {
                                "rich_text": [{"text": {"content": concept_text}}]
                            },
                        }
                    ],
                },
            })

        # Notion accepts max 100 children per request
        return blocks[:100]
