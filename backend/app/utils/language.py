"""
Spidy AI — Language Detector
Detects English, Telugu, and Tanglish (mixed Telugu+English) input.
Routes greetings, thanks, and farewells to lightweight handlers.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum


class Language(str, Enum):
    ENGLISH = "en"
    TELUGU = "te"
    TANGLISH = "tanglish"   # Telugu written in Latin script (romanized)
    MIXED = "mixed"


class Intent(str, Enum):
    GREETING = "greeting"
    FAREWELL = "farewell"
    THANKS = "thanks"
    QUESTION = "question"
    TASK = "task"
    GENERAL = "general"


@dataclass
class LanguageResult:
    language: Language
    intent: Intent
    confidence: float          # 0.0 – 1.0
    romanized_telugu: bool     # True if Tanglish detected


# ── Telugu Unicode range: \u0C00–\u0C7F ─────────────────────────────────────
_TELUGU_RE = re.compile(r"[\u0C00-\u0C7F]")

# Tanglish / romanized Telugu markers
_TANGLISH_KEYWORDS = {
    "nenu", "meeru", "meeru", "ela", "emi", "cheppandi", "cheyyi",
    "cheyyanundi", "cheyyadam", "antunnav", "annav", "unnav", "okka",
    "kuda", "aipoindhi", "aipoindi", "chala", "bagundi", "ledhu", "ledu",
    "ikkade", "akkade", "evaru", "enthuku", "manchi", "cheppandi", "aite",
    "ante", "okka", "vallake", "vallane", "vachindi", "vastundi", "cheyyali",
    "cheyyandi", "pampinchu", "idi", "adi", "atu", "itu", "vaste", "undi",
    "emundi", "cheyyadam", "seyyali", "seyyandi", "ila", "ela", "cheppinav",
    "niku", "naku", "miku", "maku", "meeru", "meru", "ra", "bro",
    "emanna", "emantav", "emantunnav", "cheppandi",
}

# English greetings
_EN_GREETINGS = {"hi", "hello", "hey", "howdy", "greetings", "good morning",
                  "good afternoon", "good evening", "what's up", "sup"}
_EN_FAREWELLS  = {"bye", "goodbye", "see you", "later", "take care", "farewell",
                  "cya", "gotta go", "ttyl"}
_EN_THANKS     = {"thanks", "thank you", "thank you so much", "thank u",
                  "thx", "ty", "many thanks", "appreciate it", "cheers"}

# Telugu/Tanglish greetings
_TE_GREETINGS  = {"namaste", "namasthe", "namaskar", "vanakam",
                  "hello nenu", "hi nenu", "em chestunnaru", "ela unnaru", "ela unnav"}
_TE_FAREWELLS  = {"veluthunna", "velthunna", "velthunnam", "bayaluthunna",
                  "seeyou", "see you ra", "bye ra", "bye bro", "vellu"}
_TE_THANKS     = {"thanks bro", "thanks ra", "dhanyavaadalu", "dhanyavadalu",
                  "chala thanks", "thank you bro", "thank you ra", "manchi chestunav"}


def _normalise(text: str) -> str:
    return text.lower().strip()


def _contains_telugu_unicode(text: str) -> bool:
    return bool(_TELUGU_RE.search(text))


def _tanglish_score(words: list[str]) -> float:
    """Fraction of words that are known Tanglish markers."""
    if not words:
        return 0.0
    hits = sum(1 for w in words if w in _TANGLISH_KEYWORDS)
    return hits / len(words)


def _clean_phrase(text: str) -> str:
    """Lowercase and strip punctuation for whole-utterance intent matching."""
    cleaned = re.sub(r"[^\w\s\u0C00-\u0C7F]", " ", text.lower())
    return " ".join(cleaned.split())


def _detect_intent(normalised: str) -> Intent:
    cleaned = _clean_phrase(normalised)
    words = cleaned.split()

    # Only short-circuit to canned intents when the message is a short standalone
    # greeting/farewell/thanks (prevents "which", "this", "security", "support" hijacks).
    if words and len(words) <= 4 and "?" not in normalised:
        if cleaned in (_EN_GREETINGS | _TE_GREETINGS):
            return Intent.GREETING
        if cleaned in (_EN_FAREWELLS | _TE_FAREWELLS):
            return Intent.FAREWELL
        if cleaned in (_EN_THANKS | _TE_THANKS):
            return Intent.THANKS

    if "?" in normalised or (
        words and words[0] in {"what", "how", "why", "when", "where", "who", "which", "em", "ela", "enti"}
    ):
        return Intent.QUESTION
    return Intent.GENERAL


def detect_language(text: str) -> LanguageResult:
    """
    Analyse a user message and return its language, intent, and confidence.

    Decision rules (in priority order):
    1. Contains Telugu Unicode → Language.TELUGU
    2. High Tanglish score     → Language.TANGLISH
    3. Some Tanglish words     → Language.MIXED
    4. Otherwise               → Language.ENGLISH
    """
    normalised = _normalise(text)
    words = normalised.split()
    intent = _detect_intent(normalised)

    if _contains_telugu_unicode(text):
        return LanguageResult(
            language=Language.TELUGU,
            intent=intent,
            confidence=0.95,
            romanized_telugu=False,
        )

    score = _tanglish_score(words)
    if score >= 0.35:
        return LanguageResult(
            language=Language.TANGLISH,
            intent=intent,
            confidence=min(0.5 + score, 0.99),
            romanized_telugu=True,
        )
    if score >= 0.10:
        return LanguageResult(
            language=Language.MIXED,
            intent=intent,
            confidence=0.6,
            romanized_telugu=True,
        )

    return LanguageResult(
        language=Language.ENGLISH,
        intent=intent,
        confidence=0.9,
        romanized_telugu=False,
    )


def get_system_language_note(result: LanguageResult) -> str:
    """
    Returns a system instruction snippet to inject into the AI prompt
    based on detected language so the model responds in kind.
    """
    if result.language == Language.TELUGU:
        return "Respond in Telugu (తెలుగు) language."
    if result.language in (Language.TANGLISH, Language.MIXED):
        return "The user is using Tanglish (Telugu written in English letters). Respond naturally in the same Tanglish style."
    return ""


# ── Canned responses for lightweight intents ────────────────────────────────
GREETING_RESPONSES: dict[Language, str] = {
    Language.ENGLISH:  "Hello! 👋 How can I help you today?",
    Language.TELUGU:   "నమస్కారం! 👋 నేను మీకు ఎలా సహాయం చేయగలను?",
    Language.TANGLISH: "Hello bro! 👋 Ela help cheyyanali niku?",
    Language.MIXED:    "Hey! 👋 Em cheyali niku?",
}

FAREWELL_RESPONSES: dict[Language, str] = {
    Language.ENGLISH:  "Goodbye! 👋 See you later!",
    Language.TELUGU:   "వెళ్ళొస్తాను! 👋 మళ్ళీ కలుద్దాం!",
    Language.TANGLISH: "Bye bro! 👋 Malli kaludham!",
    Language.MIXED:    "Bye! 👋 Take care ra!",
}

THANKS_RESPONSES: dict[Language, str] = {
    Language.ENGLISH:  "You're welcome! 😊 Let me know if you need anything else.",
    Language.TELUGU:   "మీకు స్వాగతం! 😊 మీకు ఏమైనా అవసరమైతే చెప్పండి.",
    Language.TANGLISH: "Welcome bro! 😊 Inka emi kavali aithe cheppandi.",
    Language.MIXED:    "Welcome! 😊 Inka emi kavali aithe cheppandi.",
}
