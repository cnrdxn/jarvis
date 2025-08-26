"""
Unit tests for classes.ModelsClassOpenAI module.

Tests the OpenAI integration and conversation models with comprehensive mocking.
"""

import pytest
import asyncio
import time
import os
from unittest.mock import Mock, patch, MagicMock, call
from classes.ModelsClassOpenAI import FunctionDispatchModel, ConversationalModel


class TestFunctionDispatchModel:
    """Test cases for FunctionDispatchModel class."""
    
    @pytest.fixture
    def mock_function_dispatch_deps(self, mock_config, mock_openai):
        """Set up FunctionDispatchModel dependencies."""
        with patch('classes.ModelsClassOpenAI.SkillsRegistry') as mock_skills:
            mock_registry = Mock()
            mock_registry.function_tools = [
                {
                    "type": "function",
                    "function": {
                        "name": "test_function",
                        "description": "Test function",
                        "parameters": {"type": "object", "properties": {}}
                    }
                }
            ]
            mock_skills.return_value = mock_registry
            
            yield {
                "openai": mock_openai,
                "skills_registry": mock_registry
            }
    
    def test_function_dispatch_initialization(self, mock_function_dispatch_deps):
        """Test FunctionDispatchModel initializes correctly."""
        with patch('builtins.print'):
            dispatch = FunctionDispatchModel()
            
            assert dispatch.model == "gpt-4o-mini"
            assert dispatch.skills_registry is not None
    
    def test_detect_functions_with_tool_calls(self, mock_function_dispatch_deps):
        """Test function detection when tool calls are present."""
        # Mock response with tool calls
        mock_tool_call = Mock()
        mock_tool_call.function.name = "test_function"
        mock_tool_call.function.arguments = '{"test": "arg"}'
        
        mock_choice = Mock()
        mock_choice.message.tool_calls = [mock_tool_call]
        
        mock_response = Mock()
        mock_response.choices = [mock_choice]
        
        mock_function_dispatch_deps["openai"].chat.completions.create.return_value = mock_response
        
        with patch('builtins.print'):
            dispatch = FunctionDispatchModel()
            has_functions, tool_calls = dispatch.detect_functions([
                {"role": "user", "content": "Turn on the lights"}
            ])
            
            assert has_functions is True
            assert tool_calls == [mock_tool_call]
    
    def test_detect_functions_without_tool_calls(self, mock_function_dispatch_deps):
        """Test function detection when no tool calls are present."""
        mock_choice = Mock()
        mock_choice.message.tool_calls = None
        
        mock_response = Mock()
        mock_response.choices = [mock_choice]
        
        mock_function_dispatch_deps["openai"].chat.completions.create.return_value = mock_response
        
        with patch('builtins.print'):
            dispatch = FunctionDispatchModel()
            has_functions, tool_calls = dispatch.detect_functions([
                {"role": "user", "content": "Hello"}
            ])
            
            assert has_functions is False
            assert tool_calls is None
    
    def test_detect_functions_exception_handling(self, mock_function_dispatch_deps):
        """Test function detection with API exception."""
        mock_function_dispatch_deps["openai"].chat.completions.create.side_effect = Exception("API Error")
        
        with patch('builtins.print'):
            dispatch = FunctionDispatchModel()
            has_functions, tool_calls = dispatch.detect_functions([
                {"role": "user", "content": "Test"}
            ])
            
            assert has_functions is False
            assert tool_calls is None
    
    def test_execute_functions_success(self, mock_function_dispatch_deps):
        """Test successful function execution."""
        # Mock tool calls
        mock_tool_call = Mock()
        mock_tool_call.function.name = "test_function"
        mock_tool_call.function.arguments = '{"param": "value"}'
        
        # Mock skills registry execution
        mock_function_dispatch_deps["skills_registry"].execute_function.return_value = {
            "success": True,
            "result": "Function executed successfully"
        }
        
        with patch('builtins.print'):
            dispatch = FunctionDispatchModel()
            results = dispatch.execute_functions([mock_tool_call])
            
            assert len(results) == 1
            assert results[0]["function"] == "test_function"
            assert results[0]["arguments"] == {"param": "value"}
            assert results[0]["result"]["success"] is True
    
    def test_execute_functions_multiple_calls(self, mock_function_dispatch_deps):
        """Test execution of multiple function calls."""
        # Mock multiple tool calls
        mock_tool_call1 = Mock()
        mock_tool_call1.function.name = "function_1"
        mock_tool_call1.function.arguments = '{"param1": "value1"}'
        
        mock_tool_call2 = Mock()
        mock_tool_call2.function.name = "function_2"
        mock_tool_call2.function.arguments = '{"param2": "value2"}'
        
        # Mock skills registry responses
        def execute_side_effect(name, args):
            return {
                "success": True,
                "result": f"Executed {name} with {args}"
            }
        
        mock_function_dispatch_deps["skills_registry"].execute_function.side_effect = execute_side_effect
        
        with patch('builtins.print'):
            dispatch = FunctionDispatchModel()
            results = dispatch.execute_functions([mock_tool_call1, mock_tool_call2])
            
            assert len(results) == 2
            assert results[0]["function"] == "function_1"
            assert results[1]["function"] == "function_2"
    
    def test_execute_functions_json_parsing_error(self, mock_function_dispatch_deps):
        """Test function execution with invalid JSON arguments."""
        mock_tool_call = Mock()
        mock_tool_call.function.name = "test_function"
        mock_tool_call.function.arguments = 'invalid json'
        
        with patch('builtins.print'):
            dispatch = FunctionDispatchModel()
            
            # Should handle JSON parsing errors gracefully
            with pytest.raises(Exception):  # json.loads will raise
                dispatch.execute_functions([mock_tool_call])


