"""
ClosedLoop Data Minimization Validator.
Hard technical guardrail to ensure no free-text content (email body, Slack messages)
is ever ingested by the system, only metadata.
"""
from typing import Dict, Any, Optional
from loguru import logger

# Strict banned key list for free-text content
BANNED_CONTENT_KEYS = {
    "body", "content", "text", "message", "transcript", 
    "snippet", "html", "attachment", "raw", "notes"
}

# Maximum allowed length for any string value in metadata
# 150 chars is enough for a subject line, file name, or meeting title,
# but stops someone from smuggling a paragraph of Slack history.
MAX_STRING_LENGTH = 150

def validate_data_minimization(metadata: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """
    Validates a metadata payload against the strict data minimization policy.
    Raises ValueError if content smuggling is detected.
    """
    if not metadata:
        return metadata

    def check_dict(d: Dict[str, Any]):
        for key, value in d.items():
            # 1. Check for banned keys indicating content
            if key.lower() in BANNED_CONTENT_KEYS:
                logger.error(f"Data Minimization Violation: Banned content key '{key}' detected in payload.")
                raise ValueError(f"Payload rejected: Contains banned free-text content field '{key}'. ClosedLoop ingests metadata only.")
                
            # 2. Check for smuggled content via string length
            if isinstance(value, str):
                if len(value) > MAX_STRING_LENGTH:
                    logger.error(f"Data Minimization Violation: Smuggled content detected. Field '{key}' exceeds {MAX_STRING_LENGTH} characters.")
                    raise ValueError(f"Payload rejected: Field '{key}' exceeds maximum allowed length ({MAX_STRING_LENGTH} chars). Potential content smuggling detected.")
            
            # 3. Recursively check nested dicts
            elif isinstance(value, dict):
                check_dict(value)
                
            # 4. Recursively check lists of dicts
            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        check_dict(item)

    check_dict(metadata)
    return metadata
