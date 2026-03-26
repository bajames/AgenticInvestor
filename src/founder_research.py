"""
Founder Research Module

Researches founders and team members for investment analysis.
"""

import os
from typing import Dict, List
from anthropic import Anthropic


class FounderResearcher:
    """Researches founders and team backgrounds."""

    def __init__(self, api_key: str = None, model: str = "claude-sonnet-4-5-20250929"):
        """
        Initialize founder researcher.

        Args:
            api_key: Anthropic API key
            model: Claude model to use
        """
        self.client = Anthropic(api_key=api_key or os.getenv('ANTHROPIC_API_KEY'))
        self.model = model

    def research_founders(self, company_name: str, founder_names: List[str] = None,
                         email_context: str = "") -> Dict:
        """
        Research founders and team members.

        Args:
            company_name: Company name
            founder_names: List of founder names (if known)
            email_context: Email body text for context

        Returns:
            Dict with founder research findings
        """
        founder_list = ", ".join(founder_names) if founder_names else "founders (names not provided)"

        prompt = f"""You are an expert investment analyst conducting due diligence on founders. Research the founder(s) of {company_name}.

{"Known founders: " + founder_list if founder_names else ""}

Email context:
{email_context[:1500]}

For each founder, research and analyze:

1. **Professional Background**
   - Educational background (universities, degrees)
   - Work experience and career progression
   - Relevant domain expertise
   - Notable achievements

2. **Entrepreneurial Track Record**
   - Previous companies founded
   - Outcomes of previous ventures (exits, failures, ongoing)
   - Roles in previous companies

3. **Technical/Industry Expertise**
   - Specific skills and expertise relevant to this venture
   - Publications, patents, or notable contributions
   - Industry reputation and recognition

4. **Team Composition**
   - Complementary skills among co-founders
   - Key hires and advisors
   - Team size and roles

5. **Red Flags & Concerns**
   - Any controversies or concerns
   - Gaps in experience
   - Team risks

6. **LinkedIn & Social Presence**
   - Network quality
   - Thought leadership
   - Community involvement

Use web search to find LinkedIn profiles, past ventures, interviews, and other public information.

Provide a balanced assessment with both strengths and concerns.
"""

        response = self.client.messages.create(
            model=self.model,
            max_tokens=4000,
            tools=[{"type": "web_search"}],
            messages=[{"role": "user", "content": prompt}]
        )

        research_text = ""
        for block in response.content:
            if block.type == "text":
                research_text += block.text

        return {
            'company_name': company_name,
            'founders': founder_names or [],
            'research': research_text
        }

    def assess_founder_credibility(self, founder_research: Dict) -> Dict:
        """
        Score founder credibility based on research.

        Args:
            founder_research: Output from research_founders()

        Returns:
            Dict with credibility scores and reasoning
        """
        prompt = f"""Based on the following founder research, provide a credibility assessment.

{founder_research['research']}

Provide:
1. **Credibility Score** (0-10 scale):
   - 0-3: Significant concerns
   - 4-6: Mixed background, moderate risk
   - 7-8: Strong background, low risk
   - 9-10: Exceptional background, very low risk

2. **Key Strengths** (bullet points)

3. **Key Concerns** (bullet points)

4. **Overall Assessment** (2-3 sentences)

Be honest and objective. If information is limited, note that as a risk factor.
"""

        response = self.client.messages.create(
            model=self.model,
            max_tokens=1500,
            messages=[{"role": "user", "content": prompt}]
        )

        assessment = response.content[0].text

        return {
            'company': founder_research['company_name'],
            'assessment': assessment
        }


if __name__ == '__main__':
    # Test
    researcher = FounderResearcher()

    result = researcher.research_founders(
        company_name="Acme AI Corp",
        founder_names=["Jane Smith", "John Doe"],
        email_context="Jane previously founded DataCorp (acquired by Google). John was CTO at TechStartup."
    )

    print(f"Founder research completed for {result['company_name']}")
    print(f"Research length: {len(result['research'])} characters")
