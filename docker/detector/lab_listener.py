"""Lab listener equivalent to the existing manual :9090 socket listener."""
import socket

with socket.socket() as listener:
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listener.bind(("0.0.0.0", 9090))
    listener.listen()
    print("LISTENING ON 9090", flush=True)
    while True:
        connection, address = listener.accept()
        with connection:
            connection.settimeout(1)
            try:
                connection.recv(4096)
            except (TimeoutError, ConnectionError):
                pass
