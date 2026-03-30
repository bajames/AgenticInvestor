#!/usr/bin/env python3
"""
AgenticInvestor - Main Orchestrator

Monitors Gmail for investment emails and generates analysis reports.
"""

import sys
import os
import json
import time
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, '/workspace/group/google_integration')

from src.email_monitor import EmailMonitor
from src.company_research import CompanyResearcher
from src.founder_research import FounderResearcher
from src.pitch_analyzer import PitchAnalyzer
from src.investment_scorer import InvestmentScorer
from src.paper_analyzer import PaperAnalyzer
from integrations.google import GoogleAuthManager, GmailClient

import yaml


class AgenticInvestor:
    """Main orchestrator for investment analysis."""

    def __init__(self, config_path: str = None):
        """
        Initialize AgenticInvestor.

        Args:
            config_path: Path to config.yaml file
        """
        if config_path is None:
            config_path = Path(__file__).parent.parent / 'config' / 'config.yaml'

        with open(config_path) as f:
            self.config = yaml.safe_load(f)

        # Initialize modules
        self.email_monitor = EmailMonitor(self.config['gmail']['label'])
        self.company_researcher = CompanyResearcher(model=self.config['anthropic']['model'])
        self.founder_researcher = FounderResearcher(model=self.config['anthropic']['model'])
        self.pitch_analyzer = PitchAnalyzer(model=self.config['anthropic']['model'])
        self.investment_scorer = InvestmentScorer(model=self.config['anthropic']['model'])
        self.paper_analyzer = PaperAnalyzer(model=self.config['anthropic']['model'])

        # Setup data directory
        self.data_dir = Path(__file__).parent.parent / 'data' / 'analysis'
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # Gmail for sending results
        self.auth = GoogleAuthManager()
        self.gmail = GmailClient(self.auth)

    def process_research_paper(self, message_id: str, email_details: Dict) -> Dict:
        """
        Process a research paper email for investment potential.

        Args:
            message_id: Gmail message ID
            email_details: Email details dict

        Returns:
            Dict with paper analysis
        """
        print("\n{'='*60}")
        print("RESEARCH PAPER ANALYSIS")
        print(f"{'='*60}\n")

        # Extract paper content
        paper_title = email_details.get('subject', 'Unknown Paper')
        paper_body = email_details.get('body', '')

        # Try to extract authors and URL from body
        import re
        authors = ""
        paper_url = ""

        # Look for arXiv URL
        arxiv_match = re.search(r'(https?://arxiv\.org/[^\s<>"]+)', paper_body)
        if arxiv_match:
            paper_url = arxiv_match.group(1)

        print(f"Paper: {paper_title}")
        print(f"URL: {paper_url or 'Not found'}")
        print()

        # Analyze paper
        print("Analyzing paper for investment potential...")
        paper_analysis = self.paper_analyzer.analyze_paper(
            paper_body,
            paper_title,
            authors,
            paper_url
        )
        print("✓ Analysis complete")

        # Generate summary
        print("\nGenerating investment summary...")
        summary = self.paper_analyzer.generate_investment_summary(paper_analysis)
        print("✓ Summary generated")

        # Save analysis
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        safe_title = "".join(c if c.isalnum() else "_" for c in paper_title[:50])
        filename = f"paper_{safe_title}_{timestamp}.json"

        full_analysis = {
            'type': 'research_paper',
            'email_id': message_id,
            'paper_title': paper_title,
            'paper_url': paper_url,
            'paper_analysis': paper_analysis,
            'investment_summary': summary,
            'analyzed_at': datetime.now().isoformat()
        }

        output_path = self.data_dir / filename
        with open(output_path, 'w') as f:
            json.dump(full_analysis, f, indent=2)

        print(f"\n✓ Saved to: {output_path}")

        # Send result email (only if analysis succeeded)
        try:
            print("\nSending analysis email...")
            self.send_paper_analysis_email(full_analysis)
            print("✓ Email sent")
        except Exception as e:
            print(f"Warning: Failed to send email: {e}")

        # Mark email as read
        self.email_monitor.mark_as_read(message_id)
        print("✓ Marked email as read")

        print(f"\n{'='*60}")
        print("Paper analysis complete")
        print(f"{'='*60}\n")

        return full_analysis

    def send_paper_analysis_email(self, analysis: Dict):
        """Send research paper analysis via email."""
        paper_title = analysis['paper_title']
        summary = analysis['investment_summary']

        subject = f"[AgenticInvestor] Research Paper Analysis - {paper_title[:50]}"

        body = f"""Research Paper Investment Analysis

Paper: {paper_title}
URL: {analysis.get('paper_url', 'N/A')}

{summary}

═══════════════════════════════════════════════════════════════

FULL ANALYSIS

{analysis['paper_analysis']['analysis']}

═══════════════════════════════════════════════════════════════

Analysis saved at: {analysis['analyzed_at']}

— AgenticInvestor (Paper Analysis)
"""

        service = self.gmail.service or self.auth.get_gmail_service()
        user_info = service.users().getProfile(userId='me').execute()
        user_email = user_info['emailAddress']

        self.gmail.send_message(
            to=user_email,
            subject=subject,
            body=body
        )

    def process_email(self, message_id: str) -> Dict:
        """
        Process a single investment email.

        Args:
            message_id: Gmail message ID

        Returns:
            Dict with full analysis
        """
        print(f"\n{'='*60}")
        print(f"Processing email: {message_id}")
        print(f"{'='*60}\n")

        # 1. Extract email details
        print("1. Extracting email details...")
        email_details = self.email_monitor.get_email_details(message_id)

        # Check if it's a research paper
        if self.email_monitor.is_research_paper(email_details):
            print("   Detected: Research Paper")
            return self.process_research_paper(message_id, email_details)

        print("   Detected: Investment Pitch")
        company_info = self.email_monitor.extract_company_info(email_details)

        company_name = company_info.get('company_name') or 'Unknown_Company'
        print(f"   Company: {company_name}")
        print(f"   Attachments: {len(company_info['attachments'])}")

        # 2. Download and analyze pitch deck (if available)
        pitch_analysis = None
        if company_info['attachments']:
            print("\n2. Analyzing pitch deck...")
            for attachment in company_info['attachments']:
                filename = attachment['filename'].lower()
                if filename.endswith(('.pdf', '.ppt', '.pptx')):
                    print(f"   Downloading: {attachment['filename']}")

                    # Download attachment
                    attachment_path = self.email_monitor.download_attachment(
                        message_id,
                        attachment['attachmentId'],
                        attachment['filename'],
                        self.data_dir
                    )

                    print(f"   Analyzing: {attachment['filename']}")
                    pitch_analysis = self.pitch_analyzer.process_attachment(
                        attachment_path,
                        company_name
                    )

                    if 'error' in pitch_analysis:
                        print(f"   Warning: {pitch_analysis['error']}")
                    else:
                        print(f"   ✓ Pitch deck analyzed")

                    break  # Only analyze first pitch deck

        else:
            print("\n2. No pitch deck attachments found")

        # 3. Research company
        print("\n3. Researching company...")
        company_research = self.company_researcher.research_company(
            company_info,
            web_search_available=False
        )
        print("   ✓ Company research completed")

        # 4. Research founders
        print("\n4. Researching founders...")
        founder_research = self.founder_researcher.research_founders(
            company_name,
            founder_names=None,  # Will be extracted from email
            email_context=company_info.get('email_body', '')
        )
        print("   ✓ Founder research completed")

        # 5. Generate investment recommendation
        print("\n5. Generating investment recommendation...")
        recommendation = self.investment_scorer.generate_recommendation(
            company_research,
            founder_research,
            pitch_analysis,
            max_allocation=self.config['investment']['max_allocation']
        )
        print(f"   ✓ Recommendation: {recommendation['recommendation']}")
        print(f"   ✓ Confidence: {recommendation['confidence']:.0%}")
        print(f"   ✓ Suggested Allocation: ${recommendation['suggested_allocation']:,}")

        # 6. Save analysis
        print("\n6. Saving analysis...")
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        safe_company_name = "".join(c if c.isalnum() else "_" for c in company_name)
        filename = f"{safe_company_name}_{timestamp}.json"

        full_analysis = {
            'email_id': message_id,
            'company_info': company_info,
            'company_research': company_research,
            'founder_research': founder_research,
            'pitch_analysis': pitch_analysis,
            'recommendation': recommendation,
            'analyzed_at': datetime.now().isoformat(),
            'config': self.config
        }

        output_path = self.data_dir / filename
        with open(output_path, 'w') as f:
            json.dump(full_analysis, f, indent=2)

        print(f"   ✓ Saved to: {output_path}")

        # 7. Send result email (only if analysis succeeded)
        try:
            print("\n7. Sending results email...")
            self.send_results_email(full_analysis)
            print("   ✓ Email sent")
        except Exception as e:
            print(f"   Warning: Failed to send email: {e}")

        # 8. Mark original email as read
        self.email_monitor.mark_as_read(message_id)
        print("   ✓ Marked email as read")

        print(f"\n{'='*60}")
        print(f"Analysis complete for {company_name}")
        print(f"{'='*60}\n")

        return full_analysis

    def send_results_email(self, analysis: Dict):
        """
        Send analysis results via email.

        Args:
            analysis: Full analysis dict
        """
        recommendation = analysis['recommendation']
        company_name = recommendation['company_name']

        subject = f"[AgenticInvestor] {recommendation['recommendation']} - {company_name}"

        body = self.investment_scorer.format_recommendation_email(
            recommendation,
            analysis['company_research'],
            analysis['founder_research']
        )

        # Add analysis file path
        body += f"\n\nFull analysis saved to: {analysis['analyzed_at']}"

        # Send email to self
        service = self.gmail.service or self.auth.get_gmail_service()
        user_info = service.users().getProfile(userId='me').execute()
        user_email = user_info['emailAddress']

        self.gmail.send_message(
            to=user_email,
            subject=subject,
            body=body
        )

    def run_once(self, silent_if_empty: bool = True, backfill_days: int = 0):
        """
        Process all unread investment emails once.

        Args:
            silent_if_empty: If True, don't print anything when no emails found
            backfill_days: If > 0, also process emails from past N days (not just unread)
        """
        # Check labeled emails
        labeled_emails = self.email_monitor.get_unread_emails()

        # Check ALL emails from user (unread only, unless backfilling)
        user_emails = self.email_monitor.get_all_emails_from_user(
            only_unread=(backfill_days == 0),
            days_back=max(7, backfill_days) if backfill_days > 0 else 7
        )

        # Filter user emails for investment-related content
        investment_emails = []
        for email in user_emails:
            try:
                details = self.email_monitor.get_email_details(email['id'])
                if self.email_monitor.is_investment_related(details):
                    investment_emails.append(email)
            except Exception as e:
                print(f"Error checking email {email['id']}: {e}")

        # Combine and deduplicate
        all_email_ids = set()
        all_emails = []

        for email in labeled_emails + investment_emails:
            if email['id'] not in all_email_ids:
                all_email_ids.add(email['id'])
                all_emails.append(email)

        if not all_emails:
            if not silent_if_empty:
                print("No investment emails found.")
            return

        print(f"Found {len(all_emails)} investment email(s) to process")
        if labeled_emails:
            print(f"  - {len(labeled_emails)} from 'Investment Review' label")
        if investment_emails:
            print(f"  - {len(investment_emails)} detected from your emails")
        if backfill_days > 0:
            print(f"  - Including emails from past {backfill_days} days")
        print()

        success_count = 0
        for email in all_emails:
            try:
                self.process_email(email['id'])
                success_count += 1
            except Exception as e:
                error_msg = str(e)
                # Check for API credit errors - silently skip these
                if 'credit balance is too low' in error_msg or 'invalid_request_error' in error_msg:
                    print(f"Skipping email {email['id']}: API credits insufficient")
                    # Mark as read so we don't retry forever
                    self.email_monitor.mark_as_read(email['id'])
                    continue

                print(f"Error processing email {email['id']}: {e}")
                import traceback
                traceback.print_exc()

        if success_count > 0:
            print(f"\nSuccessfully processed {success_count} email(s)")

    def run_daemon(self):
        """Run continuously, checking for new emails periodically."""
        check_interval = self.config['gmail']['check_interval']

        print(f"Starting AgenticInvestor daemon...")
        print(f"Checking for emails every {check_interval} seconds")
        print(f"Press Ctrl+C to stop\n")

        try:
            while True:
                self.run_once()
                print(f"Sleeping for {check_interval} seconds...")
                time.sleep(check_interval)
        except KeyboardInterrupt:
            print("\nStopping daemon...")


def main():
    parser = argparse.ArgumentParser(description='AgenticInvestor - AI Investment Analysis')
    parser.add_argument('--once', action='store_true', help='Process emails once and exit')
    parser.add_argument('--daemon', action='store_true', help='Run continuously')
    parser.add_argument('--email-id', help='Process specific email ID')
    parser.add_argument('--backfill', type=int, metavar='DAYS', help='Backfill emails from past N days')
    parser.add_argument('--config', help='Path to config file')

    args = parser.parse_args()

    agent = AgenticInvestor(config_path=args.config)

    if args.email_id:
        agent.process_email(args.email_id)
    elif args.daemon:
        agent.run_daemon()
    elif args.backfill:
        agent.run_once(silent_if_empty=False, backfill_days=args.backfill)
    else:  # Default to --once
        agent.run_once()


if __name__ == '__main__':
    main()
