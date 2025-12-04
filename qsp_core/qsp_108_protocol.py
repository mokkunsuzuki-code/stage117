# qsp_108_protocol.py
# QSP-108 Cryptographic Core
# HKDF-SHA256 + AES-256-GCM

from dataclasses import dataclass
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import os
import json

MIN_QKD_KEY_LEN = 32  # 256-bit AES key


@dataclass
class QSP108Ciphertext:
    nonce: bytes
    ciphertext: bytes
    tag: bytes
    associated_data: bytes

    def to_json(self) -> str:
        return json.dumps({
            "nonce": self.nonce.hex(),
            "ciphertext": self.ciphertext.hex(),
            "tag": self.tag.hex(),
            "aad": self.associated_data.hex(),
        })

    @staticmethod
    def from_json(js: str) -> "QSP108Ciphertext":
        obj = json.loads(js)
        return QSP108Ciphertext(
            bytes.fromhex(obj["nonce"]),
            bytes.fromhex(obj["ciphertext"]),
            bytes.fromhex(obj["tag"]),
            bytes.fromhex(obj["aad"]),
        )


def _derive_key(qkd_key: bytes) -> bytes:
    if len(qkd_key) < MIN_QKD_KEY_LEN:
        raise ValueError(f"QKD key too short: need {MIN_QKD_KEY_LEN} bytes")

    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=None,
        info=b"QSP108-AESGCM-KEY",
    )
    return hkdf.derive(qkd_key)


def qsp108_encrypt(qkd_key: bytes, plaintext: bytes, aad: bytes) -> QSP108Ciphertext:
    """
    AES-256-GCM で暗号化する
    """
    base_key = _derive_key(qkd_key)
    aesgcm = AESGCM(base_key)
    nonce = os.urandom(12)
    ct_with_tag = aesgcm.encrypt(nonce, plaintext, aad)
    ciphertext = ct_with_tag[:-16]
    tag = ct_with_tag[-16:]
    return QSP108Ciphertext(nonce, ciphertext, tag, aad)


def qsp108_decrypt(qkd_key: bytes, cipher_obj: QSP108Ciphertext) -> bytes:
    """
    AES-256-GCM で復号する
    """
    base_key = _derive_key(qkd_key)
    aesgcm = AESGCM(base_key)
    ct_with_tag = cipher_obj.ciphertext + cipher_obj.tag
    return aesgcm.decrypt(cipher_obj.nonce, ct_with_tag, cipher_obj.associated_data)
