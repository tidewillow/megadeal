import json
import socket
import struct
import subprocess
import sys
import threading

import pytest

from scripts.extension_e2e import E2EError, ROOT, WebSocket, decode_frame, encode_frame, find_chromium


def test_real_extension_e2e():
    if find_chromium() is None:
        pytest.skip("Chromium not found")
    result = subprocess.run([sys.executable, str(ROOT / "scripts/extension_e2e.py")], cwd=ROOT,
                            capture_output=True, text=True, timeout=300)
    output = result.stdout + result.stderr
    if result.returncode == 2 and ("Chromium not found" in output or "port 8765 is busy" in output):
        pytest.skip(output.strip())
    assert result.returncode == 0, output
    assert "PASS summary:" in output, output


@pytest.mark.parametrize("size,masked", [(0, False), (15, False), (15, True), (126, False), (126, True),
                                         (65536, False), (65536, True)])
def test_websocket_frame_roundtrip(size, masked):
    payload = bytes(index % 256 for index in range(size))
    frame = encode_frame(payload, masked=masked, mask=b"test")
    sender, receiver = socket.socketpair()
    with sender, receiver:
        receiver.settimeout(5)
        writer = threading.Thread(target=sender.sendall, args=(frame,), daemon=True)
        writer.start()
        assert decode_frame(receiver) == (True, 1, payload)
        writer.join(timeout=5)
        assert not writer.is_alive()


def test_websocket_mask_and_126_length_encoding():
    frame = encode_frame(b"a" * 126, mask=b"\x01\x02\x03\x04")
    assert frame[:4] == b"\x81\xfe" + struct.pack("!H", 126)
    assert frame[4:8] == b"\x01\x02\x03\x04"
    assert frame[8:12] == bytes([ord("a") ^ index for index in (1, 2, 3, 4)])


def test_websocket_fragment_reassembly_with_ping_and_pong():
    sender, receiver = socket.socketpair()
    with sender, receiver:
        sender.settimeout(5)
        receiver.settimeout(5)
        websocket = WebSocket(receiver)
        payload = json.dumps({"result": "fixture " * 40}).encode()
        sender.sendall(encode_frame(payload[:20], fin=False, masked=False)
                       + encode_frame(b"keepalive", opcode=9, masked=False)
                       + encode_frame(b"old pong", opcode=10, masked=False)
                       + encode_frame(payload[20:], opcode=0, masked=False))
        assert websocket.receive() == payload.decode()
        assert decode_frame(sender) == (True, 10, b"keepalive")


def test_websocket_rejects_invalid_control_frame():
    with pytest.raises(E2EError, match="control frame"):
        encode_frame(b"oversized" * 20, opcode=9)
