"""
Integration tests for ecosystem components with WebSocket communication.

Tests the main application components (brain.py, clients) with comprehensive mocking.
"""

import pytest
import asyncio
import json
import threading
import time
from unittest.mock import Mock, patch, MagicMock, AsyncMock
import websockets
from websockets.exceptions import ConnectionClosed

# Test port constants (different from production)
TEST_BRAIN_PORT = 8003
TEST_CLIENT_PORT = 8004


class TestBrainServer:
    """Integration tests for brain.py server."""
    
    @pytest.fixture
    def mock_brain_deps(self, mock_config, isolated_test_environment):
        """Set up brain server dependencies."""
        with patch('ecosystem.brain.ConversationalModel') as mock_conv_model:
            mock_model = Mock()
            mock_model.ask.return_value = "Hello! How can I help you?"
            mock_model.clear_memory = Mock()
            mock_conv_model.return_value = mock_model
            
            yield {
                "conversational_model": mock_model,
                "test_env": isolated_test_environment
            }
    
    @pytest.mark.asyncio
    async def test_brain_server_startup(self, mock_brain_deps):
        """Test brain server starts correctly."""
        from ecosystem.brain import server_func
        
        # Start server in background task
        server_task = asyncio.create_task(
            asyncio.wait_for(server_func(TEST_BRAIN_PORT), timeout=1.0)
        )
        
        # Give server time to start
        await asyncio.sleep(0.1)
        
        # Try to connect
        try:
            async with websockets.connect(f"ws://localhost:{TEST_BRAIN_PORT}") as websocket:
                # Server should accept connection
                assert websocket.open
        except asyncio.TimeoutError:
            # Expected - server runs forever
            pass
        except ConnectionRefusedError:
            pytest.fail("Server failed to start")
        finally:
            server_task.cancel()
            try:
                await server_task
            except asyncio.CancelledError:
                pass
    
    @pytest.mark.asyncio
    async def test_brain_memory_clear_worker(self, mock_brain_deps):
        """Test memory clear worker functionality."""
        from ecosystem.brain import memory_clear_worker, conversational_model, memory_clear_event
        
        # Set the event (simulate activity)
        memory_clear_event.set()
        
        # Start memory clear worker
        worker_task = asyncio.create_task(memory_clear_worker())
        
        # Wait a short time (should not timeout with event set)
        await asyncio.sleep(0.1)
        
        # Cancel and verify no memory clear was called yet
        worker_task.cancel()
        mock_brain_deps["conversational_model"].clear_memory.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_brain_converse_function(self, mock_brain_deps):
        """Test brain converse function."""
        from ecosystem.brain import converse
        
        # Create mock websocket
        mock_websocket = AsyncMock()
        
        # Test normal conversation
        await converse("Hello Jarvis", mock_websocket, "text")
        
        # Should have called model and sent response
        mock_brain_deps["conversational_model"].ask.assert_called_with("Hello Jarvis", client_type="text")
        mock_websocket.send.assert_any_call("Hello! How can I help you?")
        mock_websocket.send.assert_any_call('{"status": "complete"}')
    
    @pytest.mark.asyncio
    async def test_brain_termination_signal(self, mock_brain_deps):
        """Test brain handles termination signal."""
        from ecosystem.brain import converse
        
        # Mock TTS for termination
        mock_brain_deps["conversational_model"].tts_client = Mock()
        mock_brain_deps["conversational_model"].tts_client.play_specified_audio = Mock()
        mock_brain_deps["conversational_model"].tts_client.wait_until_done = Mock()
        
        mock_websocket = AsyncMock()
        
        # Test termination signal
        await converse("TERMINATE_WITH_ACKNOWLEDGMENT", mock_websocket, "audio")
        
        # Should have played termination audio and sent terminated status
        mock_brain_deps["conversational_model"].tts_client.play_specified_audio.assert_called_with("understood sir")
        mock_websocket.send.assert_called_with('{"status": "terminated"}')
    
    @pytest.mark.asyncio
    async def test_brain_input_builder(self, mock_brain_deps):
        """Test brain input builder with message protocol."""
        from ecosystem.brain import input_builder
        
        # Create mock websocket with message sequence
        messages = [
            "CLIENT_TYPE:text",
            "Hello Jarvis",
            "__END_OF_TRANSMISSION__"
        ]
        
        mock_websocket = AsyncMock()
        mock_websocket.__aiter__.return_value = iter(messages)
        
        # Test input builder
        await input_builder(mock_websocket)
        
        # Should have processed the message
        mock_brain_deps["conversational_model"].ask.assert_called_with("Hello Jarvis", client_type="text")
    
    @pytest.mark.asyncio
    async def test_brain_client_type_handling(self, mock_brain_deps):
        """Test brain handles different client types."""
        from ecosystem.brain import input_builder
        
        # Test audio client
        audio_messages = [
            "CLIENT_TYPE:audio",
            "Turn on lights",
            "__END_OF_TRANSMISSION__"
        ]
        
        mock_websocket = AsyncMock()
        mock_websocket.__aiter__.return_value = iter(audio_messages)
        
        await input_builder(mock_websocket)
        
        # Should have used audio client type
        mock_brain_deps["conversational_model"].ask.assert_called_with("Turn on lights", client_type="audio")


