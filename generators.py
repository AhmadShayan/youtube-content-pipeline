"""
generators.py — Content generation functions using Claude API

All generators use the Anthropic Python SDK and return structured dicts.
Each function is independently callable for flexibility.
"""

import os
import json
import re
import logging
from typing import Optional
import anthropic
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


def _get_client() -> anthropic.Anthropic:
    """Initialize and return an Anthropic client."""
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key:
        raise ValueError(
            "ANTHROPIC_API_KEY is required. Set it in your .env file."
        )
    return anthropic.Anthropic(api_key=key)


def _parse_json_response(raw: str) -> dict | list:
    """Strip markdown fences and parse JSON from Claude's response."""
    raw = re.sub(r"^```(?:json)?\s*", "", raw.strip(), flags=re.MULTILINE)
    raw = re.sub(r"```\s*$", "", raw, flags=re.MULTILINE).strip()
    return json.loads(raw)


# ── Script Outline ────────────────────────────────────────────────────────────

def generate_script_outline(
    topic: str,
    audience: str = "small business owners",
    video_length_min: int = 10,
) -> dict:
    """
    Generate a full structured script outline for a YouTube video.

    Args:
        topic: The video topic.
        audience: Target audience description.
        video_length_min: Target video length in minutes.

    Returns:
        Dict with keys: hook, intro, sections (list), cta, outro
        Each section has: title, timestamp, duration_min, talking_points (list)
    """
    client = _get_client()

    prompt = f"""Create a complete YouTube script outline for this video:

Topic: {topic}
Target Audience: {audience}
Video Length: {video_length_min} minutes

Return a JSON object with these exact fields:
- "hook": (string) A compelling 15-30 second hook to grab attention immediately. Make it a question, bold claim, or surprising fact.
- "intro": (string) 30-60 second intro that establishes credibility and previews what viewers will learn.
- "sections": array of {{
    "title": section title,
    "timestamp": "MM:SS" estimated timestamp,
    "duration_min": estimated duration in minutes (number),
    "talking_points": array of 3-5 specific talking points as strings
  }}
- "cta": (string) The call-to-action to deliver at the end (subscribe, comment, download something, etc.)
- "outro": (string) 20-30 second outro script.

Make sections realistic and specific to the topic. Timestamps should add up to approximately {video_length_min} minutes.
Respond ONLY with the JSON object."""

    response = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )
    return _parse_json_response(response.content[0].text)


# ── Title Variations ──────────────────────────────────────────────────────────

def generate_titles(topic: str, count: int = 5) -> list[str]:
    """
    Generate multiple YouTube title variations for a topic.

    Args:
        topic: The video topic.
        count: Number of title variations (default: 5).

    Returns:
        List of title strings.
    """
    client = _get_client()

    prompt = f"""Generate {count} high-performing YouTube title variations for this topic:
Topic: {topic}

Create titles in these styles:
1. Clickbait / curiosity gap (e.g., "I tried X for 30 days and...")
2. Informative / direct (e.g., "How to X: The Complete Guide")
3. Question-based (e.g., "Why is X actually killing your...")
4. How-to format (e.g., "How to X in Y minutes")
5. List format (e.g., "7 X mistakes that...")

Rules:
- Each title must be under 70 characters
- Be specific, not generic
- Include numbers where natural
- Use power words (secret, ultimate, proven, exact, simple)

Return ONLY a JSON array of {count} title strings, no other text."""

    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}],
    )
    result = _parse_json_response(response.content[0].text)
    return result if isinstance(result, list) else list(result.values())


# ── Description ───────────────────────────────────────────────────────────────

def generate_description(topic: str, outline: dict) -> str:
    """
    Generate an SEO-optimized YouTube description.

    Args:
        topic: Video topic.
        outline: Script outline dict from generate_script_outline().

    Returns:
        Full description string with timestamps, links section, and hashtags.
    """
    client = _get_client()

    # Extract timestamps from outline for the description
    timestamps = ""
    if "sections" in outline:
        timestamps = "\n".join(
            f"{s.get('timestamp', '00:00')} {s.get('title', '')}"
            for s in outline.get("sections", [])
        )

    prompt = f"""Write an SEO-optimized YouTube video description for this topic:

Topic: {topic}
Video Sections/Timestamps:
{timestamps}

Requirements:
- First 2-3 lines must be compelling (visible before "Show more") — include the main benefit
- Include a "TIMESTAMPS" section with the provided times
- Add a "RESOURCES MENTIONED" section (use placeholder links)
- Add a "CONNECT WITH US" section with social placeholders
- End with 5-8 relevant hashtags (mix broad and niche)
- Total length: 400-600 words
- Use natural keyword placement — don't stuff keywords
- Include 1-2 relevant CTAs (subscribe, comment question, download lead magnet)

Write the description as plain text, ready to paste into YouTube."""

    response = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=1200,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text.strip()


# ── Tags ──────────────────────────────────────────────────────────────────────

def generate_tags(topic: str) -> list[str]:
    """
    Generate 20 relevant YouTube tags for a topic.

    Args:
        topic: Video topic.

    Returns:
        List of tag strings (mix of broad and specific).
    """
    client = _get_client()

    prompt = f"""Generate exactly 20 YouTube tags for a video about: {topic}

Mix of:
- 3-4 broad tags (single words, high search volume)
- 8-10 mid-tail tags (2-3 words, relevant phrases)
- 6-8 long-tail tags (specific phrases, lower competition)

Rules:
- All lowercase
- No hashtags (#)
- Each tag under 30 characters
- Highly relevant to the topic

Return ONLY a JSON array of 20 tag strings."""

    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}],
    )
    result = _parse_json_response(response.content[0].text)
    return result if isinstance(result, list) else []


# ── Thumbnail Concepts ────────────────────────────────────────────────────────

def generate_thumbnail_concepts(topic: str, titles: list[str]) -> list[dict]:
    """
    Generate 3 thumbnail visual concepts with text overlay suggestions.

    Args:
        topic: Video topic.
        titles: List of title variations (used to inspire thumbnail text).

    Returns:
        List of 3 thumbnail concept dicts, each with:
        visual_concept, background, main_text, subtext, color_scheme, style
    """
    client = _get_client()

    prompt = f"""Generate 3 distinct YouTube thumbnail concepts for this video:

Topic: {topic}
Top title options: {', '.join(titles[:3])}

For each concept, return a JSON object with:
- "concept_name": short name for this concept (e.g. "Before/After Split")
- "visual_concept": describe the visual scene/image (what the designer should create)
- "background": background description (color, gradient, scene, stock photo idea)
- "main_text": the large, bold overlay text (max 3-4 words, punchy)
- "subtext": smaller supplementary text (optional, max 4-6 words)
- "color_scheme": list of 2-3 hex colors that work well together
- "style": one of ["minimal", "bold", "face-forward", "text-heavy", "split-screen"]
- "emotion": the emotional reaction it should trigger (curiosity, fear of missing out, inspiration, etc.)

Return a JSON array of exactly 3 thumbnail concept objects."""

    response = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=1200,
        messages=[{"role": "user", "content": prompt}],
    )
    result = _parse_json_response(response.content[0].text)
    return result if isinstance(result, list) else []
