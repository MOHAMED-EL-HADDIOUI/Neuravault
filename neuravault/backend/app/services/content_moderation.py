"""
Content Moderation Service
Detects toxic, harmful, or inappropriate content using Perspective API
"""

import logging
from typing import Dict, List, Optional, Tuple
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import settings
from app.core.timeouts import create_async_client

logger = logging.getLogger(__name__)


class ContentModerationService:
    """Service for moderating user-generated content"""

    # Perspective API endpoint
    PERSPECTIVE_API_URL = "https://commentanalyzer.googleapis.com/v1alpha1/comments:analyze"

    # Toxicity thresholds (0.0 to 1.0)
    TOXICITY_THRESHOLD = 0.7
    SEVERE_TOXICITY_THRESHOLD = 0.5
    IDENTITY_ATTACK_THRESHOLD = 0.7
    INSULT_THRESHOLD = 0.7
    PROFANITY_THRESHOLD = 0.7
    THREAT_THRESHOLD = 0.7

    @staticmethod
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def analyze_text(text: str) -> Dict[str, float]:
        """
        Analyze text for toxicity using Perspective API
        Returns scores for various attributes (0.0 to 1.0)
        """
        if not settings.PERSPECTIVE_API_KEY:
            # If no API key, return safe scores (moderation disabled)
            return {
                'TOXICITY': 0.0,
                'SEVERE_TOXICITY': 0.0,
                'IDENTITY_ATTACK': 0.0,
                'INSULT': 0.0,
                'PROFANITY': 0.0,
                'THREAT': 0.0,
            }

        request_data = {
            'comment': {'text': text},
            'languages': ['en'],
            'requestedAttributes': {
                'TOXICITY': {},
                'SEVERE_TOXICITY': {},
                'IDENTITY_ATTACK': {},
                'INSULT': {},
                'PROFANITY': {},
                'THREAT': {},
            }
        }

        async with create_async_client(timeout="fast") as client:
            response = await client.post(
                f"{ContentModerationService.PERSPECTIVE_API_URL}?key={settings.PERSPECTIVE_API_KEY}",
                json=request_data,
            )
            response.raise_for_status()
            data = response.json()

        # Extract scores
        scores = {}
        for attribute, result in data.get('attributeScores', {}).items():
            scores[attribute] = result['summaryScore']['value']

        return scores

    @staticmethod
    def check_content(scores: Dict[str, float]) -> Tuple[bool, List[str]]:
        """
        Check if content violates moderation policies
        Returns (is_safe, violations)
        """
        violations = []

        if scores.get('TOXICITY', 0) >= ContentModerationService.TOXICITY_THRESHOLD:
            violations.append('toxic language')

        if scores.get('SEVERE_TOXICITY', 0) >= ContentModerationService.SEVERE_TOXICITY_THRESHOLD:
            violations.append('severe toxicity')

        if scores.get('IDENTITY_ATTACK', 0) >= ContentModerationService.IDENTITY_ATTACK_THRESHOLD:
            violations.append('identity-based attack')

        if scores.get('INSULT', 0) >= ContentModerationService.INSULT_THRESHOLD:
            violations.append('insults')

        if scores.get('PROFANITY', 0) >= ContentModerationService.PROFANITY_THRESHOLD:
            violations.append('profanity')

        if scores.get('THREAT', 0) >= ContentModerationService.THREAT_THRESHOLD:
            violations.append('threats')

        is_safe = len(violations) == 0
        return is_safe, violations

    @staticmethod
    async def moderate_content(text: str) -> Tuple[bool, Optional[str], Dict[str, float]]:
        """
        Moderate content and return result
        Returns (is_safe, reason, scores)
        """
        try:
            if not settings.PERSPECTIVE_API_KEY:
                is_clean, found_words = ContentModerationService.simple_profanity_filter(text)
                if not is_clean:
                    return (
                        False,
                        f"Content contains prohibited terms: {', '.join(found_words)}",
                        {"PROFANITY": 1.0},
                    )
                return True, None, {"PROFANITY": 0.0}

            scores = await ContentModerationService.analyze_text(text)
            is_safe, violations = ContentModerationService.check_content(scores)

            if not is_safe:
                reason = f"Content contains: {', '.join(violations)}"
                return False, reason, scores

            return True, None, scores

        except Exception as e:
            # Log error but don't block content on moderation failure
            logger.warning("content_moderation_error", extra={"error": str(e)})
            return True, None, {}

    @staticmethod
    def simple_profanity_filter(text: str) -> Tuple[bool, List[str]]:
        """
        Simple profanity filter as fallback when Perspective API is unavailable
        Returns (is_clean, found_words)
        """
        # Basic profanity list (extend as needed)
        profanity_list = {
            'fuck', 'shit', 'bitch', 'asshole', 'damn', 'crap',
            'bastard', 'dick', 'pussy', 'cock', 'slut', 'whore'
        }

        text_lower = text.lower()
        found_words = [word for word in profanity_list if word in text_lower]

        return len(found_words) == 0, found_words
