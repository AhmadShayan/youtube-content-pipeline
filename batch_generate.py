"""
batch_generate.py — Process multiple YouTube topics from a CSV file

Reads topics from a CSV and generates a full content package for each,
exporting them all to the chosen destination.

Usage:
    python batch_generate.py --input topics.csv --output airtable
    python batch_generate.py --input topics.csv --output json --save-dir ./output/
    python batch_generate.py --input topics.csv --output markdown --save-dir ./content/
"""

import argparse
import sys
import os
import json
import time
import logging
from typing import Optional
import pandas as pd
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.panel import Panel
from dotenv import load_dotenv

load_dotenv()

from pipeline import ContentPipeline, ContentPackage

console = Console()
logging.basicConfig(level=logging.WARNING)

OUTPUT_CHOICES = ["notion", "airtable", "json", "markdown"]


def slugify(text: str) -> str:
    """Convert text to a safe filename slug."""
    import re
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    return text[:60]


def export_package(package: ContentPackage, output: str, save_dir: Optional[str] = None) -> str:
    """Export a single package to the specified destination."""
    if output == "json":
        data = json.dumps(package.to_dict(), indent=2, ensure_ascii=False)
        if save_dir:
            os.makedirs(save_dir, exist_ok=True)
            path = os.path.join(save_dir, f"{slugify(package.topic)}.json")
            with open(path, "w", encoding="utf-8") as f:
                f.write(data)
            return path
        return "printed"

    elif output == "markdown":
        md = package.to_markdown()
        if save_dir:
            os.makedirs(save_dir, exist_ok=True)
            path = os.path.join(save_dir, f"{slugify(package.topic)}.md")
            with open(path, "w", encoding="utf-8") as f:
                f.write(md)
            return path
        return "printed"

    elif output == "notion":
        from notion_client import NotionContentClient
        client = NotionContentClient()
        return client.add_content_package(package)

    elif output == "airtable":
        from airtable_client import AirtableContentClient
        client = AirtableContentClient()
        return client.add_content_package(package)

    return ""


def main():
    parser = argparse.ArgumentParser(
        description="Batch generate YouTube content packages from a CSV of topics",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
CSV columns (only 'topic' is required):
  topic, audience, video_length

Examples:
  python batch_generate.py --input topics.csv --output airtable
  python batch_generate.py --input topics.csv --output markdown --save-dir ./output/
  python batch_generate.py --input topics.csv --output json --save-dir ./json_output/
        """,
    )
    parser.add_argument("--input", "-i", required=True, help="Input CSV file with topics")
    parser.add_argument(
        "--output", "-o",
        choices=OUTPUT_CHOICES,
        required=True,
        help="Export destination",
    )
    parser.add_argument(
        "--save-dir",
        default=None,
        help="Directory to save files (for json/markdown outputs)",
    )
    parser.add_argument(
        "--delay", "-d",
        type=float,
        default=3.0,
        help="Delay between topics in seconds (default: 3.0 — avoids rate limits)",
    )
    parser.add_argument(
        "--default-audience",
        default="small business owners",
        help="Default audience if not in CSV",
    )
    parser.add_argument(
        "--default-length",
        type=int,
        default=10,
        help="Default video length if not in CSV",
    )
    args = parser.parse_args()

    # Validate input
    if not os.path.exists(args.input):
        console.print(f"[red]Error:[/red] Input file '{args.input}' not found.")
        sys.exit(1)

    # Load topics
    df = pd.read_csv(args.input)
    if "topic" not in [c.lower() for c in df.columns]:
        console.print("[red]Error:[/red] CSV must have a 'topic' column.")
        sys.exit(1)

    # Normalize column names
    df.columns = [c.lower() for c in df.columns]

    console.print()
    console.print(
        Panel.fit(
            f"[bold cyan]YouTube Content Pipeline — Batch Mode[/bold cyan]\n"
            f"[dim]{len(df)} topics · Output: {args.output}[/dim]",
            border_style="cyan",
        )
    )
    console.print()

    pipeline = ContentPipeline()
    results = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Processing topics...", total=len(df))

        for i, row in df.iterrows():
            topic = str(row["topic"]).strip()
            audience = str(row.get("audience", args.default_audience) or args.default_audience).strip()
            try:
                video_length = int(row.get("video_length", args.default_length) or args.default_length)
            except (ValueError, TypeError):
                video_length = args.default_length

            progress.update(task, description=f"Generating: [bold]{topic[:50]}[/bold]")

            result = {"topic": topic, "status": "error", "output": ""}
            try:
                package = pipeline.run(topic=topic, audience=audience, video_length=video_length)
                export_result = export_package(package, args.output, args.save_dir)
                result = {"topic": topic, "status": "success", "output": export_result}
                console.log(f"[green]✓[/green] {topic[:60]}")
            except Exception as e:
                result = {"topic": topic, "status": "error", "output": str(e)}
                console.log(f"[red]✗[/red] {topic[:60]}: {e}")

            results.append(result)
            progress.advance(task)

            if i < len(df) - 1:
                time.sleep(args.delay)

    # Summary
    success = sum(1 for r in results if r["status"] == "success")
    errors = sum(1 for r in results if r["status"] == "error")

    console.print()
    console.print(
        Panel(
            f"[bold]Total:[/bold] {len(results)}\n"
            f"[green]Success:[/green] {success}\n"
            f"[red]Errors:[/red] {errors}",
            title="Batch Complete",
            border_style="green" if errors == 0 else "yellow",
            expand=False,
        )
    )

    if errors > 0:
        console.print("\n[bold]Failed topics:[/bold]")
        for r in results:
            if r["status"] == "error":
                console.print(f"  [red]✗[/red] {r['topic']}: {r['output']}")

    console.print()
    console.print("[dim]Built by [link=https://ahmasoft.com]Ahmasoft[/link] — AI Automation Agency[/dim]\n")


if __name__ == "__main__":
    main()
