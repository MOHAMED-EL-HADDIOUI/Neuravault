"""
Data Quality Validation Service
Validates document content before processing to prevent garbage data
"""

import re
from typing import Tuple, Optional
from langdetect import detect, LangDetectException


class DataQualityValidator:
    """Service for validating document content quality"""

    MIN_TEXT_LENGTH = 100  # Minimum characters
    MAX_TEXT_LENGTH = 10_000_000  # 10MB of text
    MIN_WORD_COUNT = 20
    SUPPORTED_LANGUAGES = {'en', 'es', 'fr', 'de', 'it', 'pt', 'nl', 'ru', 'zh-cn', 'zh-tw', 'ja', 'ko'}

    @staticmethod
    def validate_text_length(text: str) -> Tuple[bool, Optional[str]]:
        """
        Validate text length is within acceptable range
        Returns (is_valid, error_message)
        """
        length = len(text.strip())

        if length < DataQualityValidator.MIN_TEXT_LENGTH:
            return False, f"Text too short ({length} chars). Minimum {DataQualityValidator.MIN_TEXT_LENGTH} characters required."

        if length > DataQualityValidator.MAX_TEXT_LENGTH:
            return False, f"Text too long ({length} chars). Maximum {DataQualityValidator.MAX_TEXT_LENGTH} characters allowed."

        return True, None

    @staticmethod
    def validate_word_count(text: str) -> Tuple[bool, Optional[str]]:
        """
        Validate document has minimum word count
        Returns (is_valid, error_message)
        """
        words = text.split()
        word_count = len(words)

        if word_count < DataQualityValidator.MIN_WORD_COUNT:
            return False, f"Too few words ({word_count}). Minimum {DataQualityValidator.MIN_WORD_COUNT} words required."

        return True, None

    @staticmethod
    def detect_language(text: str) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Detect document language
        Returns (is_supported, language_code, error_message)
        """
        try:
            # Use first 1000 chars for detection (faster)
            sample = text[:1000]
            lang = detect(sample)

            if lang not in DataQualityValidator.SUPPORTED_LANGUAGES:
                return False, lang, f"Language '{lang}' is not supported. Supported languages: {', '.join(DataQualityValidator.SUPPORTED_LANGUAGES)}"

            return True, lang, None

        except LangDetectException:
            return False, None, "Could not detect language. Text may be too short or contain invalid characters."

    @staticmethod
    def validate_encoding(text: str) -> Tuple[bool, Optional[str]]:
        """
        Validate text encoding is valid UTF-8
        Returns (is_valid, error_message)
        """
        try:
            # Try to encode/decode to verify valid UTF-8
            text.encode('utf-8').decode('utf-8')
            return True, None
        except (UnicodeDecodeError, UnicodeEncodeError) as e:
            return False, f"Invalid text encoding: {str(e)}"

    @staticmethod
    def check_content_quality(text: str) -> Tuple[bool, Optional[str]]:
        """
        Check if content appears to be meaningful text
        Detects gibberish, excessive special characters, etc.
        Returns (is_valid, error_message)
        """
        # Check for excessive special characters
        special_char_ratio = len(re.findall(r'[^a-zA-Z0-9\s]', text)) / len(text)
        if special_char_ratio > 0.5:
            return False, "Content contains too many special characters (>50%). May be corrupted or binary data."

        # Check for excessive whitespace
        whitespace_ratio = len(re.findall(r'\s', text)) / len(text)
        if whitespace_ratio > 0.8:
            return False, "Content is mostly whitespace (>80%). May be empty or corrupted."

        # Check for repeated characters (gibberish detection)
        repeated_chars = re.findall(r'(.)\1{10,}', text)
        if repeated_chars:
            return False, f"Content contains excessive repeated characters. May be corrupted."

        return True, None

    @staticmethod
    def validate_document(text: str) -> Tuple[bool, list[str], dict]:
        """
        Run all validation checks on document text
        Returns (is_valid, errors, metadata)
        """
        errors = []
        metadata = {
            'text_length': len(text),
            'word_count': len(text.split()),
            'language': None,
        }

        # Text length validation
        is_valid, error = DataQualityValidator.validate_text_length(text)
        if not is_valid:
            errors.append(error)

        # Word count validation
        is_valid, error = DataQualityValidator.validate_word_count(text)
        if not is_valid:
            errors.append(error)

        # Encoding validation
        is_valid, error = DataQualityValidator.validate_encoding(text)
        if not is_valid:
            errors.append(error)

        # Language detection
        is_supported, lang, error = DataQualityValidator.detect_language(text)
        metadata['language'] = lang
        if not is_supported and error:
            errors.append(error)

        # Content quality check
        is_valid, error = DataQualityValidator.check_content_quality(text)
        if not is_valid:
            errors.append(error)

        return len(errors) == 0, errors, metadata
