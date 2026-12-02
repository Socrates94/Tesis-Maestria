"""Suite de pruebas automatizadas para Stego-ZKP Access."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from cryptography.exceptions import InvalidTag

from core.stego_zkp_engine import (
    build_sample_zkp_proof,
    derive_session_keys,
    encrypt_and_embed,
    ensure_cover_image,
    extract_and_decrypt,
    generate_keypair,
    tamper_single_bit,
)


@pytest.fixture
def session_keys() -> tuple[bytes, bytes]:
    alice_priv = generate_keypair()
    bob_priv = generate_keypair()
    return derive_session_keys(alice_priv, bob_priv.public_key())


def test_full_encrypt_embed_extract_decrypt_cycle(tmp_path, session_keys):
    k_enc, k_prng = session_keys
    cover_path = ensure_cover_image(str(tmp_path / "cover.png"))
    stego_path = str(tmp_path / "stego.png")
    proof = build_sample_zkp_proof()

    metrics = encrypt_and_embed(cover_path, stego_path, proof, k_enc, k_prng)
    assert os.path.exists(stego_path)
    assert metrics["payload_bytes"] > 0

    recovered, extract_ms = extract_and_decrypt(stego_path, k_enc, k_prng)
    assert extract_ms >= 0.0
    assert recovered == proof


def test_perceptual_quality_psnr_and_ssim(tmp_path, session_keys):
    k_enc, k_prng = session_keys
    cover_path = ensure_cover_image(str(tmp_path / "cover.png"))
    stego_path = str(tmp_path / "stego.png")
    proof = build_sample_zkp_proof()

    metrics = encrypt_and_embed(cover_path, stego_path, proof, k_enc, k_prng)
    assert metrics["psnr_db"] > 50.0
    assert metrics["ssim"] > 0.999


def test_aead_integrity_tamper_single_bit_raises_invalid_tag(tmp_path, session_keys):
    k_enc, k_prng = session_keys
    cover_path = ensure_cover_image(str(tmp_path / "cover.png"))
    stego_path = str(tmp_path / "stego.png")
    tampered_path = str(tmp_path / "tampered.png")
    proof = build_sample_zkp_proof()

    encrypt_and_embed(cover_path, stego_path, proof, k_enc, k_prng)
    tamper_single_bit(stego_path, tampered_path, k_prng)

    with pytest.raises(InvalidTag):
        extract_and_decrypt(tampered_path, k_enc, k_prng)


def test_wrong_derived_key_fails_extraction(tmp_path, session_keys):
    k_enc, k_prng = session_keys
    cover_path = ensure_cover_image(str(tmp_path / "cover.png"))
    stego_path = str(tmp_path / "stego.png")
    proof = build_sample_zkp_proof()

    encrypt_and_embed(cover_path, stego_path, proof, k_enc, k_prng)

    # Llaves de otra sesión distinta
    eve_priv = generate_keypair()
    other_priv = generate_keypair()
    wrong_enc, wrong_prng = derive_session_keys(eve_priv, other_priv.public_key())

    with pytest.raises((InvalidTag, ValueError)):
        extract_and_decrypt(stego_path, wrong_enc, k_prng)

    with pytest.raises((InvalidTag, ValueError)):
        extract_and_decrypt(stego_path, k_enc, wrong_prng)
