"""
Company Research Module

Conducts comprehensive research on investment opportunities.
"""

import os
from typing import Dict, List
from anthropic import Anthropic


class CompanyResearcher:
    """Researches companies for investment analysis."""

    def __init__(self, api_key: str = None, model: str = "claude-sonnet-4-5-20250929"):
        """
        Initialize company researcher.

        Args:
            api_key: Anthropic API key (defaults to ANTHROPIC_API_KEY env var)
            model: Claude model to use
        """
        self.client = Anthropic(api_key=api_key or os.getenv('ANTHROPIC_API_KEY'))
        self.model = model

    def research_company(self, company_info: Dict, web_search_available: bool = True) -> Dict:
        """
        Research a company using available information and web search.

        Args:
            company_info: Dict with company_name, email_body, website, etc.
            web_search_available: Whether web search is available (Claude tool)

        Returns:
            Dict with research findings
        """
        company_name = company_info.get('company_name', 'Unknown Company')
        email_body = company_info.get('email_body', '')
        website = company_info.get('potential_website', '')

        prompt = f"""You are an expert investment analyst. Research the following company and provide a comprehensive analysis.

Company: {company_name}
Website: {website or 'Not provided'}

Email Context:
{email_body[:2000]}

Please research and analyze:

1. **Company Overview**
   - What does the company do?
   - What problem are they solving?
   - What is their value proposition?

2. **Market Opportunity**
   - Market size (TAM/SAM/SOM if available)
   - Market growth trends
   - Target customer segments

3. **Competitive Landscape**
   - Key competitors
   - Competitive advantages/disadvantages
   - Market positioning

4. **Business Model**
   - Revenue model
   - Unit economics (if available)
   - Go-to-market strategy

5. **Traction & Validation**
   - Customer count, revenue, growth metrics
   - Notable partnerships or customers
   - Product/market fit indicators

6. **Funding History**
   - Previous funding rounds
   - Notable investors
   - Current valuation (if public)

{"Use web search to gather additional information about this company, its market, and competitors." if web_search_available else ""}

Provide a structured analysis with clear sections. Be objective and note when information is not available.
"""

        if web_search_available:
            # Use Claude with web search
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4000,
                tools=[{"type": "web_search"}],
                messages=[{"role": "user", "content": prompt}]
            )
        else:
            # Use Claude without web search
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4000,
                messages=[{"role": "user", "content": prompt}]
            )

        analysis_text = ""
        for block in response.content:
            if block.type == "text":
                analysis_text += block.text

        return {
            'company_name': company_name,
            'analysis': analysis_text,
            'research_method': 'web_search' if web_search_available else 'email_only'
        }

    def analyze_market_size(self, company_name: str, industry: str) -> Dict:
        """
        Analyze market size and opportunity.

        Args:
            company_name: Company name
            industry: Industry/sector

        Returns:
            Dict with market analysis
        """
        prompt = f"""Research the market opportunity for {company_name} in the {industry} industry.

Provide:
1. Total Addressable Market (TAM)
2. Serviceable Addressable Market (SAM)
3. Serviceable Obtainable Market (SOM)
4. Market growth rate and trends
5. Key market drivers

Use web search to find recent market research and data.
"""

        response = self.client.messages.create(
            model=self.model,
            max_tokens=2000,
            tools=[{"type": "web_search"}],
            messages=[{"role": "user", "content": prompt}]
        )

        market_analysis = ""
        for block in response.content:
            if block.type == "text":
                market_analysis += block.text

        return {
            'company': company_name,
            'industry': industry,
            'market_analysis': market_analysis
        }


if __name__ == '__main__':
    # Test
    researcher = CompanyResearcher()

    test_company = {
        'company_name': 'Acme AI Corp',
        'email_body': 'Acme AI is building next-generation customer service automation using LLMs...',
        'potential_website': 'https://acme-ai.example.com'
    }

    result = researcher.research_company(test_company, web_search_available=False)
    print(f"Research completed for {result['company_name']}")
    print(f"Analysis length: {len(result['analysis'])} characters")
