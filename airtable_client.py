"""
airtable_client.py — Airtable integration for the YouTube Content Pipeline

Appends ContentPackage records to an Airtable base.

Airtable table schema expected:
  Topic | Best Title | Script Outline | Description | Tags | Status | Video Length | Created | All Titles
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

AIRTABLE_API_URL = "https://api.airtable.com/v0"


class AirtableContentClient:
    """
    Appends YouTube content packages to an Airtable base.

    Required Airtable table columns:
    - Topic (Single line text)
    - Best Title (Single line text)
    - Script Outline (Long text)
    - Description (Long text)
    - Tags (Long text or Multi-select)
    - Status (Single select: Draft, In Progress, Published)
    - Video Length (Number)
    - Created (Date)
    - All Titles (Long text)

    Usage:
        client = AirtableContentClient()
        record_url = client.add_content_package(package)
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_id: Optional[str] = None,
        table_name: Optional[str] = None,
    ):
        """
        Initialize the Airtable client.

        Args:
            api_key: Airtable Personal Access Token. Defaults to AIRTABLE_API_KEY env var.
            base_id: Airtable base ID. Defaults to AIRTABLE_BASE_ID env var.
            table_name: Table name. Defaults to AIRTABLE_TABLE_NAME env var or "Content Pipeline".
        """
        self.api_key = api_key or os.getenv("AIRTABLE_API_KEY")
        self.base_id = base_id or os.getenv("AIRTABLE_BASE_ID")
        self.table_name = table_name or os.getenv("AIRTABLE_TABLE_NAME", "Content Pipeline")

        if not self.api_key:
            raise ValueError(
                "AIRTABLE_API_KEY is required. Create a Personal Access Token at "
                "https://airtable.com/create/tokens"
            )
        if not self.base_id:
            raise ValueError(
                "AIRTABLE_BASE_ID is required. Find it in your Airtable API docs at "
                "https://airtable.com/developers/web/api/introduction"
            )

        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _get_api_url(self) -> str:
        """Build the records API URL for this base + table."""
        import urllib.parse
        encoded_table = urllib.parse.quote(self.table_name)
        return f"{AIRTABLE_API_URL}/{self.base_id}/{encoded_table}"

    def add_content_package(self, package: ContentPackage) -> str:
        """
        Add a ContentPackage as a new record in Airtable.

        Args:
            package: The ContentPackage to add.

        Returns:
            Airtable record ID of the created record.
        """
        fields = self._build_fields(package)

        body = {"fields": fields}
        url = self._get_api_url()

        response = requests.post(url, headers=self.headers, json=body, timeout=30)

        if not response.ok:
            logger.error("Airtable API error %d: %s", response.status_code, response.text[:500])
            response.raise_for_status()

        result = response.json()
        record_id = result.get("id", "")
        logger.info("Created Airtable record: %s", record_id)
        return record_id

    def _build_fields(self, package: ContentPackage) -> dict:
        """Build the Airtable record fields from a ContentPackage."""
        # Serialize script outline as formatted text
        outline_text = self._format_outline(package.script_outline)

        # Tags as comma-separated string (Airtable long text)
        tags_text = ", ".join(package.tags)

        # All titles as numbered list
        all_titles_text = "\n".join(f"{i}. {t}" for i, t in enumerate(package.titles, 1))

        return {
            "Topic": package.topic[:1000],
            "Best Title": package.best_title[:1000],
            "Script Outline": outline_text[:10000],
            "Description": package.description[:10000],
            "Tags": tags_text[:1000],
            "Status": "Draft",
            "Video Length": package.video_length_min,
            "Created": package.created_at[:10],  # ISO date only
            "All Titles": all_titles_text[:2000],
        }

    def _format_outline(self, outline: dict) -> str:
        """Format the script outline dict as readable text."""
        lines = []

        if "hook" in outline:
            lines.append(f"HOOK:\n{outline['hook']}\n")

        if "intro" in outline:
            lines.append(f"INTRO:\n{outline['intro']}\n")

        for section in outline.get("sections", []):
            ts = section.get("timestamp", "")
            title = section.get("title", "")
            lines.append(f"{ts} — {title}")
            for point in section.get("talking_points", []):
                lines.append(f"  • {point}")
            lines.append("")

        if "cta" in outline:
            lines.append(f"CTA:\n{outline['cta']}\n")

        if "outro" in outline:
            lines.append(f"OUTRO:\n{outline['outro']}")

        return "\n".join(lines)

    def get_records(self, limit: int = 100) -> list[dict]:
        """
        Fetch existing records from the table.

        Args:
            limit: Max records to fetch (default: 100).

        Returns:
            List of record dicts.
        """
        url = self._get_api_url()
        params = {"maxRecords": limit, "sort[0][field]": "Created", "sort[0][direction]": "desc"}

        response = requests.get(url, headers=self.headers, params=params, timeout=30)
        if not response.ok:
            logger.error("Airtable fetch error %d: %s", response.status_code, response.text[:200])
            return []

        data = response.json()
        return data.get("records", [])
