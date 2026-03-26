"""
Investment Scorer Module

Synthesizes research and generates investment recommendations.
"""

import os
import json
from typing import Dict
from anthropic import Anthropic


class InvestmentScorer:
    """Generates investment recommendations based on research."""

    def __init__(self, api_key: str = None, model: str = "claude-sonnet-4-5-20250929"):
        """
        Initialize investment scorer.

        Args:
            api_key: Anthropic API key
            model: Claude model to use
        """
        self.client = Anthropic(api_key=api_key or os.getenv('ANTHROPIC_API_KEY'))
        self.model = model

    def generate_recommendation(self, company_research: Dict, founder_research: Dict,
                               pitch_analysis: Dict = None, max_allocation: int = 100000) -> Dict:
        """
        Generate comprehensive investment recommendation.

        Args:
            company_research: Output from CompanyResearcher
            founder_research: Output from FounderResearcher
            pitch_analysis: Optional output from PitchAnalyzer
            max_allocation: Maximum suggested allocation in USD

        Returns:
            Dict with recommendation, confidence, allocation, reasoning
        """
        company_name = company_research.get('company_name', 'Unknown')

        prompt = f"""You are a senior investment analyst providing a recommendation on whether to invest in {company_name}.

You have conducted the following research:

=== COMPANY RESEARCH ===
{company_research.get('analysis', 'Not available')}

=== FOUNDER RESEARCH ===
{founder_research.get('research', 'Not available')}

{"=== PITCH DECK ANALYSIS ===" if pitch_analysis else ""}
{pitch_analysis.get('pitch_analysis', '') if pitch_analysis else ''}

Based on this research, provide an investment recommendation in the following JSON format:

{{
  "recommendation": "INVEST" | "PASS" | "MORE_INFO_NEEDED",
  "confidence": 0.75,  // 0.0 to 1.0 scale
  "suggested_allocation": 50000,  // USD amount, max {max_allocation}
  "investment_thesis": "2-3 sentence summary of why invest/pass",
  "strengths": [
    "Bullet point 1",
    "Bullet point 2",
    "Bullet point 3"
  ],
  "concerns": [
    "Concern 1",
    "Concern 2"
  ],
  "key_risks": [
    "Risk 1",
    "Risk 2"
  ],
  "follow_up_questions": [
    "Question 1 to ask founders",
    "Question 2 to ask founders",
    "Question 3 to ask founders"
  ],
  "comparable_companies": [
    "Similar company 1",
    "Similar company 2"
  ],
  "estimated_timeline": "Expected time to exit or next milestone",
  "reasoning": "Detailed paragraph explaining the recommendation, confidence level, and suggested allocation amount"
}}

Guidelines:
- INVEST: Strong opportunity with acceptable risk. Confidence > 0.6
- PASS: Too risky, poor fit, or better opportunities elsewhere. Confidence can be high (certain it's a pass)
- MORE_INFO_NEEDED: Insufficient data to make decision. Confidence < 0.5

- Suggested allocation:
  - Should be proportional to confidence and opportunity size
  - Factor in: team strength, market size, traction, competitive position
  - Max allocation: ${max_allocation}
  - If PASS, allocation = 0
  - If MORE_INFO_NEEDED, allocation = 0 or very small exploratory amount

Be honest and objective. Don't sugarcoat concerns. Investment decisions require clear-eyed analysis.

Return ONLY the JSON object, no other text.
"""

        response = self.client.messages.create(
            model=self.model,
            max_tokens=2500,
            messages=[{"role": "user", "content": prompt}]
        )

        response_text = response.content[0].text

        # Extract JSON from response
        try:
            # Try to parse the entire response as JSON
            recommendation = json.loads(response_text)
        except json.JSONDecodeError:
            # If that fails, try to find JSON block
            import re
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                recommendation = json.loads(json_match.group(0))
            else:
                # Fallback to structured text
                recommendation = {
                    'recommendation': 'MORE_INFO_NEEDED',
                    'confidence': 0.0,
                    'suggested_allocation': 0,
                    'investment_thesis': 'Unable to parse recommendation',
                    'strengths': [],
                    'concerns': ['Failed to generate structured recommendation'],
                    'key_risks': [],
                    'follow_up_questions': [],
                    'comparable_companies': [],
                    'estimated_timeline': 'Unknown',
                    'reasoning': response_text
                }

        # Add metadata
        recommendation['company_name'] = company_name
        recommendation['max_allocation'] = max_allocation

        return recommendation

    def format_recommendation_email(self, recommendation: Dict, company_research: Dict,
                                   founder_research: Dict) -> str:
        """
        Format recommendation as email body.

        Args:
            recommendation: Output from generate_recommendation()
            company_research: Company research dict
            founder_research: Founder research dict

        Returns:
            Formatted email body text
        """
        rec = recommendation['recommendation']
        company = recommendation['company_name']
        confidence = recommendation['confidence']
        allocation = recommendation['suggested_allocation']

        emoji = "🟢" if rec == "INVEST" else "🔴" if rec == "PASS" else "🟡"

        email = f"""{emoji} INVESTMENT ANALYSIS: {company}

RECOMMENDATION: {rec}
Confidence: {confidence:.0%}
Suggested Allocation: ${allocation:,}

{recommendation.get('investment_thesis', '')}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

STRENGTHS
"""

        for strength in recommendation.get('strengths', []):
            email += f"\n• {strength}"

        email += "\n\nCONCERNS"
        for concern in recommendation.get('concerns', []):
            email += f"\n• {concern}"

        email += "\n\nKEY RISKS"
        for risk in recommendation.get('key_risks', []):
            email += f"\n• {risk}"

        if recommendation.get('follow_up_questions'):
            email += "\n\nFOLLOW-UP QUESTIONS"
            for q in recommendation['follow_up_questions']:
                email += f"\n• {q}"

        email += f"\n\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\nDETAILED REASONING\n\n{recommendation.get('reasoning', '')}"

        if recommendation.get('comparable_companies'):
            email += "\n\nCOMPARABLE COMPANIES\n"
            for comp in recommendation['comparable_companies']:
                email += f"• {comp}\n"

        email += f"\n\nESTIMATED TIMELINE\n{recommendation.get('estimated_timeline', 'Not specified')}"

        email += "\n\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        email += "Full research reports are attached.\n\n"
        email += "— AgenticInvestor"

        return email


if __name__ == '__main__':
    # Test
    scorer = InvestmentScorer()

    company_research = {
        'company_name': 'Acme AI',
        'analysis': 'Strong team, large market, early traction...'
    }

    founder_research = {
        'company_name': 'Acme AI',
        'research': 'Founders have strong backgrounds in AI/ML...'
    }

    rec = scorer.generate_recommendation(company_research, founder_research, max_allocation=100000)
    print(f"Recommendation: {rec['recommendation']}")
    print(f"Confidence: {rec['confidence']}")
    print(f"Allocation: ${rec['suggested_allocation']:,}")
