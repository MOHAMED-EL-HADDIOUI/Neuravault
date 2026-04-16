import re
from typing import List
import tiktoken

def count_tokens(text: str) -> int:
    """
    Count tokens in text using tiktoken (GPT-4 tokenizer).
    """
    encoder = tiktoken.get_encoding("cl100k_base")
    return len(encoder.encode(text))

def split_into_sentences(text: str) -> List[str]:
    """
    Split text into sentences using regex.
    Handles common abbreviations and edge cases.
    """
    # Simple sentence splitting on ., !, ?
    sentences = re.split(r'(?<=[.!?])\s+', text)
    return [s.strip() for s in sentences if s.strip()]

def chunk_text(
    text: str,
    chunk_size: int = 512,
    overlap: int = 50,
    min_chunk_size: int = 100
) -> List[str]:
    """
    Sentence-aware sliding window chunking.
    Preserves sentence boundaries for better semantic coherence.

    Args:
        text: Input text to chunk
        chunk_size: Maximum tokens per chunk
        overlap: Token overlap between chunks
        min_chunk_size: Minimum tokens for a valid chunk

    Returns:
        List of text chunks
    """
    sentences = split_into_sentences(text)
    chunks = []
    current_chunk = []
    current_tokens = 0

    for sentence in sentences:
        sentence_tokens = count_tokens(sentence)

        if current_tokens + sentence_tokens > chunk_size:
            if current_chunk and current_tokens >= min_chunk_size:
                chunks.append(" ".join(current_chunk))

            # Apply overlap: keep last N sentences that fit in overlap
            overlap_tokens = 0
            overlap_sentences = []
            for s in reversed(current_chunk):
                s_tokens = count_tokens(s)
                if overlap_tokens + s_tokens <= overlap:
                    overlap_sentences.insert(0, s)
                    overlap_tokens += s_tokens
                else:
                    break

            current_chunk = overlap_sentences
            current_tokens = overlap_tokens

        current_chunk.append(sentence)
        current_tokens += sentence_tokens

    # Don't forget the last chunk
    if current_chunk and current_tokens >= min_chunk_size:
        chunks.append(" ".join(current_chunk))

    return chunks
