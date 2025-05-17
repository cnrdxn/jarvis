import socket
import sounddevice as sd

def stream_audio_to_server(server_ip, server_port=8765, samplerate=16000, blocksize=3200, device=None):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((server_ip, server_port))
    print(f"[PI] Connected to {server_ip}:{server_port}, streaming audio...")

    def callback(indata, frames, time_info, status):
        try:
            sock.sendall(indata.tobytes())
        except Exception as e:
            print(f"[PI] Connection lost: {e}")
            raise sd.CallbackStop()

    try:
        with sd.InputStream(
            samplerate=samplerate,
            channels=1,
            dtype="int16",
            blocksize=blocksize,
            callback=callback,
            device=device
        ):
            print("[PI] Mic open. Press Ctrl+C to stop.")
            while True:
                pass  # keep the stream open
    except KeyboardInterrupt:
        print("\n[PI] Stopped by user.")
    finally:
        sock.close()
        print("[PI] Connection closed.")

stream_audio_to_server("192.168.0.21", "8765")