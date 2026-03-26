# AgenticInvestor Quick Start Guide

## Initial Setup

### 1. Create GitHub Repository

Go to https://github.com/new and create a new repository named `AgenticInvestor`.

Then push the code:

```bash
cd /workspace/group/AgenticInvestor
git push -u origin main
```

### 2. Install Dependencies

```bash
pip install --break-system-packages -r requirements.txt
```

### 3. Gmail Label Setup

1. Open Gmail
2. Create a new label called "Investment Review"
3. When you receive investment-related emails, forward or apply this label to them

### 4. Environment Variables

Ensure you have:

```bash
export ANTHROPIC_API_KEY="your-key-here"
```

The Google API credentials are already configured at `/workspace/group/google_integration/`.

## Usage

### Process Unread Emails Once

```bash
cd /workspace/group/AgenticInvestor
python3 src/main.py --once
```

This will:
1. Find all unread emails in "Investment Review" label
2. Extract company info and pitch decks
3. Research company and founders
4. Generate investment recommendation
5. Email you the results
6. Save full analysis to `data/analysis/`

### Run as Daemon (Continuous Monitoring)

```bash
python3 src/main.py --daemon
```

Checks for new emails every 5 minutes (configurable in `config/config.yaml`).

### Process Specific Email

```bash
python3 src/main.py --email-id <gmail_message_id>
```

## How It Works

1. **Email Monitoring**: Watches "Investment Review" Gmail label
2. **Pitch Deck Extraction**: Downloads PDF/PPTX attachments and extracts text
3. **Company Research**: Uses Claude with web search to research:
   - Market opportunity
   - Competitive landscape
   - Business model
   - Traction and validation
4. **Founder Research**: Investigates:
   - Professional backgrounds
   - Previous ventures
   - Domain expertise
5. **Investment Scoring**: Generates:
   - INVEST / PASS / MORE_INFO_NEEDED recommendation
   - Confidence score (0-1)
   - Suggested allocation ($)
   - Strengths, concerns, risks
   - Follow-up questions

## Example Workflow

1. Forward investment pitch email to yourself
2. Apply "Investment Review" label in Gmail
3. Run `python3 src/main.py --once`
4. Wait 2-5 minutes for analysis
5. Receive email with recommendation:

```
🟢 INVESTMENT ANALYSIS: Acme AI Corp

RECOMMENDATION: INVEST
Confidence: 78%
Suggested Allocation: $50,000

Strong founding team with proven track record and large
addressable market. Early customer traction validates
product-market fit.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

STRENGTHS
• Founders have 2 previous successful exits
• $10B+ TAM with 15% CAGR
• 10 paying customers, $200k ARR, 30% MoM growth
• Product solves real pain point (customer service costs)

CONCERNS
• Competitive landscape is crowded (5+ well-funded competitors)
• Revenue model not yet proven at scale
• Dependency on third-party LLM providers

... (full analysis)
```

## Configuration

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

## Customization

### Adjust Investment Criteria

Edit `src/investment_scorer.py` to customize:
- Scoring methodology
- Confidence thresholds
- Allocation formulas

### Add New Research Modules

Create new files in `src/` following the pattern:

```python
class CustomResearcher:
    def __init__(self, api_key=None, model="claude-sonnet-4-5-20250929"):
        self.client = Anthropic(api_key=api_key or os.getenv('ANTHROPIC_API_KEY'))
        self.model = model

    def research(self, company_info: Dict) -> Dict:
        # Your research logic
        pass
```

Then integrate in `src/main.py`.

## Troubleshooting

### "ModuleNotFoundError: No module named 'google'"

```bash
pip install --break-system-packages google-api-python-client google-auth
```

### "Gmail label not found"

The label is created automatically on first run. If you renamed it, update `config/config.yaml`.

### "ANTHROPIC_API_KEY not set"

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

Or add to your shell profile (~/.bashrc or ~/.zshrc).

## Next Steps

- **Schedule with cron**: Run `python3 src/main.py --daemon` as a systemd service or cron job
- **Add Slack integration**: Modify `send_results_email()` to post to Slack
- **Build web UI**: Create a dashboard to view past analyses
- **Add more data sources**: Integrate Crunchbase, PitchBook, LinkedIn APIs

## License

MIT
