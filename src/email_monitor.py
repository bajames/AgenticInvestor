"""
Email Monitor Module

Monitors Gmail for forwarded investment emails and extracts relevant information.
"""

import sys
import base64
import re
from typing import List, Dict, Optional
from pathlib import Path

# Add google_integration to path
sys.path.insert(0, '/workspace/group/google_integration')
from integrations.google import GoogleAuthManager, GmailClient


class EmailMonitor:
    """Monitors Gmail for investment-related emails."""

    def __init__(self, label_name: str = "Investment Review"):
        """
        Initialize email monitor.

        Args:
            label_name: Gmail label to monitor for investment emails
        """
        self.label_name = label_name
        self.auth = GoogleAuthManager()
        self.gmail = GmailClient(self.auth)
        self.label_id = None

    def get_label_id(self) -> Optional[str]:
        """Get the Gmail label ID for the investment label."""
        if self.label_id:
            return self.label_id

        service = self.gmail.service or self.auth.get_gmail_service()
        labels = service.users().labels().list(userId='me').execute()

        for label in labels.get('labels', []):
            if label['name'] == self.label_name:
                self.label_id = label['id']
                return self.label_id

        # Create label if it doesn't exist
        label_object = {
            'name': self.label_name,
            'labelListVisibility': 'labelShow',
            'messageListVisibility': 'show'
        }
        created = service.users().labels().create(userId='me', body=label_object).execute()
        self.label_id = created['id']
        print(f"Created Gmail label: {self.label_name}")
        return self.label_id

    def get_unread_emails(self) -> List[Dict]:
        """
        Get unread emails from the investment label.

        Returns:
            List of email metadata dicts
        """
        label_id = self.get_label_id()
        messages = self.gmail.list_messages(
            query=f'label:{label_id} is:unread',
            max_results=50
        )

        return messages

    def get_all_emails_from_user(self, from_email: str = "bajames@gmail.com",
                                  days_back: int = 7, only_unread: bool = True) -> List[Dict]:
        """
        Get all emails from user (will filter for investment content later).

        Args:
            from_email: Email address to filter emails from
            days_back: How many days back to search
            only_unread: If True, only get unread emails

        Returns:
            List of email metadata dicts
        """
        query_parts = [f'from:{from_email}']

        if only_unread:
            query_parts.append('is:unread')
        else:
            # Search recent emails (last N days)
            import datetime
            date_from = (datetime.datetime.now() - datetime.timedelta(days=days_back)).strftime('%Y/%m/%d')
            query_parts.append(f'after:{date_from}')

        query = ' '.join(query_parts)

        messages = self.gmail.list_messages(
            query=query,
            max_results=100
        )

        return messages

    def is_investment_related(self, email_details: Dict) -> bool:
        """
        Determine if an email is investment-related (pitch or research paper).

        Args:
            email_details: Email details dict

        Returns:
            True if investment-related, False otherwise
        """
        subject = email_details.get('subject', '').lower()
        body = email_details.get('body', '').lower()

        # Check for attachments that might be pitch decks or papers
        has_pitch_attachment = any(
            att['filename'].lower().endswith(('.pdf', '.pptx', '.ppt'))
            for att in email_details.get('attachments', [])
        )

        investment_keywords = [
            'investment', 'pitch', 'deck', 'funding', 'raise', 'round',
            'seed', 'series', 'venture', 'startup', 'portfolio', 'investor',
            'cap table', 'valuation', 'term sheet', 'due diligence',
            'fundraising', 'pre-seed', 'angel', 'vc', 'equity'
        ]

        # Research paper indicators
        paper_keywords = [
            'arxiv', 'paper', 'research', 'novel', 'algorithm',
            'breakthrough', 'publication', 'journal', 'conference',
            'proceedings', 'abstract', 'preprint'
        ]

        # Check if any keyword appears in subject or body
        text_to_check = subject + ' ' + body[:1000]  # First 1000 chars of body

        has_investment_keywords = any(keyword in text_to_check for keyword in investment_keywords)
        has_paper_keywords = any(keyword in text_to_check for keyword in paper_keywords)

        return has_investment_keywords or has_paper_keywords or has_pitch_attachment

    def is_research_paper(self, email_details: Dict) -> bool:
        """
        Determine if an email contains a research paper.

        Args:
            email_details: Email details dict

        Returns:
            True if research paper, False otherwise
        """
        subject = email_details.get('subject', '').lower()
        body = email_details.get('body', '').lower()

        paper_indicators = [
            'arxiv', 'paper', 'research', 'abstract', 'preprint',
            'publication', 'journal', 'conference', 'proceedings',
            'doi:', 'arxiv.org'
        ]

        text_to_check = subject + ' ' + body[:1000]

        return any(indicator in text_to_check for indicator in paper_indicators)

    def get_email_details(self, message_id: str) -> Dict:
        """
        Extract detailed information from an email.

        Args:
            message_id: Gmail message ID

        Returns:
            Dict with email details: subject, from, body, attachments
        """
        message = self.gmail.get_message(message_id)

        headers = {h['name']: h['value'] for h in message['payload'].get('headers', [])}

        result = {
            'id': message_id,
            'subject': headers.get('Subject', ''),
            'from': headers.get('From', ''),
            'date': headers.get('Date', ''),
            'body': self._extract_body(message),
            'attachments': self._extract_attachments(message)
        }

        return result

    def _extract_body(self, message: Dict) -> str:
        """Extract email body text."""
        body = self.gmail.get_message_body(message['id'])
        return body

    def _extract_attachments(self, message: Dict) -> List[Dict]:
        """
        Extract attachment metadata from email.

        Returns:
            List of dicts with filename, mimeType, attachmentId
        """
        attachments = []

        def process_parts(parts):
            for part in parts:
                if part.get('filename'):
                    attachment = {
                        'filename': part['filename'],
                        'mimeType': part.get('mimeType', ''),
                        'attachmentId': part['body'].get('attachmentId', ''),
                        'size': part['body'].get('size', 0)
                    }
                    attachments.append(attachment)

                if 'parts' in part:
                    process_parts(part['parts'])

        if 'parts' in message['payload']:
            process_parts(message['payload']['parts'])

        return attachments

    def download_attachment(self, message_id: str, attachment_id: str, filename: str, save_path: Path) -> Path:
        """
        Download an email attachment.

        Args:
            message_id: Gmail message ID
            attachment_id: Attachment ID
            filename: Original filename
            save_path: Directory to save attachment

        Returns:
            Path to saved file
        """
        service = self.gmail.service or self.auth.get_gmail_service()

        attachment = service.users().messages().attachments().get(
            userId='me',
            messageId=message_id,
            id=attachment_id
        ).execute()

        file_data = base64.urlsafe_b64decode(attachment['data'])

        file_path = save_path / filename
        file_path.write_bytes(file_data)

        return file_path

    def mark_as_read(self, message_id: str):
        """Mark email as read."""
        self.gmail.mark_as_read(message_id)

    def extract_company_info(self, email_details: Dict) -> Dict:
        """
        Extract company information from email content.

        Args:
            email_details: Email details dict

        Returns:
            Dict with company_name, description, founders, website, etc.
        """
        subject = email_details['subject']
        body = email_details['body']

        # Try to extract company name from subject
        company_name = None

        # Common patterns: "Investment in XYZ", "XYZ - Pitch Deck", "[XYZ] Investment Opportunity"
        patterns = [
            r'Investment (?:in |opportunity[:\s]+)([A-Z][A-Za-z0-9\s&]+)',
            r'\[([A-Z][A-Za-z0-9\s&]+)\]',
            r'([A-Z][A-Za-z0-9\s&]+)(?:\s*[-–—]\s*(?:Pitch|Investment|Deck))',
            r'(?:Pitch|Investment|Deck)(?:\s*[-–—]\s*)([A-Z][A-Za-z0-9\s&]+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, subject)
            if match:
                company_name = match.group(1).strip()
                break

        # Extract URLs (potential website)
        urls = re.findall(r'https?://[^\s<>"]+', body)
        website = urls[0] if urls else None

        return {
            'company_name': company_name,
            'email_subject': subject,
            'email_from': email_details['from'],
            'email_body': body,
            'potential_website': website,
            'attachments': email_details['attachments']
        }


if __name__ == '__main__':
    # Test
    monitor = EmailMonitor()
    print(f"Label ID: {monitor.get_label_id()}")

    emails = monitor.get_unread_emails()
    print(f"Found {len(emails)} unread investment emails")

    if emails:
        details = monitor.get_email_details(emails[0]['id'])
        print(f"Subject: {details['subject']}")
        print(f"Attachments: {len(details['attachments'])}")

        company_info = monitor.extract_company_info(details)
        print(f"Company: {company_info['company_name']}")
