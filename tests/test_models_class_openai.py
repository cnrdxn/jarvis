import pytest
import asyncio
from unittest.mock import Mock, patch, MagicMock, mock_open
from classes.ModelsClassOpenAI import ConversationalModel, pretty_print_chat_history


class TestConversationalModel:
    
    @patch('classes.ModelsClassOpenAI.TTS')
    @patch('classes.ModelsClassOpenAI.Config')
    @patch('builtins.open', mock_open(read_data="Test prompt content"))
    @patch('classes.ModelsClassOpenAI.openai.OpenAI')
    def test_init_sets_up_model_correctly(self, mock_openai, mock_config, mock_tts):
        mock_config.return_value.get_key.return_value = "test-api-key"
        mock_tts_instance = Mock()
        mock_tts.return_value = mock_tts_instance
        
        model = ConversationalModel()
        
        assert model.model == "gpt-4o-mini"
        assert model.max_exchanges == 1500
        assert len(model.current_prompt) == 6
        mock_openai.assert_called_once_with(api_key="test-api-key")
        mock_tts_instance.play_specified_audio.assert_called_once()

    @patch('classes.ModelsClassOpenAI.TTS')
    @patch('classes.ModelsClassOpenAI.Config')
    @patch('builtins.open', mock_open(read_data="Test prompt"))
    @patch('classes.ModelsClassOpenAI.openai.OpenAI')
    def test_clear_memory_resets_conversation(self, mock_openai, mock_config, mock_tts):
        mock_config.return_value.get_key.return_value = "test-api-key"
        
        model = ConversationalModel()
        model.addToQueue("extra message")
        assert len(model.current_prompt) == 7
        
        model.clear_memory()
        
        assert len(model.current_prompt) == 6
        assert model.current_prompt[0]["role"] == "user"
        assert model.current_prompt[1]["role"] == "assistant"

    @patch('classes.ModelsClassOpenAI.TTS')
    @patch('classes.ModelsClassOpenAI.Config')
    @patch('builtins.open', mock_open(read_data="Test prompt"))
    @patch('classes.ModelsClassOpenAI.openai.OpenAI')
    def test_add_to_queue_user_message(self, mock_openai, mock_config, mock_tts):
        mock_config.return_value.get_key.return_value = "test-api-key"
        
        model = ConversationalModel()
        initial_length = len(model.current_prompt)
        
        model.addToQueue("Hello Jarvis", user=True)
        
        assert len(model.current_prompt) == initial_length + 1
        assert model.current_prompt[-1]["role"] == "user"
        assert model.current_prompt[-1]["content"] == "Hello Jarvis"

    @patch('classes.ModelsClassOpenAI.TTS')
    @patch('classes.ModelsClassOpenAI.Config')
    @patch('builtins.open', mock_open(read_data="Test prompt"))
    @patch('classes.ModelsClassOpenAI.openai.OpenAI')
    def test_add_to_queue_assistant_message(self, mock_openai, mock_config, mock_tts):
        mock_config.return_value.get_key.return_value = "test-api-key"
        
        model = ConversationalModel()
        initial_length = len(model.current_prompt)
        
        model.addToQueue("Hello sir", user=False)
        
        assert len(model.current_prompt) == initial_length + 1
        assert model.current_prompt[-1]["role"] == "assistant"
        assert model.current_prompt[-1]["content"] == "Hello sir"

    @patch('classes.ModelsClassOpenAI.TTS')
    @patch('classes.ModelsClassOpenAI.Config')
    @patch('builtins.open', mock_open(read_data="Test prompt"))
    @patch('classes.ModelsClassOpenAI.openai.OpenAI')
    def test_add_to_queue_manages_max_exchanges(self, mock_openai, mock_config, mock_tts):
        mock_config.return_value.get_key.return_value = "test-api-key"
        
        model = ConversationalModel()
        model.max_exchanges = 8  # Set to small number for testing
        
        # Add messages to exceed max_exchanges
        for i in range(5):
            model.addToQueue(f"Message {i}")
        
        # Should have removed 2 messages (indices 4 and 4 again after first pop)
        assert len(model.current_prompt) == 8

    @patch('classes.ModelsClassOpenAI.TTS')
    @patch('classes.ModelsClassOpenAI.Config')
    @patch('builtins.open', mock_open(read_data="Test prompt"))
    @patch('classes.ModelsClassOpenAI.openai.OpenAI')
    def test_parse_output_prints_correctly(self, mock_openai, mock_config, mock_tts):
        mock_config.return_value.get_key.return_value = "test-api-key"
        
        model = ConversationalModel()
        
        with patch('builtins.print') as mock_print:
            model.parse_output("Test output")
            mock_print.assert_called_once_with("Test output")

    @patch('classes.ModelsClassOpenAI.TTS')
    @patch('classes.ModelsClassOpenAI.Config')
    @patch('builtins.open', mock_open(read_data="Test prompt"))
    @patch('classes.ModelsClassOpenAI.openai.OpenAI')
    @patch('builtins.print')
    def test_ask_method_streams_response(self, mock_print, mock_openai, mock_config, mock_tts):
        mock_config.return_value.get_key.return_value = "test-api-key"
        mock_tts_instance = Mock()
        mock_tts.return_value = mock_tts_instance
        
        # Mock streaming response
        mock_chunk1 = Mock()
        mock_chunk1.choices = [Mock()]
        mock_chunk1.choices[0].delta.content = "Hello, "
        
        mock_chunk2 = Mock()
        mock_chunk2.choices = [Mock()]
        mock_chunk2.choices[0].delta.content = "sir."
        
        mock_chunk3 = Mock()
        mock_chunk3.choices = [Mock()]
        mock_chunk3.choices[0].delta.content = None
        
        mock_stream = [mock_chunk1, mock_chunk2, mock_chunk3]
        mock_openai_instance = Mock()
        mock_openai.return_value = mock_openai_instance
        mock_openai_instance.chat.completions.create.return_value = mock_stream
        
        model = ConversationalModel()
        model.ask("Test question")
        
        # Verify OpenAI API was called correctly
        mock_openai_instance.chat.completions.create.assert_called_with(
            model="gpt-4o-mini",
            messages=model.current_prompt,
            stream=True
        )
        
        # Verify TTS was called with the complete response
        mock_tts_instance.play_specified_audio.assert_called()
        mock_tts_instance.wait_until_done.assert_called_once()

    @patch('classes.ModelsClassOpenAI.TTS')
    @patch('classes.ModelsClassOpenAI.Config')
    @patch('builtins.open', mock_open(read_data="Test prompt"))
    @patch('classes.ModelsClassOpenAI.openai.OpenAI')
    @patch('builtins.print')
    def test_ask_method_handles_sentence_splitting(self, mock_print, mock_openai, mock_config, mock_tts):
        mock_config.return_value.get_key.return_value = "test-api-key"
        mock_tts_instance = Mock()
        mock_tts.return_value = mock_tts_instance
        
        # Mock streaming response with sentence-ending punctuation
        mock_chunk1 = Mock()
        mock_chunk1.choices = [Mock()]
        mock_chunk1.choices[0].delta.content = "Hello, sir."
        
        mock_chunk2 = Mock()
        mock_chunk2.choices = [Mock()]
        mock_chunk2.choices[0].delta.content = " How are you?"
        
        mock_chunk3 = Mock()
        mock_chunk3.choices = [Mock()]
        mock_chunk3.choices[0].delta.content = None
        
        mock_stream = [mock_chunk1, mock_chunk2, mock_chunk3]
        mock_openai_instance = Mock()
        mock_openai.return_value = mock_openai_instance
        mock_openai_instance.chat.completions.create.return_value = mock_stream
        
        model = ConversationalModel()
        model.ask("Test question")
        
        # Should have called TTS multiple times due to sentence splitting
        assert mock_tts_instance.play_specified_audio.call_count >= 2


