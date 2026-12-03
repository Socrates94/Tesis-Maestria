"""Motor criptográfico y esteganográfico para Stego-ZKP Access.

Implementa el esquema de triple blindaje:
1. Capa ZKP: Estructura de Proof Presentation AnonCreds / Hyperledger Indy.
2. Capa AEAD: ECDH X25519 + HKDF-SHA256 + zlib + AES-256-GCM.
3. Capa Esteganográfica: PRNG-LSB sobre imágenes PNG sin pérdida.
"""

from __future__ import annotations

import hashlib
import json
import os
import struct
import time
import zlib
from datetime import datetime, timezone

import numpy as np
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import x25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from PIL import Image, ImageDraw

MAGIC = b"SZKP"
HEADER_BYTES = 20  # MAGIC (4B) + NONCE (12B) + LEN (4B)
HEADER_BITS = HEADER_BYTES * 8
HKDF_SALT = b"BUAP-FCC-CRIPTO-2026"
HKDF_INFO = b"stego-zkp-session"


def ensure_cover_image(path: str = "assets/portadora_buap.png") -> str:
    """Genera una imagen portadora institucional PNG (800x600 RGB) si no existe."""
    if os.path.exists(path):
        return path

    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)

    width, height = 800, 600
    # Gradiente sutil en tonos institucionales (azul oscuro BUAP) con textura
    y_idx, x_idx = np.mgrid[0:height, 0:width]
    r = np.clip(10 + (x_idx / width) * 18 + (np.sin(x_idx / 25.0) * 6), 0, 255).astype(np.uint8)
    g = np.clip(28 + (y_idx / height) * 32 + (np.cos(y_idx / 25.0) * 6), 0, 255).astype(np.uint8)
    b = np.clip(64 + ((x_idx + y_idx) / (width + height)) * 45, 0, 255).astype(np.uint8)
    arr = np.stack([r, g, b], axis=-1)

    img = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(img)

    # Marco y retícula geométrica institucional
    draw.rectangle([24, 24, width - 25, height - 25], outline=(197, 155, 39), width=3)
    draw.rectangle([36, 36, width - 37, height - 37], outline=(56, 189, 248), width=1)

    for gx in range(80, width - 60, 80):
        draw.line([(gx, 60), (gx, height - 60)], fill=(25, 65, 110), width=1)
    for gy in range(80, height - 60, 80):
        draw.line([(60, gy), (width - 60, gy)], fill=(25, 65, 110), width=1)

    # Emblema central
    cx, cy = width // 2, height // 2
    draw.ellipse([cx - 110, cy - 110, cx + 110, cy + 110], outline=(197, 155, 39), width=4)
    draw.ellipse([cx - 90, cy - 90, cx + 90, cy + 90], outline=(56, 189, 248), width=2)

    draw.text((cx - 135, 70), "BUAP - FACULTAD DE CIENCIAS DE LA COMPUTACION", fill=(226, 232, 240))
    draw.text((cx - 95, cy - 12), "STEGO-ZKP ACCESS", fill=(197, 155, 39))
    draw.text((cx - 140, cy + 12), "PASE VISUAL DIGITAL - CANAL ALTERNATIVO SIN NFC", fill=(56, 189, 248))
    draw.text((cx - 140, height - 75), "X25519 + HKDF-SHA256 + AES-256-GCM + PRNG-LSB", fill=(148, 163, 184))

    img.save(path, format="PNG")
    return path


def generate_keypair() -> x25519.X25519PrivateKey:
    """Genera un par de llaves efímeras sobre la curva X25519."""
    return x25519.X25519PrivateKey.generate()


def derive_session_keys(
    priv_key: x25519.X25519PrivateKey,
    peer_pub_key: x25519.X25519PublicKey,
) -> tuple[bytes, bytes]:
    """Ejecuta intercambio ECDH X25519 y deriva (k_enc, k_prng) con HKDF-SHA256."""
    shared_secret = priv_key.exchange(peer_pub_key)
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=64,
        salt=HKDF_SALT,
        info=HKDF_INFO,
    )
    material = hkdf.derive(shared_secret)
    return material[:32], material[32:]


