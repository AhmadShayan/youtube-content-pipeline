"""
main.py — YouTube Content Pipeline CLI

Generate a complete YouTube content package from a single topic and export it
to Notion, Airtable, JSON, or Markdown.

Usage:
    python main.py --topic "How to automate your email inbox"
    python main.py --topic "5 AI tools for small business" --audience "entrepreneurs" --length 8 --output notion
    python main.py --topic "n8n tutorial for beginners" --output markdown --save output.md
"""

import argparse
import sys
import os
import json
import logging
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.text import Text
from rich import box

load_dotenv()

from pipeline import ContentPipeline, ContentPackage

console = Console()
logging.basicConfig(level=logging.WARNING)  # Suppress info logs in CLI

OUTPUT_CHOICES = ["notion", "airtable", "json", "markdown"]


def print_package_summary(package: ContentPackage):
    """Print a rich summary of the generated content package."""
    console.print()

    # Header
    console.print(
        Panel.fit(
            f"[bold cyan]{package.best_title}[/bold cyan]\n"
            f"[dim]Topic: {package.topic} · Audience: {package.audience} · {package.video_length_min} min[/dim]",
            border_style="cyan",
            title="Content Package Generated",
        )
    )
    console.print()

    # Title options
    console.print("[bold]Title Variations:[/bold]")
    for i, title in enumerate(package.titles, 1):
        marker = "  [green]★[/green]" if i == 1 else "   "
        console.print(f"{marker} {i}. {title}")
    console.print()

    # Script outline summary
    console.print("[bold]Script Outline:[/bold]")
    outline = package.script_outline
    if "hook" in outline:
        hook_preview = outline["hook"][:80] + "..." if len(outline["hook"]) > 80 else outline["hook"]
        console.print(f"  [yellow]Hook:[/yellow] {hook_preview}")
    for section in outline.get("sections", []):
        console.print(f"  [cyan]{section.get('timestamp', '')}[/cyan] {section.get('title', '')}")
    if "cta" in outline:
        cta_preview = outline["cta"][:70] + "..." if len(outline["cta"]) > 70 else outline["cta"]
        console.print(f"  [green]CTA:[/green] {cta_preview}")
    console.print()

    # Tags
    console.print(f"[bold]Tags ({len(package.tags)}):[/bold]")
    console.print(f"  [dim]{', '.join(package.tags[:10])}{'...' if len(package.tags) > 10 else ''}[/dim]")
    console.print()

    # Thumbnail concepts
    console.print("[bold]Thumbnail Concepts:[/bold]")
    for i, concept in enumerate(package.thumbnail_concepts, 1):
        console.print(
            f"  {i}. [magenta]{concept.get('concept_name', '')}[/magenta] — "
            f"{concept.get('style', '')} | \"{concept.get('main_text', '')}\""
        )
    console.print()

    # Description preview
    desc_preview = package.description[:200] + "..." if len(package.description) > 200 else package.description
    console.print(
        Panel(
            f"[dim]{desc_preview}[/dim]",
            title="Description Preview",
            border_style="dim",
            expand=False,
        )
    )
    console.print()


def export_to_notion(package: ContentPackage) -> str:
    """Export package to Notion."""
    from notion_client import NotionContentClient
    client = NotionContentClient()
    return client.add_content_package(package)


def export_to_airtable(package: ContentPackage) -> str:
    """Export package to Airtable."""
    from airtable_client import AirtableContentClient
    client = AirtableContentClient()
    return client.add_content_package(package)


def main():
    parser = argparse.ArgumentParser(
        description="Generate a complete YouTube content package using Claude AI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --topic "How to automate your inbox with AI"
  python main.py --topic "Top 5 n8n workflows" --audience "agency owners" --length 8 --output notion
  python main.py --topic "Python for beginners" --output markdown --save content.md
  python main.py --topic "LinkedIn growth hacks" --output json --save package.json
        """,
    )
    parser.add_argument("--topic", "-t", required=True, help="YouTube video topic")
    parser.add_argument(
        "--audience", "-a",
        default="small business owners",
        help="Target audience (default: 'small business owners')",
    )
    parser.add_argument(
        "--length", "-l",
        type=int,
        default=10,
        help="Target video length in minutes (default: 10)",
    )
    parser.add_argument(
        "--output", "-o",
        choices=OUTPUT_CHOICES,
        default="markdown",
        help="Output destination: notion, airtable, json, or markdown (default: markdown)",
    )
    parser.add_argument(
        "--save", "-s",
        default=None,
        help="File path to save output (for json/markdown outputs)",
    )
    args = parser.parse_args()

    # Banner
    console.print()
    console.print(
        Panel.fit(
            "[bold cyan]YouTube Content Pipeline[/bold cyan]\n"
            "[dim]Powered by Claude · Built by [link=https://ahmasoft.com]Ahmasoft[/link][/dim]",
            border_style="cyan",
        )
    )
    console.print(f"\n[dim]Topic:[/dim] [bold]{args.topic}[/bold]")
    console.print(f"[dim]Audience:[/dim] {args.audience}")
    console.print(f"[dim]Length:[/dim] {args.length} minutes")
    console.print(f"[dim]Output:[/dim] {args.output}")
    console.print()

    # Generate content
    pipeline = ContentPipeline()

    def on_progress(step_name: str, step_num: int, total: int):
        console.print(f"  [dim][{step_num}/{total}][/dim] {step_name}...")

    console.print("[bold]Generating content...[/bold]")

    try:
        package = pipeline.run(
            topic=args.topic,
            audience=args.audience,
            video_length=args.length,
            progress_callback=on_progress,
        )
    except ValueError as e:
        console.print(f"\n[red]Configuration error:[/red] {e}")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[red]Generation failed:[/red] {e}")
        sys.exit(1)

    console.print("[green]Done![/green]\n")

    # Print summary
    print_package_summary(package)

    # Export
    if args.output == "json":
        data = json.dumps(package.to_dict(), indent=2, ensure_ascii=False)
        if args.save:
            with open(args.save, "w", encoding="utf-8") as f:
                f.write(data)
            console.print(f"[green]Saved to:[/green] {args.save}")
        else:
            console.print_json(data)

    elif args.output == "markdown":
        md = package.to_markdown()
        if args.save:
            with open(args.save, "w", encoding="utf-8") as f:
                f.write(md)
            console.print(f"[green]Saved to:[/green] {args.save}")
        else:
            console.print(md)

    elif args.output == "notion":
        console.print("[bold]Exporting to Notion...[/bold]")
        try:
            page_url = export_to_notion(package)
            console.print(f"[green]Created Notion page:[/green] {page_url}")
        except Exception as e:
            console.print(f"[red]Notion export failed:[/red] {e}")
            sys.exit(1)

    elif args.output == "airtable":
        console.print("[bold]Exporting to Airtable...[/bold]")
        try:
            record_id = export_to_airtable(package)
            console.print(f"[green]Created Airtable record:[/green] {record_id}")
        except Exception as e:
            console.print(f"[red]Airtable export failed:[/red] {e}")
            sys.exit(1)

    console.print()
    console.print("[dim]Built by [link=https://ahmasoft.com]Ahmasoft[/link] — AI Automation Agency[/dim]\n")


if __name__ == "__main__":
    main()
