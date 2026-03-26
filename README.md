# AgenticInvestor

AI-powered investment analysis agent that processes forwarded emails containing pitch decks and company information, then provides detailed research and investment recommendations.

## Overview

AgenticInvestor monitors your Gmail for forwarded investment-related emails, extracts company information and pitch decks, conducts comprehensive research on the company and founders, and delivers actionable investment recommendations with confidence scores.

## Features

- **Email Monitoring**: Automatically processes emails forwarded to a specific Gmail label
- **Company Research**: Web search, competitive analysis, market validation
- **Founder Research**: Background checks, track record, LinkedIn analysis
- **Pitch Deck Analysis**: Extracts and analyzes attachments (PDF, PPTX)
- **Investment Scoring**: Quantitative recommendation with confidence level and suggested allocation

## Architecture

```
AgenticInvestor/
├── src/
│   ├── email_monitor.py      # Gmail API integration
│   ├── company_research.py   # Company analysis module
│   ├── founder_research.py   # Founder background checks
│   ├── pitch_analyzer.py     # Pitch deck extraction/analysis
│   ├── investment_scorer.py  # Recommendation engine
│   └── main.py              # Orchestrator
├── config/
│   └── config.yaml          # Configuration
├── data/
│   └── analysis/            # Stored analysis reports
└── README.md
```

## Setup

### 1. Google API Credentials

This agent uses the same Google API integration as Barnabot. Ensure you have:
- Google API credentials configured at `/workspace/group/google_integration/`
- Gmail API enabled with read/modify scopes

### 2. Gmail Label

Create a Gmail label called "Investment Review" and forward investment-related emails to this label.

### 3. Install Dependencies

```bash
pip install --break-system-packages google-api-python-client google-auth anthropic pyyaml PyPDF2 python-pptx
```

### 4. Configuration

Edit `config/config.yaml`:

```yaml
gmail:
  label: "Investment Review"
  check_interval: 300  # seconds

anthropic:
  model: "claude-sonnet-4-5-20250929"
  max_tokens: 4000

investment:
  min_confidence: 0.6
  max_allocation: 100000  # USD
```

## Usage

### Run Once (Process Pending Emails)

```bash
python src/main.py --once
```

### Run as Daemon (Continuous Monitoring)

```bash
python src/main.py --daemon
```

### Process Specific Email

```bash
python src/main.py --email-id <message_id>
```

## Output

For each investment opportunity, the agent generates:

1. **Company Analysis Report**
   - Market opportunity
   - Competitive landscape
   - Product/service validation
   - Financial health indicators

2. **Founder Analysis Report**
   - Professional background
   - Previous ventures
   - Domain expertise
   - Team composition

3. **Investment Recommendation**
   - Go/No-Go decision
   - Confidence score (0-1)
   - Suggested allocation ($)
   - Key risks and opportunities
   - Follow-up questions

Reports are saved to `data/analysis/<company_name>_<timestamp>.json` and emailed back to you.

## Example Output

```json
{
  "company": "Acme AI Corp",
  "analyzed_at": "2026-03-26T03:15:00Z",
  "recommendation": "INVEST",
  "confidence": 0.78,
  "suggested_allocation": 50000,
  "reasoning": {
    "strengths": [
      "Strong founding team with 2 successful exits",
      "Large addressable market ($10B+)",
      "Early customer traction (10 paying customers)"
    ],
    "concerns": [
      "Competitive landscape is crowded",
      "Revenue model not yet proven at scale"
    ]
  },
  "follow_up_questions": [
    "What is the customer acquisition cost?",
    "How defensible is the technology?"
  ]
}
```

## License

MIT
