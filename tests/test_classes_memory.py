"""
Unit tests for classes.MemoryClass module.

Tests the ChromaDB-based vector memory system with comprehensive mocking.
"""

import pytest
import tempfile
import os
import time
from unittest.mock import Mock, patch, MagicMock
from classes.MemoryClass import Memory


class TestMemory:
    """Test cases for Memory class."""
    
    @pytest.fixture
    def mock_memory_dependencies(self, test_memory_db, mock_sentence_transformers):
        """Set up all memory-related mocks."""
        with patch('classes.MemoryClass.chromadb') as mock_chromadb:
            mock_client = test_memory_db["client"]
            mock_collection = test_memory_db["collection"]
            mock_chromadb.PersistentClient.return_value = mock_client
            
            yield {
                "chromadb": mock_chromadb,
                "client": mock_client,
                "collection": mock_collection,
                "model": mock_sentence_transformers
            }
    
    def test_memory_initialization(self, mock_memory_dependencies):
        """Test Memory class initializes correctly."""
        with patch('builtins.print'):  # Suppress print statements
            memory = Memory(similarity_threshold=0.7)
            
            assert memory.similarity_threshold == 0.7
            assert memory.db_path == "artifacts/memory_db"
            assert memory.collection_name == "memories"
            
            # Verify ChromaDB client was created with correct path
            mock_memory_dependencies["chromadb"].PersistentClient.assert_called_with(
                path="artifacts/memory_db"
            )
    
    def test_memory_initialization_with_custom_threshold(self, mock_memory_dependencies):
        """Test memory initialization with custom similarity threshold."""
        with patch('builtins.print'):
            memory = Memory(similarity_threshold=0.8)
            assert memory.similarity_threshold == 0.8
    
    def test_memory_cuda_fallback(self, mock_memory_dependencies):
        """Test memory initialization falls back to CPU when CUDA unavailable."""
        with patch('classes.MemoryClass.SentenceTransformer') as mock_st:
            # First call (CUDA) raises exception, second call (CPU) succeeds
            mock_model = Mock()
            mock_st.side_effect = [Exception("CUDA not available"), mock_model]
            
            with patch('builtins.print'):
                memory = Memory()
            
            # Should have tried CUDA first, then CPU
            assert mock_st.call_count == 2
            calls = mock_st.call_args_list
            assert calls[0][0][0] == "all-MiniLM-L6-v2"
            assert calls[0][1]["device"] == "cuda"
            assert calls[1][0][0] == "all-MiniLM-L6-v2"
            assert calls[1][1]["device"] == "cpu"
    
    def test_retrieve_relevant_memories_empty_collection(self, mock_memory_dependencies):
        """Test retrieving memories from empty collection."""
        mock_memory_dependencies["collection"].count.return_value = 0
        
        with patch('builtins.print'):
            memory = Memory()
            result = memory.retrieve_relevant_memories("test prompt")
            
            assert result == ""
    
    def test_retrieve_relevant_memories_with_results(self, mock_memory_dependencies):
        """Test retrieving relevant memories with results above threshold."""
        # Mock collection with some memories
        mock_memory_dependencies["collection"].count.return_value = 3
        mock_memory_dependencies["collection"].query.return_value = {
            "documents": [["memory 1", "memory 2", "memory 3"]],
            "distances": [[0.2, 0.3, 0.4]]  # distances < 0.3 are above 0.7 similarity
        }
        
        with patch('builtins.print'):
            memory = Memory(similarity_threshold=0.7)
            result = memory.retrieve_relevant_memories("test prompt")
            
            # Only memories with similarity >= 0.7 should be returned
            # distance 0.2 -> similarity 0.8 (above threshold)
            # distance 0.3 -> similarity 0.7 (at threshold)  
            # distance 0.4 -> similarity 0.6 (below threshold)
            assert result == "RELEVANT MEMORIES: memory 1, memory 2"
    
    def test_retrieve_relevant_memories_no_matches(self, mock_memory_dependencies):
        """Test retrieving memories when none meet similarity threshold."""
        mock_memory_dependencies["collection"].count.return_value = 2
        mock_memory_dependencies["collection"].query.return_value = {
            "documents": [["memory 1", "memory 2"]],
            "distances": [[0.5, 0.6]]  # All below 0.7 similarity threshold
        }
        
        with patch('builtins.print'):
            memory = Memory(similarity_threshold=0.7)
            result = memory.retrieve_relevant_memories("test prompt")
            
            assert result == ""
    
    def test_add_memory_success(self, mock_memory_dependencies):
        """Test successfully adding a memory."""
        mock_memory_dependencies["collection"].count.return_value = 5
        
        with patch('builtins.print'), patch('time.time', return_value=1234567890):
            memory = Memory()
            result = memory.add("This is a test memory")
            
            assert result is True
            mock_memory_dependencies["collection"].add.assert_called_once()
            
            # Check the call arguments
            call_args = mock_memory_dependencies["collection"].add.call_args
            assert call_args[1]["documents"] == ["This is a test memory"]
            assert "memory_1234567890000_5" in call_args[1]["ids"][0]
    
    def test_add_memory_empty_string(self, mock_memory_dependencies):
        """Test adding empty memory string."""
        with patch('builtins.print'):
            memory = Memory()
            result = memory.add("")
            
            assert result is False
            mock_memory_dependencies["collection"].add.assert_not_called()
    
    def test_add_memory_whitespace_only(self, mock_memory_dependencies):
        """Test adding whitespace-only memory string."""
        with patch('builtins.print'):
            memory = Memory()
            result = memory.add("   \n\t   ")
            
            assert result is False
            mock_memory_dependencies["collection"].add.assert_not_called()
    
    def test_add_memory_exception_handling(self, mock_memory_dependencies):
        """Test memory addition with database exception."""
        mock_memory_dependencies["collection"].add.side_effect = Exception("Database error")
        
        with patch('builtins.print'):
            memory = Memory()
            result = memory.add("Test memory")
            
            assert result is False
    
    def test_drop_memory_by_id_success(self, mock_memory_dependencies):
        """Test successfully dropping memory by ID."""
        with patch('builtins.print'):
            memory = Memory()
            result = memory.drop("memory_123_456")
            
            assert result is True
            mock_memory_dependencies["collection"].delete.assert_called_with(ids=["memory_123_456"])
    
    def test_drop_memory_by_content_success(self, mock_memory_dependencies):
        """Test successfully dropping memory by content match."""
        # First delete by ID fails, then we search by content
        mock_memory_dependencies["collection"].delete.side_effect = [
            Exception("ID not found"),  # First call fails
            None  # Second call succeeds
        ]
        mock_memory_dependencies["collection"].get.return_value = {
            "ids": ["memory_1", "memory_2"],
            "documents": ["test memory content", "other memory"]
        }
        
        with patch('builtins.print'):
            memory = Memory()
            result = memory.drop("test memory content")
            
            assert result is True
            # Should have been called twice: once for ID, once for content match
            assert mock_memory_dependencies["collection"].delete.call_count == 2
    
    def test_drop_memory_not_found(self, mock_memory_dependencies):
        """Test dropping non-existent memory."""
        mock_memory_dependencies["collection"].delete.side_effect = Exception("Not found")
        mock_memory_dependencies["collection"].get.return_value = {
            "ids": ["memory_1"],
            "documents": ["different content"]
        }
        
        with patch('builtins.print'):
            memory = Memory()
            result = memory.drop("nonexistent memory")
            
            assert result is False
    
    def test_get_memory_count(self, mock_memory_dependencies):
        """Test getting memory count."""
        mock_memory_dependencies["collection"].count.return_value = 42
        
        with patch('builtins.print'):
            memory = Memory()
            count = memory.get_memory_count()
            
            assert count == 42
    
    def test_clear_all_memories_success(self, mock_memory_dependencies):
        """Test clearing all memories successfully."""
        mock_memory_dependencies["collection"].get.return_value = {
            "ids": ["memory_1", "memory_2", "memory_3"]
        }
        
        with patch('builtins.print'):
            memory = Memory()
            result = memory.clear_all_memories()
            
            assert result is True
            mock_memory_dependencies["collection"].delete.assert_called_with(
                ids=["memory_1", "memory_2", "memory_3"]
            )
    
    def test_clear_all_memories_empty_collection(self, mock_memory_dependencies):
        """Test clearing memories from empty collection."""
        mock_memory_dependencies["collection"].get.return_value = {"ids": []}
        
        with patch('builtins.print'):
            memory = Memory()
            result = memory.clear_all_memories()
            
            assert result is True
            mock_memory_dependencies["collection"].delete.assert_not_called()
    
    def test_clear_all_memories_exception(self, mock_memory_dependencies):
        """Test clearing memories with database exception."""
        mock_memory_dependencies["collection"].get.side_effect = Exception("Database error")
        
        with patch('builtins.print'):
            memory = Memory()
            result = memory.clear_all_memories()
            
            assert result is False
    
    def test_search_memories_success(self, mock_memory_dependencies):
        """Test searching memories with detailed results."""
        mock_memory_dependencies["collection"].count.return_value = 3
        mock_memory_dependencies["collection"].query.return_value = {
            "documents": [["memory 1", "memory 2", "memory 3"]],
            "distances": [[0.1, 0.3, 0.5]]
        }
        mock_memory_dependencies["collection"].get.return_value = {
            "ids": ["id_1", "id_2", "id_3"],
            "documents": ["memory 1", "memory 2", "memory 3"]
        }
        
        with patch('builtins.print'):
            memory = Memory()
            results = memory.search_memories("test query", top_k=3)
            
            assert len(results) == 3
            assert results[0]["content"] == "memory 1"
            assert results[0]["similarity"] == 0.9  # 1 - 0.1
            assert results[0]["distance"] == 0.1
            assert results[0]["id"] == "id_1"
            
            # Results should be sorted by similarity (highest first)
            assert results[0]["similarity"] >= results[1]["similarity"] >= results[2]["similarity"]
    
    def test_search_memories_empty_collection(self, mock_memory_dependencies):
        """Test searching memories in empty collection."""
        mock_memory_dependencies["collection"].count.return_value = 0
        
        with patch('builtins.print'):
            memory = Memory()
            results = memory.search_memories("test query")
            
            assert results == []
    
    def test_memory_similarity_threshold_edge_cases(self, mock_memory_dependencies):
        """Test similarity threshold edge cases."""
        mock_memory_dependencies["collection"].count.return_value = 4
        mock_memory_dependencies["collection"].query.return_value = {
            "documents": [["exact match", "close match", "threshold match", "below threshold"]],
            "distances": [[0.0, 0.29, 0.30, 0.31]]  # 1.0, 0.71, 0.70, 0.69 similarity
        }
        
        with patch('builtins.print'):
            memory = Memory(similarity_threshold=0.7)
            result = memory.retrieve_relevant_memories("test")
            
            # Should include memories with similarity >= 0.7 (distances <= 0.3)
            assert result == "RELEVANT MEMORIES: exact match, close match, threshold match"
    
    def test_memory_max_results_handling(self, mock_memory_dependencies):
        """Test memory retrieval with max results limit."""
        # Set up collection with more memories than max
        mock_memory_dependencies["collection"].count.return_value = 100
        
        with patch('builtins.print'):
            memory = Memory()
            memory.retrieve_relevant_memories("test")
            
            # Should limit query to min(50, collection_count)
            mock_memory_dependencies["collection"].query.assert_called_once()
            call_args = mock_memory_dependencies["collection"].query.call_args
            assert call_args[1]["n_results"] == 50
    
    def test_memory_thread_safety(self, mock_memory_dependencies):
        """Test memory operations are thread-safe."""
        import threading
        import time
        
        mock_memory_dependencies["collection"].count.return_value = 1
        mock_memory_dependencies["collection"].query.return_value = {
            "documents": [["test memory"]],
            "distances": [[0.2]]
        }
        
        errors = []
        results = []
        
        def memory_operations():
            try:
                with patch('builtins.print'):
                    memory = Memory()
                    # Perform various operations
                    memory.add("test memory")
                    result = memory.retrieve_relevant_memories("test")
                    memory.get_memory_count()
                    results.append(result)
            except Exception as e:
                errors.append(e)
        
        # Run multiple threads
        threads = []
        for i in range(5):
            thread = threading.Thread(target=memory_operations)
            threads.append(thread)
            thread.start()
        
        for thread in threads:
            thread.join(timeout=5)
        
        assert len(errors) == 0, f"Thread safety errors: {errors}"
        assert len(results) == 5
    
    @pytest.mark.parametrize("threshold,distance,expected_include", [
        (0.7, 0.1, True),   # High similarity
        (0.7, 0.3, True),   # At threshold  
        (0.7, 0.4, False),  # Below threshold
        (0.8, 0.1, True),   # High similarity, high threshold
        (0.8, 0.3, False),  # Below high threshold
        (0.5, 0.6, False),  # Below low threshold
    ])
    def test_similarity_threshold_parametrized(self, mock_memory_dependencies, threshold, distance, expected_include):
        """Parametrized test for similarity threshold behavior."""
        mock_memory_dependencies["collection"].count.return_value = 1
        mock_memory_dependencies["collection"].query.return_value = {
            "documents": [["test memory"]],
            "distances": [[distance]]
        }
        
        with patch('builtins.print'):
            memory = Memory(similarity_threshold=threshold)
            result = memory.retrieve_relevant_memories("test")
            
            if expected_include:
                assert "test memory" in result
            else:
                assert result == ""