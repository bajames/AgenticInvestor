"""
Research Paper Analyzer Module

Analyzes academic papers for commercial/investment potential.
"""

import os
from typing import Dict
from anthropic import Anthropic


class PaperAnalyzer:
    """Analyzes research papers for investment opportunities."""

    def __init__(self, api_key: str = None, model: str = "claude-sonnet-4-5-20250929"):
        """
        Initialize paper analyzer.

        Args:
            api_key: Anthropic API key
            model: Claude model to use
        """
        self.client = Anthropic(api_key=api_key or os.getenv('ANTHROPIC_API_KEY'))
        self.model = model

    def analyze_paper(self, paper_content: str, paper_title: str = "Unknown",
                     authors: str = "", paper_url: str = "") -> Dict:
        """
        Analyze a research paper for commercial and investment potential.

        Args:
            paper_content: Full text or abstract of the paper
            paper_title: Title of the paper
            authors: Paper authors
            paper_url: URL to paper (arXiv, journal, etc.)

        Returns:
            Dict with analysis and investment assessment
        """
        prompt = f"""You are an expert investment analyst with deep technical knowledge evaluating research papers for commercial potential.

Paper Title: {paper_title}
Authors: {authors or "Not provided"}
URL: {paper_url or "Not provided"}

Paper Content:
{paper_content[:20000]}  # Limit to avoid token limits

Analyze this research paper and evaluate its investment/commercialization potential:

1. **Technical Innovation**
   - What is novel about this research?
   - How significant is the technical breakthrough?
   - What problem does it solve?
   - How does it compare to existing approaches?

2. **Commercial Viability**
   - Is there a clear path to commercialization?
   - What would a product/service based on this look like?
   - Who would be the customers?
   - What's the potential market size?

3. **Competitive Advantages**
   - What makes this defensible?
   - Are there patents or IP mentioned?
   - How difficult would this be to replicate?
   - What's the moat?

4. **Implementation Challenges**
   - What are the technical barriers to commercialization?
   - Resource requirements (compute, data, expertise)?
   - Regulatory or safety concerns?
   - Time to market estimate?

5. **Team & Credibility**
   - Author backgrounds and reputation (if known)
   - Institution quality
   - Previous publications/track record

6. **Investment Potential Assessment**
   Rate on 0-10 scale:
   - Technical Novelty: X/10
   - Commercial Viability: X/10
   - Market Opportunity: X/10
   - Team Strength: X/10
   - Overall Investment Potential: X/10

7. **Investable Opportunity?**
   - YES: Clear path to commercial application with significant market
   - MAYBE: Interesting technology but unclear commercialization path
   - NO: Pure research with limited commercial application

8. **Recommended Next Steps**
   If investable, what should be done next?
   - Talk to authors about spinning out a company?
   - License the technology?
   - Build a team around this research?
   - Wait for further validation?

9. **Similar Companies/Technologies**
   What existing companies or technologies are in this space?

10. **Key Risks**
    What could prevent this from becoming a successful business?

Provide a comprehensive analysis. Be honest about limitations and risks. Think like a technical VC evaluating a potential investment.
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
            'paper_title': paper_title,
            'authors': authors,
            'paper_url': paper_url,
            'analysis': analysis
        }

    def generate_investment_summary(self, paper_analysis: Dict) -> str:
        """
        Generate a concise investment summary from paper analysis.

        Args:
            paper_analysis: Output from analyze_paper()

        Returns:
            Formatted summary text
        """
        prompt = f"""Based on this research paper analysis, create a concise 3-paragraph investment summary:

{paper_analysis['analysis']}

Format as:

**VERDICT: [YES/MAYBE/NO] - [One sentence]**

**Key Opportunity:** [2-3 sentences on why this could be valuable commercially]

**Action Items:** [Bulleted list of next steps if worth pursuing]

Keep it concise and actionable.
"""

        response = self.client.messages.create(
            model=self.model,
            max_tokens=1000,
            messages=[{"role": "user", "content": prompt}]
        )

        return response.content[0].text


if __name__ == '__main__':
    # Test
    analyzer = PaperAnalyzer()

    sample_paper = """
    Title: Attention Is All You Need

    Abstract: We propose a new network architecture, the Transformer, based solely on
    attention mechanisms, dispensing with recurrence and convolutions entirely.
    Experiments on two machine translation tasks show these models to be superior
    in quality while being more parallelizable and requiring significantly less time
    to train...
    """

    result = analyzer.analyze_paper(sample_paper, "Attention Is All You Need",
                                    "Vaswani et al.")
    print("Analysis completed")
    print(f"Analysis length: {len(result['analysis'])} characters")
