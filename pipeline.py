"""
pipeline.py — ContentPipeline orchestrator

Runs all generators in sequence and assembles a complete ContentPackage
ready for export to Notion, Airtable, JSON, or Markdown.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from generators import (
    generate_script_outline,
    generate_titles,
    generate_description,
    generate_tags,
    generate_thumbnail_concepts,
)

logger = logging.getLogger(__name__)


@dataclass
class ContentPackage:
    """
    A complete YouTube content package generated for a single topic.

    Contains everything needed to upload a video: title options, script,
    description, tags, and thumbnail concepts.
    """
    topic: str
    audience: str
    video_length_min: int
    titles: list[str]
    script_outline: dict
    description: str
    tags: list[str]
    thumbnail_concepts: list[dict]
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @property
    def best_title(self) -> str:
        """Return the first (recommended) title."""
        return self.titles[0] if self.titles else self.topic

    def to_dict(self) -> dict:
        """Serialize to a plain dict (for JSON export, Airtable, etc.)."""
        return {
            "topic": self.topic,
            "audience": self.audience,
            "video_length_min": self.video_length_min,
            "best_title": self.best_title,
            "all_titles": self.titles,
            "script_outline": self.script_outline,
            "description": self.description,
            "tags": self.tags,
            "thumbnail_concepts": self.thumbnail_concepts,
            "created_at": self.created_at,
        }

    def to_markdown(self) -> str:
        """Export the full package as a Markdown document."""
        lines = [
            f"# {self.best_title}",
            f"",
            f"**Topic:** {self.topic}",
            f"**Audience:** {self.audience}",
            f"**Video Length:** {self.video_length_min} minutes",
            f"**Generated:** {self.created_at[:10]}",
            f"",
            f"---",
            f"",
            f"## Title Options",
            f"",
        ]
        for i, title in enumerate(self.titles, 1):
            lines.append(f"{i}. {title}")

        lines += ["", "---", "", "## Script Outline", ""]

        # Hook
        if "hook" in self.script_outline:
            lines += ["### Hook (0:00)", f"> {self.script_outline['hook']}", ""]

        # Intro
        if "intro" in self.script_outline:
            lines += ["### Intro", f"{self.script_outline['intro']}", ""]

        # Sections
        if "sections" in self.script_outline:
            lines.append("### Main Content")
            lines.append("")
            for section in self.script_outline.get("sections", []):
                ts = section.get("timestamp", "")
                title = section.get("title", "")
                lines.append(f"#### {ts} — {title}")
                for point in section.get("talking_points", []):
                    lines.append(f"- {point}")
                lines.append("")

        # CTA & Outro
        if "cta" in self.script_outline:
            lines += ["### Call to Action", f"{self.script_outline['cta']}", ""]
        if "outro" in self.script_outline:
            lines += ["### Outro", f"{self.script_outline['outro']}", ""]

        # Description
        lines += ["---", "", "## YouTube Description", "", "```", self.description, "```", ""]

        # Tags
        lines += ["---", "", "## Tags", "", ", ".join(self.tags), ""]

        # Thumbnails
        lines += ["---", "", "## Thumbnail Concepts", ""]
        for i, concept in enumerate(self.thumbnail_concepts, 1):
            lines.append(f"### Concept {i}: {concept.get('concept_name', '')}")
            lines.append(f"**Style:** {concept.get('style', '')} | **Emotion:** {concept.get('emotion', '')}")
            lines.append(f"**Visual:** {concept.get('visual_concept', '')}")
            lines.append(f"**Main Text:** {concept.get('main_text', '')}")
            if concept.get('subtext'):
                lines.append(f"**Subtext:** {concept.get('subtext', '')}")
            lines.append(f"**Colors:** {', '.join(concept.get('color_scheme', []))}")
            lines.append("")

        lines += ["---", "", "*Built by [Ahmasoft](https://ahmasoft.com) — AI Automation Agency*"]
        return "\n".join(lines)


class ContentPipeline:
    """
    Orchestrates the full YouTube content generation pipeline.

    Calls all generators in sequence and returns a complete ContentPackage.

    Usage:
        pipeline = ContentPipeline()
        package = pipeline.run(
            topic="How to automate your email inbox with AI",
            audience="SaaS founders",
            video_length=12
        )
        print(package.best_title)
        print(package.description)
    """

    def __init__(self):
        """Initialize the pipeline (validates API key on first use)."""
        pass  # API key validated inside each generator call

    def run(
        self,
        topic: str,
        audience: str = "small business owners",
        video_length: int = 10,
        progress_callback: Optional[callable] = None,
    ) -> ContentPackage:
        """
        Run the full content generation pipeline for a topic.

        Args:
            topic: YouTube video topic.
            audience: Target audience description.
            video_length: Target video length in minutes.
            progress_callback: Optional callback(step_name, step_num, total_steps)
                               called after each generator completes.

        Returns:
            ContentPackage with all generated content.
        """
        total_steps = 5

        def _progress(step_name: str, step_num: int):
            logger.info("Step %d/%d: %s", step_num, total_steps, step_name)
            if progress_callback:
                progress_callback(step_name, step_num, total_steps)

        # Step 1: Script outline
        _progress("Generating script outline", 1)
        outline = generate_script_outline(topic, audience, video_length)

        # Step 2: Title variations
        _progress("Generating title variations", 2)
        titles = generate_titles(topic, count=5)

        # Step 3: Description
        _progress("Generating description", 3)
        description = generate_description(topic, outline)

        # Step 4: Tags
        _progress("Generating tags", 4)
        tags = generate_tags(topic)

        # Step 5: Thumbnail concepts
        _progress("Generating thumbnail concepts", 5)
        thumbnails = generate_thumbnail_concepts(topic, titles)

        return ContentPackage(
            topic=topic,
            audience=audience,
            video_length_min=video_length,
            titles=titles,
            script_outline=outline,
            description=description,
            tags=tags,
            thumbnail_concepts=thumbnails,
        )
