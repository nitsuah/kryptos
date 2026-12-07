"""Tests for sentence-transformer embeddings module."""

from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from kryptos.rag.embeddings import DEFAULT_MODEL_NAME, embed_query, embed_texts


class TestEmbedTexts:
    """Test embed_texts function."""

    @patch("kryptos.rag.embeddings._load_model")
    def test_embed_texts_basic(self, mock_load_model):
        """Test embed_texts with two texts returns correct shape and dtype."""
        mock_model = MagicMock()
        mock_model.encode.return_value = np.ones((2, 384), dtype=np.float32)
        mock_load_model.return_value = mock_model

        result = embed_texts(["hello", "world"])

        assert isinstance(result, np.ndarray)
        assert result.shape == (2, 384)
        assert result.dtype == np.float32
        mock_load_model.assert_called_once_with(DEFAULT_MODEL_NAME)
        mock_model.encode.assert_called_once_with(["hello", "world"], show_progress_bar=False, convert_to_numpy=True)

    @patch("kryptos.rag.embeddings._load_model")
    def test_embed_texts_empty(self, mock_load_model):
        """Test embed_texts with empty list returns correct shape and dtype."""
        mock_model = MagicMock()
        mock_model.encode.return_value = np.zeros((0, 384), dtype=np.float32)
        mock_load_model.return_value = mock_model

        result = embed_texts([])

        assert isinstance(result, np.ndarray)
        assert result.shape == (0, 384)
        assert result.dtype == np.float32
        mock_model.encode.assert_called_once_with([], show_progress_bar=False, convert_to_numpy=True)

    @patch("kryptos.rag.embeddings._load_model")
    def test_embed_texts_custom_model(self, mock_load_model):
        """Test embed_texts with custom model name."""
        mock_model = MagicMock()
        mock_model.encode.return_value = np.ones((1, 384), dtype=np.float32)
        mock_load_model.return_value = mock_model

        result = embed_texts(["single"], model_name="custom/model")

        assert isinstance(result, np.ndarray)
        assert result.shape == (1, 384)
        assert result.dtype == np.float32
        mock_load_model.assert_called_once_with("custom/model")


class TestEmbedQuery:
    """Test embed_query function."""

    @patch("kryptos.rag.embeddings.embed_texts")
    def test_embed_query(self, mock_embed_texts):
        """Test embed_query returns correct shape and dtype."""
        mock_embed_texts.return_value = np.ones((1, 384), dtype=np.float32)

        result = embed_query("test query")

        assert isinstance(result, np.ndarray)
        assert result.shape == (384,)
        assert result.dtype == np.float32
        mock_embed_texts.assert_called_once_with(["test query"], DEFAULT_MODEL_NAME)


class TestLoadModelCache:
    """Test _load_model caching behavior."""

    @patch("sentence_transformers.SentenceTransformer")
    def test_load_model_cached(self, mock_sentence_transformer):
        """Test _load_model returns same instance on repeated calls."""
        from kryptos.rag.embeddings import _load_model

        mock_instance = MagicMock()
        mock_sentence_transformer.return_value = mock_instance

        result1 = _load_model("same")
        result2 = _load_model("same")

        assert result1 is result2
        assert result1 is mock_instance
        mock_sentence_transformer.assert_called_once_with("same")


class TestEncodeKwargs:
    """Test encode call arguments."""

    @patch("kryptos.rag.embeddings._load_model")
    def test_encode_kwargs(self, mock_load_model):
        """Test embed_texts passes correct kwargs to model.encode."""
        mock_model = MagicMock()
        mock_model.encode.return_value = np.ones((1, 384), dtype=np.float32)
        mock_load_model.return_value = mock_model

        embed_texts(["test"])

        mock_model.encode.assert_called_once()
        call_kwargs = mock_model.encode.call_args.kwargs
        assert call_kwargs["show_progress_bar"] is False
        assert call_kwargs["convert_to_numpy"] is True
