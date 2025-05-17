import socket

sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.connect(('192.168.0.21', 8765))
sock.sendall(b"ping")
sock.close()