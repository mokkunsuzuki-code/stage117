# message_frame.py
# QSP-117 Frame Builder
#
# [4 bytes] header_len
# [N bytes] header_json (utf-8)
# [8 bytes] payload_len
# [M bytes] payload

import json


def build_frame(header: dict, payload: bytes) -> bytes:
    header_bytes = json.dumps(
        header, ensure_ascii=False, sort_keys=True
    ).encode("utf-8")
    hlen = len(header_bytes).to_bytes(4, "big")
    plen = len(payload).to_bytes(8, "big")
    return hlen + header_bytes + plen + payload
