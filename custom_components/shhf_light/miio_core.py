"""Local miIO client for the Xiaomi AC Partner. No python-miio dependency.

Protocol facts verified 2026-12-28 against lumi.acpartner.mcn02:
  hello packet is 32 bytes with magic 0x2131
  AES-128-CBC, key is md5(token), iv is md5(key + token), PKCS7 padding
  plaintext payload is the JSON body only, without trailing NUL
  checksum is md5(header16 + token + payload)
  header ts must be handshake ts + 2
"""
import hashlib
import json
import logging
import socket
import struct

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

LOGGER = logging.getLogger(__name__)

PORT = 54321
HELLO = bytes.fromhex("21310020") + b"\xff" * 28
MAGIC = 0x2131


class MiioError(Exception):
    """Base error for local miIO failures."""


class MiioTimeout(MiioError):
    """Device did not answer in time."""


class MiioProtocolError(MiioError):
    """Device answered with an error or an unreadable packet."""


def pad16(data):
    n = 16 - len(data) % 16
    return data + bytes([n]) * n


def unpad16(data):
    if not data:
        return data
    n = data[-1]
    if 0 < n <= 16:
        return data[:-n]
    return data


def aes_cbc(key, iv, data, encrypt):
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    op = cipher.encryptor() if encrypt else cipher.decryptor()
    return op.update(data) + op.finalize()


class MiioLocal:
    """Synchronous client, run inside the executor."""

    def __init__(self, ip, token, timeout=6.0, did=None):
        token = (token or "").strip()
        if len(token) != 32:
            raise MiioError("token must be 32 hex characters")
        self.ip = ip
        self.did = str(did) if did is not None else ""
        self.token = bytes.fromhex(token)
        self.key = hashlib.md5(self.token).digest()
        self.iv = hashlib.md5(self.key + self.token).digest()
        self.timeout = timeout

    def build_packet(self, did, ts, method, params):
        body = json.dumps(
            {"id": 1, "method": method, "params": params}, separators=(",", ":")
        ).encode()
        payload = aes_cbc(self.key, self.iv, pad16(body), True)
        header = struct.pack(">HHIII", MAGIC, 32 + len(payload), 0, did, ts)
        checksum = hashlib.md5(header + self.token + payload).digest()
        return header + checksum + payload

    def request(self, method, params):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(self.timeout)
        try:
            sock.sendto(HELLO, (self.ip, PORT))
            try:
                hello, _ = sock.recvfrom(1024)
            except socket.timeout as err:
                raise MiioTimeout("hello timeout") from err
            if len(hello) < 32 or struct.unpack(">H", hello[:2])[0] != MAGIC:
                raise MiioProtocolError("unexpected hello reply")
            did = struct.unpack(">I", hello[8:12])[0]
            ts = struct.unpack(">I", hello[12:16])[0]

            sock.sendto(self.build_packet(did, ts + 2, method, params), (self.ip, PORT))
            try:
                data, _ = sock.recvfrom(8192)
            except socket.timeout as err:
                raise MiioTimeout(method + " timeout") from err
        finally:
            sock.close()

        length = struct.unpack(">H", data[2:4])[0]
        raw = data[32:length]
        try:
            plain = unpad16(aes_cbc(self.key, self.iv, raw, False))
            reply = json.loads(plain.decode("utf-8", "replace"))
        except Exception as err:
            raise MiioProtocolError("cannot decode reply: " + str(err)) from err

        if "error" in reply:
            info = reply["error"]
            raise MiioProtocolError(
                method + " rejected: code=" + str(info.get("code"))
                + " msg=" + str(info.get("message"))
            )
        return reply.get("result")

    def get_prop(self, props):
        return self.request("get_prop", props) or []

    def set_prop(self, prop, value):
        return self.request("set_" + prop, [value])

    def get_properties(self, pairs):
        """Read MIoT properties given an iterable of (siid, piid)."""
        params = [
            {"did": self.did, "siid": int(siid), "piid": int(piid)}
            for siid, piid in pairs
        ]
        result = self.request("get_properties", params) or []
        values = {}
        for item in result:
            if isinstance(item, dict) and item.get("code") == 0:
                values[(item.get("siid"), item.get("piid"))] = item.get("value")
        return values

    def set_properties(self, entries):
        """Write MIoT properties given an iterable of (siid, piid, value)."""
        params = [
            {"did": self.did, "siid": int(siid), "piid": int(piid), "value": value}
            for siid, piid, value in entries
        ]
        return self.request("set_properties", params)


def probe_blocking(ip, timeout=4.0):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    try:
        sock.sendto(HELLO, (ip, PORT))
        data, _ = sock.recvfrom(1024)
    except (socket.timeout, OSError):
        return None
    finally:
        sock.close()
    if len(data) < 32 or struct.unpack(">H", data[:2])[0] != MAGIC:
        return None
    return {
        "did": struct.unpack(">I", data[8:12])[0],
        "ts": struct.unpack(">I", data[12:16])[0],
    }