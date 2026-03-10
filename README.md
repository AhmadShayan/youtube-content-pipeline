# YouTube Content Pipeline

> Give it a topic. Get back a complete YouTube content package: script outline, 5 title variations, SEO description, 20 tags, and 3 thumbnail concepts — exported directly to Notion, Airtable, JSON, or Markdown.

## What It Generates

For every topic, the pipeline produces:

| Output | Details |
|---|---|
| Script outline | Hook, intro, timestamped sections with talking points, CTA, outro |
| Title variations | 5 styles: clickbait, informative, question, how-to, list |
| Description | SEO-optimized, 400–600 words, with timestamps + hashtags |
| Tags | 20 tags: broad, mid-tail, and long-tail |
| Thumbnail concepts | 3 concepts with visual direction, text overlays, color schemes |

Everything is powered by Claude Sonnet (outline, description, thumbnails) and Claude Haiku (titles, tags).

---

## Quick Start

### 1. Install

```bash
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY (required)
# Add Notion/Airtable keys only if you want those outputs
```

Get an API key at [console.anthropic.com](https://console.anthropic.com).

### 3. Generate

```bash
# Output to terminal as Markdown (default)
python main.py --topic "How to automate your email inbox with AI"

# Save as Markdown file
python main.py --topic "5 n8n workflows every agency needs" --output markdown --save content.md

# Save as JSON
python main.py --topic "Build an AI chatbot in 30 minutes" --output json --save package.json

# Push directly to Notion
python main.py --topic "Google Sheets automation tips" --output notion

# Push directly to Airtable
python main.py --topic "Make.com vs Zapier" --output airtable
```

---

## CLI Reference

### Single topic

```
python main.py --topic "Your topic" [options]

Options:
  --topic   / -t   Video topic (required)
  --audience / -a  Target audience (default: "small business owners")
  --length  / -l   Target video length in minutes (default: 10)
  --output  / -o   Output: notion | airtable | json | markdown (default: markdown)
  --save    / -s   File path to save (for json/markdown outputs)
```

### Batch from CSV

```
python batch_generate.py --input topics.csv --output airtable [options]

Options:
  --input          / -i   CSV file with topics (required)
  --output         / -o   Export destination (required)
  --save-dir              Directory for file outputs (json/markdown)
  --delay          / -d   Seconds between topics (default: 3.0)
  --default-audience      Audience for rows that don't specify one
  --default-length        Length for rows that don't specify one
```

**CSV format** (`sample_topics.csv` included):
```csv
topic,audience,video_length
"How to automate your inbox","SaaS founders",10
"n8n tutorial for beginners","non-technical business owners",14
```

---

## Python API

```python
from pipeline import ContentPipeline

pipeline = ContentPipeline()

package = pipeline.run(
    topic="How to automate your email inbox with AI",
    audience="SaaS founders",
    video_length=12,
)

print(package.best_title)       # "The Email Automation System That Changed My Business"
print(package.titles)           # List of 5 title variations
print(package.description)      # Full SEO description
print(package.tags)             # List of 20 tags
print(package.script_outline)   # Dict with hook, sections, CTA

# Export to Markdown string
md = package.to_markdown()

# Export to dict (JSON-serializable)
data = package.to_dict()
```

---

## File Structure

```
youtube-content-pipeline/
  pipeline.py          # ContentPipeline class + ContentPackage dataclass
  generators.py        # Individual Claude-powered generators
  notion_client.py     # Notion API integration (structured page with blocks)
  airtable_client.py   # Airtable API integration
  main.py              # Single-topic CLI
  batch_generate.py    # Multi-topic batch CLI
  sample_topics.csv    # 10 sample topics to test with
  requirements.txt
  .env.example
  .gitignore
  README.md
```

---

## Notion Setup

1. Go to [notion.so/my-integrations](https://www.notion.so/my-integrations) → New Integration
2. Copy the **Internal Integration Token** → set as `NOTION_API_KEY`
3. Create a Notion database with these properties:
   - **Name** (title)
   - **Status** (select: Draft, In Progress, Published)
   - **Topic** (text)
   - **Audience** (text)
   - **Best Title** (text)
   - **Tags** (multi-select or text)
   - **Video Length** (number)
   - **Created** (date)
4. Open the database → click **...** → **Add connections** → select your integration
5. Copy the database ID from the URL → set as `NOTION_DATABASE_ID`

The database ID is the 32-character string in the URL: `notion.so/workspace/DATABASE_ID?v=...`

---

## Airtable Setup

1. Go to [airtable.com/create/tokens](https://airtable.com/create/tokens) → Create token
2. Add scopes: `data.records:write`, `schema.bases:read`
3. Set as `AIRTABLE_API_KEY`
4. Create a base with a table named **Content Pipeline** (or set `AIRTABLE_TABLE_NAME`)
5. Add columns: Topic, Best Title, Script Outline, Description, Tags, Status, Video Length, Created, All Titles
6. Copy the Base ID from the API docs → set as `AIRTABLE_BASE_ID`

---

## Cost Estimate

Each topic runs 5 API calls (mix of Sonnet and Haiku):

| Volume | Estimated Cost |
|---|---|
| 1 topic | ~$0.03–0.06 |
| 10 topics | ~$0.30–0.60 |
| 100 topics | ~$3–6 |

---

## Requirements

- Python 3.11+
- Anthropic API key
- Notion or Airtable credentials (only if using those outputs)

---

## License

MIT

---

> Built by [Ahmasoft](https://ahmasoft.com) — AI Automation Agency
