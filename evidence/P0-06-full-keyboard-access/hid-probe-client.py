import pathlib
import struct
import subprocess
import sys

from idb.grpc.idb_pb2 import HIDEvent

KEYS = {
    "tab": (43,),
    "space": (44,),
    "shift-tab": (225, 43),
    "a": (4,),
    "b": (5,),
    "escape": (41,),
    "help": (43, 11),
}


def frame(message):
    payload = message.SerializeToString()
    return struct.pack(">BI", 0, len(payload)) + payload


def key_frame(code, direction):
    message = HIDEvent()
    message.press.action.key.keycode = code
    message.press.direction = direction
    return frame(message)


def main(socket, action, destination):
    record = pathlib.Path(destination)
    keys = KEYS[action]
    delay = HIDEvent()
    delay.delay.duration = 0.12
    request = b"".join([
        *(key_frame(code, HIDEvent.DOWN) for code in keys),
        frame(delay),
        *(key_frame(code, HIDEvent.UP) for code in reversed(keys)),
    ])
    headers = record.with_suffix(".headers")
    record.with_suffix(".request").write_bytes(request)
    response = subprocess.run([
        "/usr/bin/curl", "-q", "--noproxy", "*", "--http2-prior-knowledge", "--unix-socket", socket,
        "--silent", "--show-error", "--fail", "--max-time", "5",
        "-H", "Content-Type: application/grpc", "-H", "TE: trailers",
        "--dump-header", str(headers), "--data-binary", "@-",
        "http://localhost/idb.CompanionService/hid",
    ], input=request, stdout=subprocess.PIPE, check=True)
    record.with_suffix(".response").write_bytes(response.stdout)
    if "grpc-status: 0" not in headers.read_text().lower().splitlines():
        raise RuntimeError(f"Simulator HID request failed for {action}")


if __name__ == "__main__":
    main(*sys.argv[1:])
