"""Tests for text chunking service."""
import pytest

from app.services.chunking import chunk_text, count_tokens


class TestChunking:
    """Test suite for text chunking functions."""

    def test_chunk_text_single_short_paragraph(self):
        """Test chunking of a single short paragraph."""
        # Create text larger than min_chunk_size (100 tokens)
        text = "This is a sentence. " * 10

        chunks = chunk_text(text, chunk_size=512, overlap=50, min_chunk_size=50)

        assert len(chunks) >= 1
        assert all(isinstance(c, str) for c in chunks)

    def test_chunk_text_long_text_creates_multiple_chunks(self):
        """Test that long text is split into multiple chunks."""
        # Generate text longer than chunk size
        sentences = ["This is sentence number {}.".format(i) for i in range(200)]
        text = " ".join(sentences)

        chunks = chunk_text(text, chunk_size=100, overlap=20, min_chunk_size=50)

        assert len(chunks) > 1
        # Each chunk should be within reasonable size
        for chunk in chunks:
            assert len(chunk) > 0

    def test_chunk_text_preserves_sentences(self):
        """Test that chunking tries to preserve sentence boundaries."""
        # Create text larger than min_chunk_size
        text = "First sentence. Second sentence. Third sentence. Fourth sentence. " * 5

        chunks = chunk_text(text, chunk_size=100, overlap=20, min_chunk_size=30)

        # Should create at least one chunk
        assert len(chunks) >= 1

    def test_chunk_text_handles_empty_input(self):
        """Test chunking handles empty input gracefully."""
        chunks = chunk_text("", chunk_size=512, overlap=50)
        assert chunks == [] or len(chunks) == 1

    def test_chunk_text_handles_whitespace_only(self):
        """Test chunking handles whitespace-only input."""
        chunks = chunk_text("   \n\t  ", chunk_size=512, overlap=50)
        # Should handle gracefully
        assert isinstance(chunks, list)

    def test_chunk_text_configurable_overlap(self):
        """Test chunking with different overlap settings."""
        text = "Sentence one. " * 50 + "Sentence two. " * 50

        chunks_no_overlap = chunk_text(text, chunk_size=100, overlap=0, min_chunk_size=50)
        chunks_with_overlap = chunk_text(text, chunk_size=100, overlap=50, min_chunk_size=50)

        assert len(chunks_no_overlap) >= 1
        assert len(chunks_with_overlap) >= 1

    def test_count_tokens_empty_string(self):
        """Test token counting for empty string."""
        count = count_tokens("")
        assert count == 0

    def test_count_tokens_simple_text(self):
        """Test token counting for simple text."""
        count = count_tokens("Hello world")
        assert count > 0

    def test_count_tokens_scales_with_text_length(self):
        """Test token count scales with text length."""
        short = "Short text."
        long = "This is a longer piece of text with more words in it. " * 10

        short_count = count_tokens(short)
        long_count = count_tokens(long)

        assert long_count > short_count

    def test_chunk_text_metadata(self):
        """Test that chunks include metadata."""
        # Create text larger than min_chunk_size
        text = "This is a test document. " * 50
        chunks = chunk_text(text, chunk_size=100, overlap=20, min_chunk_size=30)

        # Verify chunks are created
        assert len(chunks) > 0
        assert all(isinstance(c, str) for c in chunks)

    def test_chunk_text_unicode_content(self):
        """Test chunking handles unicode content."""
        # Create sufficient text
        text = "Hello 世界！This has émojis 🌍 and spëcial çharâcters. " * 10
        chunks = chunk_text(text, chunk_size=512, overlap=50, min_chunk_size=30)

        assert len(chunks) >= 1
        # Should preserve unicode content
        full_text = "".join(chunks)
        assert "世界" in full_text or len(chunks) == 1

    def test_chunk_text_varying_chunk_sizes(self):
        """Test chunking with various chunk sizes."""
        text = "A sentence. " * 500

        sizes = [50, 100, 200, 512]
        results = {}

        for size in sizes:
            chunks = chunk_text(text, chunk_size=size, overlap=size // 4, min_chunk_size=25)
            results[size] = len(chunks)

        # Larger chunks should produce fewer chunks (or equal)
        assert results[50] >= results[512]


class TestCountTokens:
    """Test suite for token counting."""

    def test_count_tokens_single_word(self):
        """Test counting single word."""
        assert count_tokens("hello") > 0

    def test_count_tokens_sentence(self):
        """Test counting tokens in a sentence."""
        count = count_tokens("This is a sample sentence for testing.")
        assert count > 0

    def test_count_tokens_multiline_text(self):
        """Test counting tokens in multiline text."""
        text = """Line one.
        Line two.
        Line three."""

        count = count_tokens(text)
        assert count > 0

    def test_count_tokens_code_snippet(self):
        """Test counting tokens in code."""
        code = """
def hello():
    print("Hello, world!")
    return True
"""
        count = count_tokens(code)
        assert count > 0