class TestManualInputClient:
    """Integration tests for manual_input.py client."""
    
    @pytest.fixture
    def mock_manual_client_deps(self):
        """Set up manual input client dependencies."""
        with patch('asyncio.to_thread') as mock_to_thread:
            mock_to_thread.return_value = "test input"
            yield {"to_thread": mock_to_thread}
    
    @pytest.mark.asyncio
    async def test_manual_client_async_input(self, mock_manual_client_deps):
        """Test manual client async input function."""
        from ecosystem.manual_input import async_input
        
        result = await async_input("Test prompt: ")
        assert result == "test input"
    
    @pytest.mark.asyncio
    async def test_manual_client_wait_for_done(self, mock_manual_client_deps):
        """Test manual client wait for done functionality."""
        from ecosystem.manual_input import wait_for_done
        
        # Create mock websocket with completion message
        mock_websocket = AsyncMock()
        mock_websocket.__aiter__.return_value = iter([
            "Response text",
            '{"status": "complete"}'
        ])
        
        await wait_for_done(mock_websocket)
        # Should complete without error
    
    @pytest.mark.asyncio  
    async def test_manual_client_timeout_handling(self, mock_manual_client_deps):
        """Test manual client timeout handling."""
        from ecosystem.manual_input import wait_for_done_or_timeout
        
        # Create mock websocket that never sends completion
        mock_websocket = AsyncMock()
        mock_websocket.__aiter__.return_value = iter(["ongoing response..."])
        
        # Should timeout after specified time
        with pytest.raises(TimeoutError):
            await asyncio.wait_for(
                wait_for_done_or_timeout(mock_websocket, timeout_seconds=0.1), 
                timeout=0.2
            )


class TestTelegramClient:
    """Integration tests for telegram_client.py."""
    
    @pytest.fixture
    def mock_telegram_deps(self, mock_config):
        """Set up Telegram client dependencies."""
        with patch('telegram.ext.Application') as mock_app_class:
            mock_app = Mock()
            mock_builder = Mock()
            mock_builder.token.return_value = mock_builder
            mock_builder.build.return_value = mock_app
            mock_app_class.builder.return_value = mock_builder
            
            yield {
                "application": mock_app,
                "config": mock_config
            }
    
    def test_telegram_client_initialization(self, mock_telegram_deps):
        """Test Telegram client initializes correctly."""
        from ecosystem.telegram_client import JarvisTelegramClient
        
        client = JarvisTelegramClient(brain_port=TEST_BRAIN_PORT, authorized_user_id=12345)
        
        assert client.brain_port == TEST_BRAIN_PORT
        assert client.authorized_user_id == 12345
        assert client.bot_token == "test_telegram_api_12345"
    
    def test_telegram_user_authorization(self, mock_telegram_deps):
        """Test Telegram user authorization."""
        from ecosystem.telegram_client import JarvisTelegramClient
        
        # Test with no authorized user (first user gets authorized)
        client = JarvisTelegramClient(brain_port=TEST_BRAIN_PORT)
        
        assert client.is_user_authorized(12345) is True
        assert client.authorized_user_id == 12345
        
        # Second user should not be authorized
        assert client.is_user_authorized(67890) is False
    
    def test_telegram_rate_limiting(self, mock_telegram_deps):
        """Test Telegram rate limiting."""
        from ecosystem.telegram_client import JarvisTelegramClient
        
        client = JarvisTelegramClient(brain_port=TEST_BRAIN_PORT, authorized_user_id=12345)
        client.rate_limit_seconds = 0.1  # Short limit for testing
        
        # First message should not be rate limited
        assert client.is_rate_limited(12345) is False
        
        # Immediate second message should be rate limited
        assert client.is_rate_limited(12345) is True
        
        # After waiting, should not be rate limited
        time.sleep(0.15)
        assert client.is_rate_limited(12345) is False
    
    @pytest.mark.asyncio
    async def test_telegram_send_to_brain(self, mock_telegram_deps):
        """Test Telegram sending message to brain."""
        from ecosystem.telegram_client import JarvisTelegramClient
        
        client = JarvisTelegramClient(brain_port=TEST_BRAIN_PORT)
        
        # Mock websocket connection
        with patch('websockets.connect') as mock_connect:
            mock_websocket = AsyncMock()
            mock_websocket.__aenter__.return_value = mock_websocket
            mock_websocket.__aexit__.return_value = None
            
            # Mock brain response
            mock_websocket.__aiter__.return_value = iter([
                "Brain response",
                '{"status": "complete"}'
            ])
            
            mock_connect.return_value = mock_websocket
            
            success, response = await client.send_to_brain("Hello")
            
            assert success is True
            assert response == "Brain response"
            
            # Should have sent proper WebSocket messages
            mock_websocket.send.assert_any_call("CLIENT_TYPE:text")
            mock_websocket.send.assert_any_call("Hello")
            mock_websocket.send.assert_any_call("__END_OF_TRANSMISSION__")


