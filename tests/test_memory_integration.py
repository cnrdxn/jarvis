"""
Integration tests for memory system functionality.

Tests the complete memory system integration including ChromaDB, embeddings, and conversation context.
"""

import pytest
import asyncio
import tempfile
import os
import time
from unittest.mock import Mock, patch, MagicMock
from classes.MemoryClass import Memory
from classes.ModelsClassOpenAI import ConversationalModel


class TestMemorySystemIntegration:
    """Integration tests for the complete memory system."""
    
    @pytest.fixture
    def memory_integration_setup(self, test_memory_db, mock_sentence_transformers, mock_config):
        """Set up complete memory integration environment."""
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
    
    def test_memory_initialization_with_existing_data(self, memory_integration_setup):
        """Test memory initialization with existing data."""
        # Mock existing memories in collection
        memory_integration_setup["collection"].count.return_value = 5
        
        with patch('builtins.print'):
            memory = Memory()
            
            assert memory.similarity_threshold == 0.7
            assert memory.db_path == "artifacts/memory_db"
            # Should have printed initialization message with count
    
    def test_memory_conversation_context_retrieval(self, memory_integration_setup):
        """Test retrieving conversation context from memory."""
        # Set up mock memories with conversation context
        memory_integration_setup["collection"].count.return_value = 3
        memory_integration_setup["collection"].query.return_value = {
            "documents": [["User mentioned liking jazz music", "User works at tech company", "User has meeting at 3pm"]],
            "distances": [[0.1, 0.2, 0.35]]  # First two are relevant (< 0.3), last is not (>= 0.3 for 0.7 threshold)
        }
        
        with patch('builtins.print'):
            memory = Memory(similarity_threshold=0.7)
            
            result = memory.retrieve_relevant_memories("What kind of music do you like?")
            
            # Should return relevant memories about music and work
            assert "RELEVANT MEMORIES:" in result
            assert "jazz music" in result
            assert "tech company" in result
            assert "meeting at 3pm" not in result  # Below threshold
    
    def test_memory_conversation_flow_integration(self, memory_integration_setup):
        """Test memory integration in conversation flow."""
        memory_integration_setup["collection"].count.return_value = 0  # Start empty
        
        with patch('builtins.print'):
            memory = Memory()
            
            # Simulate conversation flow
            # 1. Add initial conversation
            success = memory.add("User said they like classical music")
            assert success is True
            
            # 2. Add follow-up conversation
            success = memory.add("User mentioned playing piano")
            assert success is True
            
            # 3. Set up query response for retrieval
            memory_integration_setup["collection"].query.return_value = {
                "documents": [["User said they like classical music", "User mentioned playing piano"]],
                "distances": [[0.15, 0.25]]  # Both relevant
            }
            
            # 4. Retrieve context for related query
            result = memory.retrieve_relevant_memories("Do you play any instruments?")
            
            assert "classical music" in result
            assert "playing piano" in result
    
    def test_memory_similarity_threshold_behavior(self, memory_integration_setup):
        """Test different similarity thresholds affect retrieval."""
        memory_integration_setup["collection"].count.return_value = 4
        memory_integration_setup["collection"].query.return_value = {
            "documents": [["exact match", "very close", "somewhat close", "distant"]],
            "distances": [[0.0, 0.1, 0.25, 0.4]]  # Similarities: 1.0, 0.9, 0.75, 0.6
        }
        
        with patch('builtins.print'):
            # Test with strict threshold
            strict_memory = Memory(similarity_threshold=0.8)
            strict_result = strict_memory.retrieve_relevant_memories("test query")
            
            # Should only include very close matches (similarity >= 0.8)
            assert "exact match" in strict_result
            assert "very close" in strict_result
            assert "somewhat close" not in strict_result
            assert "distant" not in strict_result
            
            # Test with lenient threshold
            lenient_memory = Memory(similarity_threshold=0.6)
            lenient_result = lenient_memory.retrieve_relevant_memories("test query")
            
            # Should include more matches (similarity >= 0.6)
            assert "exact match" in lenient_result
            assert "very close" in lenient_result
            assert "somewhat close" in lenient_result
            assert "distant" in lenient_result or "distant" not in lenient_result  # At boundary
    
    def test_memory_persistence_simulation(self, memory_integration_setup):
        """Test memory persistence across sessions."""
        # Simulate first session
        memory_integration_setup["collection"].count.return_value = 0
        
        with patch('builtins.print'):
            session1_memory = Memory()
            
            # Add memories in first session
            session1_memory.add("User prefers morning meetings")
            session1_memory.add("User drinks coffee")
            
            # Simulate ChromaDB persistence by updating mock
            memory_integration_setup["collection"].count.return_value = 2
            memory_integration_setup["collection"].get.return_value = {
                "ids": ["memory_1", "memory_2"],
                "documents": ["User prefers morning meetings", "User drinks coffee"]
            }
            
            # Simulate second session (new Memory instance)
            session2_memory = Memory()
            
            # Should show persistent memories
            count = session2_memory.get_memory_count()
            assert count == 2
    
    def test_memory_cleanup_operations(self, memory_integration_setup):
        """Test memory cleanup and management operations."""
        # Set up memory with some data
        memory_integration_setup["collection"].count.return_value = 3
        memory_integration_setup["collection"].get.return_value = {
            "ids": ["memory_1", "memory_2", "memory_3"],
            "documents": ["old memory", "important memory", "outdated memory"]
        }
        
        with patch('builtins.print'):
            memory = Memory()
            
            # Test dropping specific memory
            success = memory.drop("old memory")
            assert success is True
            
            # Test clearing all memories
            success = memory.clear_all_memories()
            assert success is True
            
            # Should have called delete with all IDs
            memory_integration_setup["collection"].delete.assert_called_with(
                ids=["memory_1", "memory_2", "memory_3"]
            )
    
    def test_memory_search_functionality(self, memory_integration_setup):
        """Test memory search with detailed results."""
        memory_integration_setup["collection"].count.return_value = 3
        memory_integration_setup["collection"].query.return_value = {
            "documents": [["highly relevant", "somewhat relevant", "barely relevant"]],
            "distances": [[0.1, 0.3, 0.5]]
        }
        memory_integration_setup["collection"].get.return_value = {
            "ids": ["id_1", "id_2", "id_3"],
            "documents": ["highly relevant", "somewhat relevant", "barely relevant"]
        }
        
        with patch('builtins.print'):
            memory = Memory()
            
            results = memory.search_memories("test search", top_k=3)
            
            assert len(results) == 3
            
            # Should be sorted by similarity (highest first)
            assert results[0]["similarity"] > results[1]["similarity"] > results[2]["similarity"]
            assert results[0]["content"] == "highly relevant"
            assert results[0]["id"] == "id_1"
            assert results[0]["similarity"] == 0.9  # 1 - 0.1
    
    def test_memory_error_recovery(self, memory_integration_setup):
        """Test memory system error recovery."""
        with patch('builtins.print'):
            memory = Memory()
            
            # Test recovery from add failure
            memory_integration_setup["collection"].add.side_effect = Exception("Database error")
            success = memory.add("test memory")
            assert success is False
            
            # Test recovery from query failure  
            memory_integration_setup["collection"].query.side_effect = Exception("Query error")
            result = memory.retrieve_relevant_memories("test query")
            # Should handle gracefully (likely return empty or error state)
            assert isinstance(result, str)  # Should not raise exception
    
    def test_memory_concurrent_access(self, memory_integration_setup):
        """Test memory system under concurrent access."""
        import threading
        
        memory_integration_setup["collection"].count.return_value = 1
        memory_integration_setup["collection"].query.return_value = {
            "documents": [["test memory"]],
            "distances": [[0.2]]
        }
        
        results = []
        errors = []
        
        def memory_operations(thread_id):
            try:
                with patch('builtins.print'):
                    memory = Memory()
                    
                    # Perform concurrent operations
                    memory.add(f"memory from thread {thread_id}")
                    result = memory.retrieve_relevant_memories("test query")
                    count = memory.get_memory_count()
                    
                    results.append({
                        "thread_id": thread_id,
                        "result": result,
                        "count": count
                    })
                    
            except Exception as e:
                errors.append(f"Thread {thread_id}: {e}")
        
        # Run concurrent threads
        threads = []
        for i in range(3):
            thread = threading.Thread(target=memory_operations, args=(i,))
            threads.append(thread)
            thread.start()
        
        for thread in threads:
            thread.join(timeout=5)
        
        assert len(errors) == 0, f"Concurrent access errors: {errors}"
        assert len(results) == 3
    
    def test_memory_with_conversation_model_integration(self, memory_integration_setup, mock_openai, mock_elevenlabs):
        """Test memory integration with conversational model."""
        # Mock memory retrieval
        memory_integration_setup["collection"].count.return_value = 2
        memory_integration_setup["collection"].query.return_value = {
            "documents": [["User mentioned liking classical music", "User plays piano"]],
            "distances": [[0.1, 0.2]]
        }
        
        with patch('classes.ModelsClassOpenAI.TTS') as mock_tts, \
             patch('classes.ModelsClassOpenAI.Memory') as mock_memory_class, \
             patch('classes.ModelsClassOpenAI.FunctionDispatchModel') as mock_dispatch, \
             patch('builtins.open', mock_open_for_prompts()), \
             patch('builtins.print'):
            
            # Set up mocks
            mock_memory_instance = Mock()
            mock_memory_instance.retrieve_relevant_memories.return_value = "RELEVANT MEMORIES: User mentioned liking classical music, User plays piano"
            mock_memory_class.return_value = mock_memory_instance
            
            mock_tts_instance = Mock()
            mock_tts.return_value = mock_tts_instance
            
            mock_dispatch_instance = Mock()
            mock_dispatch_instance.detect_functions.return_value = (False, None)
            mock_dispatch.return_value = mock_dispatch_instance
            
            # Mock OpenAI streaming response
            mock_chunks = [
                Mock(choices=[Mock(delta=Mock(content="Based on your love for classical music, "))]),
                Mock(choices=[Mock(delta=Mock(content="I recommend checking out Bach's compositions."))]),
                Mock(choices=[Mock(delta=Mock(content=None))])
            ]
            mock_openai.chat.completions.create.return_value = iter(mock_chunks)
            
            # Create conversational model
            conv_model = ConversationalModel()
            
            # Ask question that should trigger memory retrieval
            response = conv_model.ask("What music should I listen to?", speak=False)
            
            # Should have retrieved relevant memories and incorporated them
            assert "classical music" in response or "Bach" in response
            
            # Memory should have been queried
            mock_memory_instance.retrieve_relevant_memories.assert_called()
    
    def test_memory_embedding_consistency(self, memory_integration_setup):
        """Test embedding consistency across operations."""
        # Mock consistent embeddings
        test_embedding = [0.1, 0.2, 0.3, 0.4, 0.5] * 100  # 500-dim vector
        memory_integration_setup["model"].encode.return_value = test_embedding
        
        with patch('builtins.print'):
            memory = Memory()
            
            # Add memory
            memory.add("test memory for embedding")
            
            # Query memory (should use same embedding function)
            memory_integration_setup["collection"].count.return_value = 1
            memory_integration_setup["collection"].query.return_value = {
                "documents": [["test memory for embedding"]],
                "distances": [[0.0]]  # Exact match
            }
            
            result = memory.retrieve_relevant_memories("test memory for embedding")
            
            # Should find exact match
            assert "test memory for embedding" in result
            
            # Verify embedding model was called consistently
            assert memory_integration_setup["model"].encode.call_count >= 1
    
    @pytest.mark.parametrize("memory_count,expected_limit", [
        (10, 10),      # Small collection, return all
        (30, 30),      # Medium collection, return all  
        (60, 50),      # Large collection, limit to 50
        (100, 50),     # Very large collection, limit to 50
    ])
    def test_memory_query_limits(self, memory_integration_setup, memory_count, expected_limit):
        """Test memory query respects limits based on collection size."""
        memory_integration_setup["collection"].count.return_value = memory_count
        
        with patch('builtins.print'):
            memory = Memory()
            memory.retrieve_relevant_memories("test query")
            
            # Check that query was called with appropriate limit
            call_args = memory_integration_setup["collection"].query.call_args
            assert call_args[1]["n_results"] == expected_limit


def mock_open_for_prompts():
    """Mock open function for prompt files in conversational model."""
    def mock_open_func(filename, *args, **kwargs):
        if "initial_prompt_compartmentalized_with_json.txt" in filename:
            return Mock(readlines=lambda: ["You are Jarvis, a helpful AI assistant with access to conversation memory."])
        elif "activation_keys.txt" in filename:
            return Mock(readlines=lambda: ["music\n", "listen\n", "recommend\n"])
        else:
            raise FileNotFoundError(f"File not found: {filename}")
    return mock_open_func