class TestConversationalModel:
    """Test cases for ConversationalModel class."""
    
    @pytest.fixture
    def mock_conversational_deps(self, mock_config, mock_openai, mock_elevenlabs, 
                                 test_memory_db, mock_sentence_transformers, test_prompts):
        """Set up ConversationalModel dependencies."""
        with patch('classes.ModelsClassOpenAI.TTS') as mock_tts, \
             patch('classes.ModelsClassOpenAI.Memory') as mock_memory, \
             patch('classes.ModelsClassOpenAI.FunctionDispatchModel') as mock_dispatch, \
             patch('builtins.open', mock_open_with_prompt_files(test_prompts)):
            
            # Mock TTS
            mock_tts_instance = Mock()
            mock_tts_instance.play_specified_audio = Mock()
            mock_tts_instance.wait_until_done = Mock()
            mock_tts.return_value = mock_tts_instance
            
            # Mock Memory
            mock_memory_instance = Mock()
            mock_memory.return_value = mock_memory_instance
            
            # Mock FunctionDispatchModel
            mock_dispatch_instance = Mock()
            mock_dispatch_instance.detect_functions.return_value = (False, None)
            mock_dispatch_instance.execute_functions.return_value = []
            mock_dispatch.return_value = mock_dispatch_instance
            
            yield {
                "tts": mock_tts_instance,
                "memory": mock_memory_instance,
                "function_dispatch": mock_dispatch_instance,
                "openai": mock_openai
            }
    
    def test_conversational_model_initialization(self, mock_conversational_deps):
        """Test ConversationalModel initializes correctly."""
        with patch('builtins.print'):
            model = ConversationalModel()
            
            assert model.model == "gpt-4o-mini"
            assert model.max_exchanges == 1500
            # Initial conversation setup + test audio initialization
            assert len(model.current_prompt) >= 6
            assert model.current_prompt[0]["role"] == "user"
            assert "You are Jarvis" in model.current_prompt[0]["content"]
    
    def test_load_activation_keywords_success(self, mock_conversational_deps, test_artifacts):
        """Test loading activation keywords from file."""
        # Create activation keys file
        activation_keys_path = os.path.join(test_artifacts, "activation_keys.txt")
        
        with patch('builtins.open', mock_open_with_artifacts(test_artifacts)):
            with patch('builtins.print'):
                model = ConversationalModel()
                
                # Should have loaded test activation keywords
                assert len(model.activation_keywords) > 0
                assert "test" in model.activation_keywords
                assert "device" in model.activation_keywords
    
    def test_load_activation_keywords_file_not_found(self, mock_conversational_deps):
        """Test handling of missing activation keys file."""
        with patch('builtins.open', side_effect=FileNotFoundError):
            with patch('builtins.print'):
                model = ConversationalModel()
                
                # Should gracefully handle missing file
                assert model.activation_keywords == []
    
    def test_contains_activation_keywords_true(self, mock_conversational_deps, test_artifacts):
        """Test activation keyword detection returns True."""
        with patch('builtins.open', mock_open_with_artifacts(test_artifacts)):
            with patch('builtins.print'):
                model = ConversationalModel()
                
                # Should detect activation keywords
                assert model._contains_activation_keywords("turn on the device")
                assert model._contains_activation_keywords("check weather")
                assert model._contains_activation_keywords("DEVICE control")  # Case insensitive
    
    def test_contains_activation_keywords_false(self, mock_conversational_deps, test_artifacts):
        """Test activation keyword detection returns False."""
        with patch('builtins.open', mock_open_with_artifacts(test_artifacts)):
            with patch('builtins.print'):
                model = ConversationalModel()
                
                # Should not detect activation keywords
                assert not model._contains_activation_keywords("hello there")
                assert not model._contains_activation_keywords("how are you")
    
    def test_contains_activation_keywords_empty_list(self, mock_conversational_deps):
        """Test activation keyword detection with empty keyword list."""
        with patch('builtins.open', side_effect=FileNotFoundError):
            with patch('builtins.print'):
                model = ConversationalModel()
                
                # Should return True when no keywords loaded (allow all)
                assert model._contains_activation_keywords("any text")
    
    def test_clear_memory(self, mock_conversational_deps):
        """Test clearing conversation memory."""
        with patch('builtins.print'):
            model = ConversationalModel()
            
            # Add some conversation history
            model.current_prompt.append({"role": "user", "content": "test"})
            model.current_prompt.append({"role": "assistant", "content": "response"})
            
            # Clear memory
            model.clear_memory()
            
            # Should reset to initial state
            assert len(model.current_prompt) == 6
            assert model.current_prompt[-1]["content"] == "I have indeed been intialized, sir. I'm online and ready."
    
    def test_add_to_queue_normal(self, mock_conversational_deps):
        """Test adding messages to conversation queue."""
        with patch('builtins.print'):
            model = ConversationalModel()
            
            initial_length = len(model.current_prompt)
            model.addToQueue("Test user message", user=True)
            
            assert len(model.current_prompt) == initial_length + 1
            assert model.current_prompt[-1]["role"] == "user"
            assert model.current_prompt[-1]["content"] == "Test user message"
    
    def test_add_to_queue_assistant(self, mock_conversational_deps):
        """Test adding assistant messages to conversation queue."""
        with patch('builtins.print'):
            model = ConversationalModel()
            
            initial_length = len(model.current_prompt)
            model.addToQueue("Test assistant response", user=False)
            
            assert len(model.current_prompt) == initial_length + 1
            assert model.current_prompt[-1]["role"] == "assistant"
            assert model.current_prompt[-1]["content"] == "Test assistant response"
    
    def test_add_to_queue_max_exchanges(self, mock_conversational_deps):
        """Test conversation queue respects max exchanges limit."""
        with patch('builtins.print'):
            model = ConversationalModel()
            model.max_exchanges = 8  # Set low limit for testing
            
            # Fill up the queue beyond max_exchanges
            for i in range(10):
                model.addToQueue(f"Message {i}")
            
            # Should maintain max_exchanges limit by removing oldest messages
            assert len(model.current_prompt) <= model.max_exchanges
    
    def test_ask_without_functions(self, mock_conversational_deps):
        """Test ask method without function calls."""
        # Mock streaming response
        mock_chunk1 = Mock()
        mock_chunk1.choices = [Mock()]
        mock_chunk1.choices[0].delta.content = "Hello, "
        
        mock_chunk2 = Mock()
        mock_chunk2.choices = [Mock()]
        mock_chunk2.choices[0].delta.content = "sir!"
        
        mock_chunk3 = Mock()
        mock_chunk3.choices = [Mock()]
        mock_chunk3.choices[0].delta.content = None
        
        mock_conversational_deps["openai"].chat.completions.create.return_value = [
            mock_chunk1, mock_chunk2, mock_chunk3
        ]
        
        with patch('builtins.print'):
            model = ConversationalModel()
            response = model.ask("Hello Jarvis", speak=False)
            
            assert response == "Hello, sir!"
            # Should have added user message and assistant response to queue
            assert "Hello Jarvis" in [msg["content"] for msg in model.current_prompt]
            assert "Hello, sir!" in [msg["content"] for msg in model.current_prompt]
    
    def test_ask_with_functions(self, mock_conversational_deps, test_artifacts):
        """Test ask method with function calls."""
        # Mock function detection
        mock_conversational_deps["function_dispatch"].detect_functions.return_value = (True, ["mock_tool_call"])
        mock_conversational_deps["function_dispatch"].execute_functions.return_value = [
            {
                "function": "test_function",
                "arguments": {"param": "value"},
                "result": {"success": True, "message": "Function executed"}
            }
        ]
        
        # Mock streaming response
        mock_chunk = Mock()
        mock_chunk.choices = [Mock()]
        mock_chunk.choices[0].delta.content = "Function completed successfully."
        
        mock_conversational_deps["openai"].chat.completions.create.return_value = [mock_chunk]
        
        with patch('builtins.open', mock_open_with_artifacts(test_artifacts)):
            with patch('builtins.print'):
                model = ConversationalModel()
                response = model.ask("turn on device", speak=False)
                
                # Should have executed function and provided acknowledgment
                mock_conversational_deps["tts"].play_specified_audio.assert_called_with("I'm on it, sir.")
                assert "Function completed successfully." in response
    
    def test_ask_no_activation_keywords(self, mock_conversational_deps, test_artifacts):
        """Test ask method without activation keywords."""
        # Mock streaming response
        mock_chunk = Mock()
        mock_chunk.choices = [Mock()]
        mock_chunk.choices[0].delta.content = "Regular response"
        
        mock_conversational_deps["openai"].chat.completions.create.return_value = [mock_chunk]
        
        with patch('builtins.open', mock_open_with_artifacts(test_artifacts)):
            with patch('builtins.print'):
                model = ConversationalModel()
                response = model.ask("hello there", speak=False)
                
                # Should not attempt function detection
                mock_conversational_deps["function_dispatch"].detect_functions.assert_not_called()
                assert response == "Regular response"
    
    def test_ask_text_client_type(self, mock_conversational_deps):
        """Test ask method with text client type."""
        mock_chunk = Mock()
        mock_chunk.choices = [Mock()]
        mock_chunk.choices[0].delta.content = "Text response"
        
        mock_conversational_deps["openai"].chat.completions.create.return_value = [mock_chunk]
        
        with patch('builtins.print'):
            model = ConversationalModel()
            # Reset call counts after initialization (initialization calls TTS for test)
            mock_conversational_deps["tts"].play_specified_audio.reset_mock()
            
            response = model.ask("test", client_type="text")
            
            # Should not play audio for text client
            mock_conversational_deps["tts"].play_specified_audio.assert_not_called()
            assert response == "Text response"
    
    def test_add_function_results_to_conversation(self, mock_conversational_deps):
        """Test adding function results to conversation."""
        function_results = [
            {
                "function": "test_function_1",
                "arguments": {"param": "value"},
                "result": {"success": True, "message": "Success", "result": "data1"}
            },
            {
                "function": "test_function_2", 
                "arguments": {"param": "value"},
                "result": {"success": False, "error": "Failed"}
            }
        ]
        
        with patch('builtins.print'):
            model = ConversationalModel()
            initial_length = len(model.current_prompt)
            
            model._add_function_results_to_conversation(function_results)
            
            # Should have added system message with function results
            assert len(model.current_prompt) == initial_length + 1
            assert model.current_prompt[-1]["role"] == "system"
            content = model.current_prompt[-1]["content"]
            assert "INTERNAL FUNCTION RESULTS" in content
            assert "test_function_1" in content
            assert "test_function_2" in content
            assert "Success" in content
            assert "Failed" in content
    
    def test_sentence_splitting_for_tts(self, mock_conversational_deps):
        """Test that responses are properly split for TTS."""
        # Mock streaming response with punctuation
        chunks = [
            "Hello sir.",
            " How are you?",
            " I hope you're doing well!",
            " Let me know if you need anything..."
        ]
        
        mock_chunks = []
        for chunk_content in chunks:
            mock_chunk = Mock()
            mock_chunk.choices = [Mock()]
            mock_chunk.choices[0].delta.content = chunk_content
            mock_chunks.append(mock_chunk)
        
        mock_conversational_deps["openai"].chat.completions.create.return_value = mock_chunks
        
        with patch('builtins.print'):
            model = ConversationalModel()
            response = model.ask("test", speak=True, client_type="audio")
            
            # Should have called TTS for each sentence
            tts_calls = mock_conversational_deps["tts"].play_specified_audio.call_args_list
            assert len(tts_calls) >= 1  # At least one TTS call
            
            # Full response should be complete
            expected_response = "".join(chunks)
            assert response == expected_response


