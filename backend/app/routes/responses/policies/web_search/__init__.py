from .platforms import (
    PLATFORM_DOMAIN_RULES,
    PLATFORM_SEARCH_INTENT_TERMS,
    extract_platform_domains,
)
from .policy import decide_web_search_policy
from .prototypes import WEB_PROTOTYPES
from .terms import FORCE_HIGH_SIGNAL_NAMES, WEB_TERM_GROUPS

__all__ = [
    "FORCE_HIGH_SIGNAL_NAMES",
    "PLATFORM_DOMAIN_RULES",
    "PLATFORM_SEARCH_INTENT_TERMS",
    "WEB_PROTOTYPES",
    "WEB_TERM_GROUPS",
    "decide_web_search_policy",
    "extract_platform_domains",
]
