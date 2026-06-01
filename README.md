# Competitor Job Postings → Slack Bot

A CLI tool that uses AI to identify your company's competitors, fetches their open job postings from public job boards (Greenhouse & Lever), and posts a formatted digest directly to a Slack channel.

## How it works

1. **You run `python main.py`**
2. Bot prompts you for:
   - Slack channel name (e.g. `#hiring-intel`)
   - Your company name
   - Optional company description (for better competitor matching)
3. GPT-4.1 identifies 5-8 direct competitors
4. The bot fetches open roles from each competitor's public Greenhouse and Lever job boards (no additional API keys needed)
5. A formatted message is posted to your Slack channel

## Setup

### 1. Clone & install dependencies

```bash
git clone https://github.com/YOUR_USERNAME/competitor_jobs_bot.git
cd competitor_jobs_bot
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment variables

```bash
cp .env.example .env
# Edit .env and fill in your API keys
```

| Variable | Description |
|---|---|
| `OPENAI_API_KEY` | Your OpenAI API key |
| `OPENAI_MODEL` | Model to use (default: `gpt-4.1`) |
| `SLACK_BOT_TOKEN` | Slack bot token (`xoxb-...`) |

### 3. Slack bot permissions

Your Slack app needs the **`chat:write`** OAuth scope. Invite the bot to the target channel with `/invite @your-bot-name`.

### 4. Run

```bash
python main.py
```

You'll be prompted interactively:

```
==================================================
  Competitor Job Postings → Slack Bot
==================================================

Enter Slack channel name (e.g. #general): #hiring-intel
Enter your company name: Acme Corp
Enter a brief description of your company (or press Enter to skip): B2B SaaS for supply chain management

Finding competitors for 'Acme Corp' …
Found 6 competitor(s):
  • Flexport  [Greenhouse:flexport]
  • project44  [Lever:project44]
  ...

Fetching job postings …
Found 87 total job posting(s).
Posting to #hiring-intel …

Done! Check your Slack channel.
```

## Project structure

```
competitor_jobs_bot/
├── main.py                        # Entry point — interactive CLI
├── requirements.txt
├── .env.example
└── app/
    ├── models/
    │   └── schemas.py             # Pydantic models (CompetitorCompany, JobPosting)
    ├── pipeline/
    │   ├── find_competitors.py    # AI-powered competitor discovery
    │   └── fetch_jobs.py          # Greenhouse & Lever job fetching
    ├── delivery/
    │   └── slack_poster.py        # Slack Block Kit message builder & sender
    └── utils/
        └── logging_config.py
```

## Job board coverage

| ATS | Endpoint | Auth needed? |
|---|---|---|
| Greenhouse | `https://boards-api.greenhouse.io/v1/boards/{slug}/jobs` | No |
| Lever | `https://api.lever.co/v0/postings/{slug}` | No |

Both are publicly accessible. The AI provides the company slug for each competitor; if it's unknown or incorrect, that company is simply skipped.