class TestVisualClient:
    """Integration tests for visual_client.py."""
    
    @pytest.fixture
    def mock_visual_deps(self):
        """Set up visual client dependencies."""
        with patch('pygame.init') as mock_pygame_init, \
             patch('pygame.display.set_mode') as mock_display, \
             patch('pyaudio.PyAudio') as mock_pyaudio:
            
            mock_screen = Mock()
            mock_screen.get_width.return_value = 800
            mock_screen.get_height.return_value = 600
            mock_display.return_value = mock_screen
            
            yield {
                "pygame_init": mock_pygame_init,
                "screen": mock_screen,
                "pyaudio": mock_pyaudio
            }
    
    def test_visual_client_initialization(self, mock_visual_deps):
        """Test visual client initializes correctly."""
        from ecosystem.visual_client import JarvisVisual
        
        visual = JarvisVisual(width=800, height=600, fullscreen=False)
        
        assert visual.screen is not None
        assert visual.running is False
        assert visual.fps == 60
    
    def test_visual_audio_monitor_initialization(self, mock_visual_deps):
        """Test visual client audio monitor."""
        from ecosystem.visual_client import AudioMonitor
        
        monitor = AudioMonitor(sample_rate=44100, chunk_size=1024)
        
        assert monitor.sample_rate == 44100
        assert monitor.chunk_size == 1024
        assert len(monitor.audio_buffer) == 0
    
    def test_visual_ring_renderer_initialization(self, mock_visual_deps):
        """Test visual client ring renderer."""
        from ecosystem.visual_client import RingRenderer
        
        mock_screen = mock_visual_deps["screen"]
        renderer = RingRenderer(mock_screen)
        
        assert renderer.center == (400, 300)  # Center of 800x600 screen
        assert renderer.current_state == "idle"
    
    def test_visual_particle_system(self, mock_visual_deps):
        """Test visual client particle system."""
        from ecosystem.visual_client import ParticleSystem
        
        particles = ParticleSystem()
        
        assert len(particles.particles) == 0
        assert particles.max_particles == 50
        
        # Test particle emission
        particles.emit_particles((400, 300), 120, 80, 0.5, 0)
        assert len(particles.particles) > 0


