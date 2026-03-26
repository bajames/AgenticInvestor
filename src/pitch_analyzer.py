"""
Pitch Deck Analyzer Module

Extracts and analyzes pitch deck content from PDF/PPTX files.
"""

import os
from pathlib import Path
from typing import Dict, List
from anthropic import Anthropic


class PitchAnalyzer:
    """Analyzes pitch deck documents."""

    def __init__(self, api_key: str = None, model: str = "claude-sonnet-4-5-20250929"):
        """
        Initialize pitch analyzer.

        Args:
            api_key: Anthropic API key
            model: Claude model to use
        """
        self.client = Anthropic(api_key=api_key or os.getenv('ANTHROPIC_API_KEY'))
        self.model = model

    def extract_text_from_pdf(self, pdf_path: Path) -> str:
        """
        Extract text from PDF file.

        Args:
            pdf_path: Path to PDF file

        Returns:
            Extracted text
        """
        try:
            import PyPDF2

            text = ""
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                for page in reader.pages[:50]:  # Limit to 50 pages
                    text += page.extract_text() + "\n\n"

            return text
        except ImportError:
            return "[PDF extraction requires PyPDF2 package]"
        except Exception as e:
            return f"[Error extracting PDF: {str(e)}]"

    def extract_text_from_pptx(self, pptx_path: Path) -> str:
        """
        Extract text from PowerPoint file.

        Args:
            pptx_path: Path to PPTX file

        Returns:
            Extracted text
        """
        try:
            from pptx import Presentation

            text = ""
            prs = Presentation(pptx_path)

            for i, slide in enumerate(prs.slides[:50]):  # Limit to 50 slides
                text += f"\n--- Slide {i+1} ---\n"
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        text += shape.text + "\n"

            return text
        except ImportError:
            return "[PPTX extraction requires python-pptx package]"
        except Exception as e:
            return f"[Error extracting PPTX: {str(e)}]"

    def analyze_pitch_deck(self, pitch_content: str, company_name: str = "Unknown") -> Dict:
        """
        Analyze pitch deck content.

        Args:
            pitch_content: Extracted text from pitch deck
            company_name: Company name

        Returns:
            Dict with pitch analysis
        """
        prompt = f"""You are an expert investor analyzing a pitch deck for {company_name}.

Pitch Deck Content:
{pitch_content[:15000]}  # Limit to ~15k chars to avoid token limits

Analyze the pitch deck and extract:

1. **Problem Statement**
   - What problem is being solved?
   - How big/painful is the problem?

2. **Solution**
   - What is the product/service?
   - How does it solve the problem?
   - Key features and differentiators

3. **Market Opportunity**
   - Target market and size (TAM/SAM/SOM)
   - Market trends and growth

4. **Business Model**
   - How do they make money?
   - Pricing strategy
   - Unit economics

5. **Traction**
   - Revenue, users, customers
   - Growth metrics
   - Key milestones achieved

6. **Competition**
   - Competitors mentioned
   - Competitive advantages claimed

7. **Team**
   - Founder backgrounds
   - Key team members
   - Advisors

8. **Financials**
   - Current revenue/burn rate
   - Projections
   - Use of funds

9. **Ask**
   - Funding amount requested
   - Valuation (if mentioned)
   - What the funds will be used for

10. **Red Flags & Concerns**
    - Missing information
    - Unrealistic claims
    - Weaknesses in the pitch

Provide a structured analysis with specific details from the deck. Note where information is missing.
"""

        response = self.client.messages.create(
            model=self.model,
            max_tokens=4000,
            messages=[{"role": "user", "content": prompt}]
        )

        analysis = ""
        for block in response.content:
            if block.type == "text":
                analysis += block.text

        return {
            'company_name': company_name,
            'pitch_analysis': analysis
        }

    def process_attachment(self, attachment_path: Path, company_name: str) -> Dict:
        """
        Process pitch deck attachment (PDF or PPTX).

        Args:
            attachment_path: Path to attachment file
            company_name: Company name

        Returns:
            Dict with extracted content and analysis
        """
        file_ext = attachment_path.suffix.lower()

        if file_ext == '.pdf':
            content = self.extract_text_from_pdf(attachment_path)
        elif file_ext in ['.ppt', '.pptx']:
            content = self.extract_text_from_pptx(attachment_path)
        else:
            return {
                'error': f'Unsupported file type: {file_ext}',
                'company_name': company_name
            }

        if not content or content.startswith('['):
            return {
                'error': 'Failed to extract content',
                'company_name': company_name,
                'extraction_message': content
            }

        analysis = self.analyze_pitch_deck(content, company_name)

        return {
            **analysis,
            'extracted_content': content[:5000],  # First 5k chars for reference
            'file_type': file_ext,
            'file_name': attachment_path.name
        }


if __name__ == '__main__':
    # Test
    analyzer = PitchAnalyzer()

    # Test with sample text
    sample_pitch = """
    Slide 1: Acme AI - Revolutionizing Customer Service

    Slide 2: The Problem
    - Customer service costs businesses $1.3T annually
    - 80% of queries are repetitive
    - Average wait time: 5 minutes

    Slide 3: Our Solution
    - AI-powered customer service automation
    - Reduces costs by 70%
    - 24/7 availability

    Slide 4: Market Opportunity
    - TAM: $50B
    - Growing at 15% CAGR

    Slide 5: Traction
    - 10 paying customers
    - $200k ARR
    - 30% MoM growth

    Slide 6: The Ask
    - Raising $2M seed round
    - $10M post-money valuation
    """

    result = analyzer.analyze_pitch_deck(sample_pitch, "Acme AI")
    print("Analysis completed")
    print(f"Analysis length: {len(result['pitch_analysis'])} characters")