def mock_open_with_prompt_files(prompts_dir):
    """Create mock open function for prompt files."""
    def mock_open_func(filename, *args, **kwargs):
        if "initial_prompt_compartmentalized_with_json.txt" in filename:
            mock_file = Mock()
            mock_file.readlines.return_value = ["You are Jarvis, a helpful AI assistant."]
            mock_file.__enter__ = Mock(return_value=mock_file)
            mock_file.__exit__ = Mock(return_value=None)
            return mock_file
        elif "activation_keys.txt" in filename:
            mock_file = Mock()
            mock_file.readlines.return_value = ["test\n", "device\n", "weather\n"]
            mock_file.__enter__ = Mock(return_value=mock_file)
            mock_file.__exit__ = Mock(return_value=None)
            return mock_file
        elif "news_whitelist.txt" in filename or "news_blacklist.txt" in filename:
            mock_file = Mock()
            mock_file.readlines.return_value = ["technology\n", "science\n", "business\n"]
            mock_file.__enter__ = Mock(return_value=mock_file)
            mock_file.__exit__ = Mock(return_value=None)
            return mock_file
        else:
            # Return a default mock file instead of raising an error
            mock_file = Mock()
            mock_file.readlines.return_value = ["test content\n"]
            mock_file.__enter__ = Mock(return_value=mock_file)
            mock_file.__exit__ = Mock(return_value=None)
            return mock_file
    return mock_open_func


def mock_open_with_artifacts(artifacts_dir):
    """Create mock open function for artifact files."""
    def mock_open_func(filename, *args, **kwargs):
        if "activation_keys.txt" in filename:
            mock_file = Mock()
            mock_file.readlines.return_value = ["test\n", "device\n", "weather\n", "calendar\n"]
            mock_file.__enter__ = Mock(return_value=mock_file)
            mock_file.__exit__ = Mock(return_value=None)
            return mock_file
        elif "news_whitelist.txt" in filename or "news_blacklist.txt" in filename:
            mock_file = Mock()
            mock_file.readlines.return_value = ["technology\n", "science\n", "business\n"]
            mock_file.__enter__ = Mock(return_value=mock_file)
            mock_file.__exit__ = Mock(return_value=None)
            return mock_file
        else:
            # Return a default mock file instead of raising an error
            mock_file = Mock()
            mock_file.readlines.return_value = ["test content\n"]
            mock_file.__enter__ = Mock(return_value=mock_file)
            mock_file.__exit__ = Mock(return_value=None)
            return mock_file
    return mock_open_func