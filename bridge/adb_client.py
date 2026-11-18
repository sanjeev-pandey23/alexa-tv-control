#!/usr/bin/env python3
# Created by Sanjeev Pandey
# Pure-Python ADB client — no daemon or pip dependencies needed.
# Handles RSA auth with Android TV's custom key format.

import socket
import struct
import subprocess
import os
import base64
import tempfile

# ADB protocol constants
A_CNXN = 0x4e584e43
A_OPEN = 0x4e45504f
A_OKAY = 0x59414b4f
A_CLSE = 0x45534c43
A_WRTE = 0x45545257
A_AUTH = 0x48545541

ADB_VERSION = 0x01000000
MAX_PAYLOAD = 4096
AUTH_SIGNATURE = 2
AUTH_RSAPUBLICKEY = 3

RSANUMWORDS = 64  # 2048-bit key = 64 x 32-bit words


def _checksum(data):
    return sum(data) & 0xFFFFFFFF


def _pack_message(cmd, arg0, arg1, data=b''):
    hdr = struct.pack('<IIIIII', cmd, arg0, arg1, len(data),
                      _checksum(data), cmd ^ 0xFFFFFFFF)
    return hdr + data


def _read_message(sock):
    """Read a complete ADB message."""
    hdr = b''
    while len(hdr) < 24:
        chunk = sock.recv(24 - len(hdr))
        if not chunk:
            raise ConnectionError("Connection closed")
        hdr += chunk

    cmd, arg0, arg1, data_length, _, _ = struct.unpack('<IIIIII', hdr)

    data = b''
    while len(data) < data_length:
        chunk = sock.recv(data_length - len(data))
        if not chunk:
            raise ConnectionError("Connection closed")
        data += chunk

    return cmd, arg0, arg1, data


def _ensure_rsa_key(key_path):
    """Generate RSA key pair if not present."""
    if not os.path.exists(key_path):
        os.makedirs(os.path.dirname(key_path), exist_ok=True)
        os.system(f'openssl genrsa -out {key_path} 2048 2>/dev/null')


def _sign_token(key_path, token):
    """Sign auth token using SHA1 + RSA PKCS#1."""
    with tempfile.NamedTemporaryFile(delete=False) as f:
        f.write(token)
        tpath = f.name
    try:
        result = subprocess.run(
            ['openssl', 'dgst', '-sha1', '-sign', key_path, tpath],
            capture_output=True)
        return result.stdout
    finally:
        os.unlink(tpath)


def _get_adb_public_key(key_path):
    """Build ADB-format public key (Android's custom RSA struct + base64)."""
    # Extract modulus hex
    result = subprocess.run(
        ['openssl', 'rsa', '-in', key_path, '-modulus', '-noout'],
        capture_output=True)
    n_hex = result.stdout.decode().strip().split('=')[1]
    n = int(n_hex, 16)
    e = 65537

    # n0inv: -1/n[0] mod 2^32
    n0inv = pow(n, -1, 2**32)
    n0inv = (2**32 - n0inv) & 0xFFFFFFFF

    # rr: (2^(2*2048)) mod n
    rr = pow(2, 2 * 2048, n)

    # Pack as little-endian uint32 arrays
    def to_words(val):
        words = []
        for _ in range(RSANUMWORDS):
            words.append(val & 0xFFFFFFFF)
            val >>= 32
        return words

    key_struct = struct.pack('<I', RSANUMWORDS)
    key_struct += struct.pack('<I', n0inv)
    for w in to_words(n):
        key_struct += struct.pack('<I', w)
    for w in to_words(rr):
        key_struct += struct.pack('<I', w)
    key_struct += struct.pack('<I', e)

    hostname = socket.gethostname()
    return (base64.b64encode(key_struct).decode() + f' {hostname}\x00').encode()


class ADBClient:
    """Minimal ADB client for sending shell commands over TCP."""

    def __init__(self, host, port=5555, key_dir='/mnt/usb/alexa-bridge/adb_keys'):
        self.host = host
        self.port = port
        self.sock = None
        self.local_id = 1
        self.key_path = os.path.join(key_dir, 'adbkey')
        _ensure_rsa_key(self.key_path)

    def connect(self):
        """Connect and authenticate with the ADB device."""
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.settimeout(15)
        self.sock.connect((self.host, self.port))

        # Send CNXN
        self.sock.send(_pack_message(A_CNXN, ADB_VERSION, MAX_PAYLOAD, b'host::\x00'))
        cmd, _, _, data = _read_message(self.sock)

        if cmd == A_AUTH:
            # Sign the token
            sig = _sign_token(self.key_path, data)
            self.sock.send(_pack_message(A_AUTH, AUTH_SIGNATURE, 0, sig))
            cmd, _, _, data = _read_message(self.sock)

            if cmd == A_AUTH:
                # Send public key (user must approve on TV first time)
                pubkey = _get_adb_public_key(self.key_path)
                self.sock.send(_pack_message(A_AUTH, AUTH_RSAPUBLICKEY, 0, pubkey))
                self.sock.settimeout(45)  # longer timeout for user approval
                cmd, _, _, data = _read_message(self.sock)

        if cmd != A_CNXN:
            raise ConnectionError(f"Auth failed: {hex(cmd)}")

        return True

    def shell(self, command):
        """Execute a shell command and return output."""
        self.local_id += 1
        local_id = self.local_id

        # Open shell stream
        dest = f'shell:{command}\x00'.encode()
        self.sock.send(_pack_message(A_OPEN, local_id, 0, dest))

        cmd, arg0, arg1, data = _read_message(self.sock)
        if cmd != A_OKAY:
            raise ConnectionError(f"OPEN failed: {hex(cmd)}")

        remote_id = arg0
        output = b''

        # Read response
        while True:
            try:
                cmd, arg0, arg1, data = _read_message(self.sock)
                if cmd == A_WRTE:
                    output += data
                    self.sock.send(_pack_message(A_OKAY, local_id, remote_id))
                elif cmd == A_CLSE:
                    break
            except socket.timeout:
                break

        return output.decode('utf-8', errors='replace')

    def close(self):
        if self.sock:
            self.sock.close()
            self.sock = None


def run_shell(host, command, port=5555):
    """Run a shell command on an Android TV."""
    client = ADBClient(host, port)
    try:
        client.connect()
        return client.shell(command)
    finally:
        client.close()


if __name__ == '__main__':
    import sys
    if len(sys.argv) < 3:
        print("Usage: python3 adb_client.py <host:port> <command>")
        sys.exit(1)

    target = sys.argv[1]
    command = ' '.join(sys.argv[2:])
    host, port = target.split(':') if ':' in target else (target, '5555')

    print(f"Connecting to {host}:{port}...")
    result = run_shell(host, command, int(port))
    print(f"Result: {result}")
