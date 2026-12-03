"""Read-only Modbus TCP subset, bound exclusively to IPv4 loopback; not production."""
import socket
import socketserver
import struct
import threading


def receive(sock, count):
    data = b''
    while len(data) < count:
        part = sock.recv(count - len(data))
        if not part:
            raise ConnectionError('truncated Modbus frame')
        data += part
    return data


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(1)
        try:
            header = receive(self.request, 7)
            tid, proto, length, unit = struct.unpack('>HHHB', header)
            if proto != 0 or not 2 <= length <= 254:
                return
            body = receive(self.request, length - 1)   # function code and data; read it all so a long FC16 gets an answer too
            function = body[0]
            if function == 3 and length != 6:
                return
            if body == b'\x03\x00\x00\x00\x01':
                pdu = struct.pack('>BBH', 3, 2, self.server.register)
            else:
                pdu = bytes((function | 0x80, 2 if function == 3 else 1))
            self.request.sendall(struct.pack('>HHHB', tid, 0, len(pdu) + 1, unit) + pdu)
        except (ConnectionError, OSError):
            return


class Server:
    def __init__(self, register):
        if not isinstance(register, int) or not 0 <= register <= 65535:
            raise ValueError('register must be uint16')
        self.server = socketserver.TCPServer(('127.0.0.1', 0), Handler)
        self.server.register = register
        self.address = self.server.server_address
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()


def read_temperature(address, timeout=1):
    if address[0] != '127.0.0.1':
        raise ValueError('loopback only')
    with socket.create_connection(address, timeout=timeout) as sock:
        sock.sendall(struct.pack('>HHHBBHH', 1, 0, 6, 1, 3, 0, 1))
        header = receive(sock, 7)
        tid, proto, length, unit = struct.unpack('>HHHB', header)
        if (tid, proto, unit, length) != (1, 0, 1, 5):
            raise ValueError('unexpected response header')
        function, size, word = struct.unpack('>BBH', receive(sock, 4))
        if (function, size) != (3, 2):
            raise ValueError('unexpected response')
        return (word if word < 32768 else word - 65536) / 10


if __name__ == '__main__':
    with Server(215) as server:
        print(f'loopback FC03 register 0: {read_temperature(server.address):.1f} °C')