class TestEndToEndWebSocketCommunication:
    """End-to-end WebSocket communication tests."""
    
    @pytest.mark.asyncio
    async def test_complete_conversation_flow(self, mock_config, isolated_test_environment):
        """Test complete conversation flow from client to brain and back."""
        # Mock all dependencies
        with patch('ecosystem.brain.ConversationalModel') as mock_conv_model:
            mock_model = Mock()
            mock_model.ask.return_value = "Test response from Jarvis"
            mock_conv_model.return_value = mock_model
            
            # Import after mocking
            from ecosystem.brain import server_func, input_builder
            
            # Start brain server
            server_task = asyncio.create_task(server_func(TEST_BRAIN_PORT))
            await asyncio.sleep(0.1)  # Let server start
            
            try:
                # Connect as client and send message
                async with websockets.connect(f"ws://localhost:{TEST_BRAIN_PORT}") as websocket:
                    # Send client type
                    await websocket.send("CLIENT_TYPE:text")
                    
                    # Send message
                    await websocket.send("Hello Jarvis")
                    
                    # Send end marker
                    await websocket.send("__END_OF_TRANSMISSION__")
                    
                    # Receive response
                    response = await websocket.recv()
                    assert response == "Test response from Jarvis"
                    
                    # Receive completion status
                    status = await websocket.recv()
                    status_data = json.loads(status)
                    assert status_data["status"] == "complete"
                    
            except Exception as e:
                pytest.fail(f"WebSocket communication failed: {e}")
            finally:
                server_task.cancel()
                try:
                    await server_task
                except asyncio.CancelledError:
                    pass
    
    @pytest.mark.asyncio
    async def test_multiple_concurrent_connections(self, mock_config):
        """Test brain server handles multiple concurrent connections."""
        with patch('ecosystem.brain.ConversationalModel') as mock_conv_model:
            mock_model = Mock()
            mock_model.ask.return_value = "Concurrent response"
            mock_conv_model.return_value = mock_model
            
            from ecosystem.brain import server_func
            
            # Start server
            server_task = asyncio.create_task(server_func(TEST_BRAIN_PORT))
            await asyncio.sleep(0.1)
            
            async def client_conversation(client_id):
                """Single client conversation."""
                try:
                    async with websockets.connect(f"ws://localhost:{TEST_BRAIN_PORT}") as websocket:
                        await websocket.send("CLIENT_TYPE:text")
                        await websocket.send(f"Hello from client {client_id}")
                        await websocket.send("__END_OF_TRANSMISSION__")
                        
                        response = await websocket.recv()
                        status = await websocket.recv()
                        
                        return response, json.loads(status)
                except Exception as e:
                    return None, {"error": str(e)}
            
            try:
                # Run multiple concurrent clients
                tasks = [client_conversation(i) for i in range(3)]
                results = await asyncio.gather(*tasks)
                
                # All clients should have received responses
                for response, status in results:
                    assert response == "Concurrent response"
                    assert status.get("status") == "complete"
                    
            finally:
                server_task.cancel()
                try:
                    await server_task
                except asyncio.CancelledError:
                    pass
    
    @pytest.mark.asyncio
    async def test_websocket_error_handling(self, mock_config):
        """Test WebSocket error handling."""
        with patch('ecosystem.brain.ConversationalModel') as mock_conv_model:
            # Make model raise exception
            mock_model = Mock()
            mock_model.ask.side_effect = Exception("Model error")
            mock_conv_model.return_value = mock_model
            
            from ecosystem.brain import server_func
            
            server_task = asyncio.create_task(server_func(TEST_BRAIN_PORT))
            await asyncio.sleep(0.1)
            
            try:
                async with websockets.connect(f"ws://localhost:{TEST_BRAIN_PORT}") as websocket:
                    await websocket.send("CLIENT_TYPE:text")
                    await websocket.send("Test message")
                    await websocket.send("__END_OF_TRANSMISSION__")
                    
                    # Should still receive some response (error handling)
                    try:
                        response = await asyncio.wait_for(websocket.recv(), timeout=1.0)
                        # If we get here, server handled the error gracefully
                        assert True
                    except asyncio.TimeoutError:
                        # If we timeout, server might have crashed - not good
                        pytest.fail("Server did not handle model error gracefully")
                        
            except ConnectionClosed:
                # Connection closed due to error - acceptable
                pass
            finally:
                server_task.cancel()
                try:
                    await server_task
                except asyncio.CancelledError:
                    pass
    
    @pytest.mark.asyncio
    async def test_websocket_protocol_validation(self, mock_config):
        """Test WebSocket protocol validation."""
        with patch('ecosystem.brain.ConversationalModel') as mock_conv_model:
            mock_model = Mock()
            mock_model.ask.return_value = "Protocol test response"
            mock_conv_model.return_value = mock_model
            
            from ecosystem.brain import server_func
            
            server_task = asyncio.create_task(server_func(TEST_BRAIN_PORT))
            await asyncio.sleep(0.1)
            
            try:
                # Test invalid protocol (missing END_OF_TRANSMISSION)
                async with websockets.connect(f"ws://localhost:{TEST_BRAIN_PORT}") as websocket:
                    await websocket.send("CLIENT_TYPE:text")
                    await websocket.send("Message without end marker")
                    
                    # Should not trigger conversation without END marker
                    try:
                        response = await asyncio.wait_for(websocket.recv(), timeout=0.5)
                        pytest.fail("Server should not respond without END_OF_TRANSMISSION")
                    except asyncio.TimeoutError:
                        # Expected - no response without proper protocol
                        pass
                
                # Test valid protocol
                async with websockets.connect(f"ws://localhost:{TEST_BRAIN_PORT}") as websocket:
                    await websocket.send("CLIENT_TYPE:text")
                    await websocket.send("Valid message")
                    await websocket.send("__END_OF_TRANSMISSION__")
                    
                    response = await websocket.recv()
                    status = await websocket.recv()
                    
                    assert response == "Protocol test response"
                    assert json.loads(status)["status"] == "complete"
                    
            finally:
                server_task.cancel()
                try:
                    await server_task
                except asyncio.CancelledError:
                    pass