def build_sample_zkp_proof() -> dict:
    """Construye un JSON de Proof Presentation ZKP verificado (AnonCreds)."""
    return {
        "protocol": "anoncreds-zkp-v1",
        "proof_verified": True,
        "hidden_attrs_disclosed": False,
        "action": "GRANT_PHYSICAL_ACCESS",
        "access_channel": "OPTICAL_STEGO_FALLBACK (NFC_ALTERNATIVE)",
        "replaces": "PLAIN_QR_CODE",
        "issuer_did": "did:indy:buap:EmisorOficialFCC2026",
        "schema_id": "did:indy:buap:2:CredencialAccesoBUAP:1.0",
        "revealed_attrs": {
            "estado": "Activo",
            "dependencia": "FCC-BUAP",
        },
        "requested_predicates": {
            "pred_nivel_acceso": {
                "name": "nivel_acceso",
                "p_type": ">=",
                "p_value": 3,
                "satisfied": True,
            }
        },
        "nonce": hashlib.sha256(os.urandom(16)).hexdigest()[:24],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def compute_metrics(cover_arr: np.ndarray, stego_arr: np.ndarray) -> dict:
    """Calcula MSE, PSNR (dB) y SSIM entre la imagen portadora y la estego."""
    cover_f = cover_arr.astype(np.float64)
    stego_f = stego_arr.astype(np.float64)

    mse = float(np.mean((cover_f - stego_f) ** 2))
    if mse == 0.0:
        psnr_db = float("inf")
    else:
        psnr_db = float(10.0 * np.log10((255.0 ** 2) / mse))

    # SSIM global por canal promediado (Wang et al., 2004)
    c1 = (0.01 * 255.0) ** 2
    c2 = (0.03 * 255.0) ** 2
    ssim_channels = []
    for ch in range(cover_f.shape[2]):
        x = cover_f[:, :, ch]
        y = stego_f[:, :, ch]
        mu_x = float(np.mean(x))
        mu_y = float(np.mean(y))
        var_x = float(np.var(x))
        var_y = float(np.var(y))
        cov_xy = float(np.mean((x - mu_x) * (y - mu_y)))
        num = (2.0 * mu_x * mu_y + c1) * (2.0 * cov_xy + c2)
        den = (mu_x ** 2 + mu_y ** 2 + c1) * (var_x + var_y + c2)
        ssim_channels.append(num / den)

    ssim = float(np.mean(ssim_channels))
    return {
        "mse": mse,
        "psnr_db": psnr_db,
        "ssim": ssim,
    }


def _prng_indices(total_bits: int, k_prng: bytes) -> np.ndarray:
    """Genera permutación pseudoaleatoria determinista sobre todos los bits RGB."""
    seed = int.from_bytes(hashlib.sha256(k_prng).digest()[:8], "big")
    rng = np.random.default_rng(seed)
    return rng.choice(total_bits, size=total_bits, replace=False)


def encrypt_and_embed(
    cover_path: str,
    output_path: str,
    zkp_payload: dict,
    k_enc: bytes,
    k_prng: bytes,
) -> dict:
    """Comprime, cifra con AES-256-GCM e incrusta el payload ZKP vía PRNG-LSB."""
    t0 = time.perf_counter()

    raw_json = json.dumps(zkp_payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    compressed = zlib.compress(raw_json, level=9)
    nonce = os.urandom(12)
    ct_with_tag = AESGCM(k_enc).encrypt(nonce, compressed, associated_data=MAGIC)

    packet = MAGIC + nonce + struct.pack(">I", len(ct_with_tag)) + ct_with_tag
    bits = np.unpackbits(np.frombuffer(packet, dtype=np.uint8))

    cover_img = Image.open(cover_path).convert("RGB")
    cover_arr = np.array(cover_img, dtype=np.uint8)
    flat = cover_arr.ravel().copy()

    total_bits = flat.size
    capacity_bytes = total_bits // 8
    if bits.size > total_bits:
        raise ValueError(
            f"Capacidad insuficiente: se requieren {bits.size} bits, disponibles {total_bits}."
        )

    indices = _prng_indices(total_bits, k_prng)[: bits.size]
    flat[indices] = (flat[indices] & 0xFE) | bits

    stego_arr = flat.reshape(cover_arr.shape)
    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    Image.fromarray(stego_arr, mode="RGB").save(output_path, format="PNG")

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    metrics = compute_metrics(cover_arr, stego_arr)
    metrics.update(
        {
            "payload_bytes": len(packet),
            "capacity_bytes": capacity_bytes,
            "usage_pct": (len(packet) / capacity_bytes) * 100.0,
            "embed_time_ms": elapsed_ms,
        }
    )
    return metrics


def extract_and_decrypt(
    stego_path: str,
    k_enc: bytes,
    k_prng: bytes,
) -> tuple[dict, float]:
    """Extrae el paquete PRNG-LSB y descifra/verifica el JSON ZKP con AES-256-GCM."""
    t0 = time.perf_counter()

    stego_img = Image.open(stego_path).convert("RGB")
    flat = np.array(stego_img, dtype=np.uint8).ravel()
    total_bits = flat.size

    perm = _prng_indices(total_bits, k_prng)
    header_bits = flat[perm[:HEADER_BITS]] & 1
    header_bytes = np.packbits(header_bits).tobytes()

    magic = header_bytes[:4]
    if magic != MAGIC:
        raise ValueError(f"Cabecera inválida: se esperaba {MAGIC!r}, se obtuvo {magic!r}")

    nonce = header_bytes[4:16]
    ct_len = struct.unpack(">I", header_bytes[16:20])[0]
    total_packet_bits = HEADER_BITS + ct_len * 8
    if total_packet_bits > total_bits:
        raise ValueError("Longitud de criptograma excede la capacidad de la imagen.")

    ct_bits = flat[perm[HEADER_BITS:total_packet_bits]] & 1
    ct_with_tag = np.packbits(ct_bits).tobytes()

    compressed = AESGCM(k_enc).decrypt(nonce, ct_with_tag, associated_data=MAGIC)
    raw_json = zlib.decompress(compressed)
    payload = json.loads(raw_json.decode("utf-8"))

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return payload, elapsed_ms


def tamper_single_bit(stego_path: str, tampered_path: str, k_prng: bytes) -> None:
    """Invierte exactamente 1 bit dentro de una coordenada activa del criptograma."""
    stego_img = Image.open(stego_path).convert("RGB")
    arr = np.array(stego_img, dtype=np.uint8)
    flat = arr.ravel().copy()

    perm = _prng_indices(flat.size, k_prng)
    # Apuntamos al primer bit del cuerpo del criptograma (después de los 160 bits de cabecera)
    target_idx = int(perm[HEADER_BITS])
    flat[target_idx] ^= 1

    out_dir = os.path.dirname(tampered_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    Image.fromarray(flat.reshape(arr.shape), mode="RGB").save(tampered_path, format="PNG")