class TestUtilityFunctions:
    
    def test_pretty_print_chat_history(self):
        chat_history = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hello, sir"}
        ]
        
        with patch('builtins.print') as mock_print:
            pretty_print_chat_history(chat_history)
            
            expected_calls = [
                (('{"role": "user", "content": "Hello"}',),),
                (('{"role": "assistant", "content": "Hello, sir"}',),)
            ]
            assert mock_print.call_args_list == expected_calls


# Integration-style tests
class TestConversationalModelIntegration:
    
    @patch('classes.ModelsClassOpenAI.TTS')
    @patch('classes.ModelsClassOpenAI.Config')
    @patch('builtins.open', mock_open(read_data="You are Jarvis"))
    @patch('classes.ModelsClassOpenAI.openai.OpenAI')
    def test_full_conversation_flow(self, mock_openai, mock_config, mock_tts):
        mock_config.return_value.get_key.return_value = "test-api-key"
        mock_tts_instance = Mock()
        mock_tts.return_value = mock_tts_instance
        
        # Mock a complete conversation response
        mock_chunk = Mock()
        mock_chunk.choices = [Mock()]
        mock_chunk.choices[0].delta.content = "Understood, sir."
        
        mock_end_chunk = Mock()
        mock_end_chunk.choices = [Mock()]
        mock_end_chunk.choices[0].delta.content = None
        
        mock_stream = [mock_chunk, mock_end_chunk]
        mock_openai_instance = Mock()
        mock_openai.return_value = mock_openai_instance
        mock_openai_instance.chat.completions.create.return_value = mock_stream
        
        model = ConversationalModel()
        initial_length = len(model.current_prompt)
        
        with patch('builtins.print'):
            model.ask("What's the weather?")
        
        # Verify conversation history was updated
        assert len(model.current_prompt) == initial_length + 2  # user + assistant message
        assert model.current_prompt[-2]["role"] == "user"
        assert model.current_prompt[-2]["content"] == "What's the weather?"
        assert model.current_prompt[-1]["role"] == "assistant"
        assert model.current_prompt[-1]["content"] == "Understood, sir."