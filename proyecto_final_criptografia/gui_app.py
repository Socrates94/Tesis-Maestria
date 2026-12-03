"""Interfaz gráfica Tkinter para demostración de Stego-ZKP Access."""

from __future__ import annotations

import json
import os
import sys
import tkinter as tk
from tkinter import filedialog, scrolledtext

from cryptography.exceptions import InvalidTag
from PIL import Image, ImageTk

from core.stego_zkp_engine import (
    build_sample_zkp_proof,
    derive_session_keys,
    encrypt_and_embed,
    ensure_cover_image,
    extract_and_decrypt,
    generate_keypair,
    tamper_single_bit,
)


def _base_dir() -> str:
    """Devuelve el directorio de trabajo seguro tanto en script como en binario PyInstaller."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


class StegoZKPApp:
    """Aplicación de escritorio (tema oscuro) para demostrar triple blindaje Stego-ZKP."""

    BG_DARK = "#0F172A"
    BG_CARD = "#1E293B"
    FG_TEXT = "#F8FAFC"
    FG_MUTED = "#94A3B8"
    ACCENT_BLUE = "#38BDF8"
    ACCENT_GREEN = "#22C55E"
    ACCENT_RED = "#EF4444"
    ACCENT_GOLD = "#F59E0B"

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Stego-ZKP Access | BUAP-FCC Criptografía 2026")
        self.root.geometry("1120x760")
        self.root.configure(bg=self.BG_DARK)

        self.work_dir = _base_dir()
        self.assets_dir = os.path.join(self.work_dir, "assets")
        self.output_dir = os.path.join(self.work_dir, "output")
        os.makedirs(self.assets_dir, exist_ok=True)
        os.makedirs(self.output_dir, exist_ok=True)

        self.cover_path = ensure_cover_image(os.path.join(self.assets_dir, "portadora_buap.png"))
        self.stego_path = os.path.join(self.output_dir, "stego_zkp_result.png")
        self.tampered_path = os.path.join(self.output_dir, "stego_zkp_tampered.png")

        # Inicialización automática de llaves de sesión ECDH X25519 + HKDF-SHA256
        self.priv_emisor = generate_keypair()
        self.priv_verificador = generate_keypair()
        self.k_enc, self.k_prng = derive_session_keys(
            self.priv_emisor, self.priv_verificador.public_key()
        )

        self._cover_photo = None
        self._stego_photo = None

        self._build_ui()
        self._load_cover_preview(self.cover_path)
        self._log("[INIT] Sesión X25519 + HKDF-SHA256 inicializada correctamente.")
        self._log(f"[INIT] K_enc  (AES-256-GCM): {self.k_enc.hex()[:24]}...")
        self._log(f"[INIT] K_prng (PRNG-LSB)   : {self.k_prng.hex()[:24]}...")
        self._log(f"[INIT] Portadora cargada   : {self.cover_path}")

    def _build_ui(self) -> None:
        header = tk.Frame(self.root, bg=self.BG_DARK, pady=12)
        header.pack(fill=tk.X, padx=20)

        tk.Label(
            header,
            text="STEGO-ZKP ACCESS",
            font=("Segoe UI", 20, "bold"),
            fg=self.ACCENT_BLUE,
            bg=self.BG_DARK,
        ).pack(side=tk.LEFT)

        tk.Label(
            header,
            text="Canal Alternativo Óptico (Reemplazo Seguro de QR) | AnonCreds ZKP + X25519/AES-256-GCM + PRNG-LSB",
            font=("Segoe UI", 11),
            fg=self.FG_MUTED,
            bg=self.BG_DARK,
        ).pack(side=tk.LEFT, padx=16)

        # Barra de 4 botones principales
        btn_frame = tk.Frame(self.root, bg=self.BG_DARK, pady=6)
        btn_frame.pack(fill=tk.X, padx=20)

        btn_cfg = {
            "font": ("Segoe UI", 10, "bold"),
            "fg": "#FFFFFF",
            "relief": tk.FLAT,
            "padx": 14,
            "pady": 10,
            "cursor": "hand2",
        }

        tk.Button(
            btn_frame,
            text="1. Cargar Pase Visual (Cover)",
            bg="#334155",
            activebackground="#475569",
            command=self.on_load_cover,
            **btn_cfg,
        ).pack(side=tk.LEFT, padx=(0, 10))

        tk.Button(
            btn_frame,
            text="2. Cifrar e Incrustar ZKP",
            bg="#0284C7",
            activebackground="#0369A1",
            command=self.on_encrypt_embed,
            **btn_cfg,
        ).pack(side=tk.LEFT, padx=(0, 10))

        tk.Button(
            btn_frame,
            text="3. Extraer y Verificar Acceso",
            bg="#16A34A",
            activebackground="#15803D",
            command=self.on_extract_verify,
            **btn_cfg,
        ).pack(side=tk.LEFT, padx=(0, 10))

        tk.Button(
            btn_frame,
            text="4. Simular Ataque (1-Bit Flip)",
            bg="#DC2626",
            activebackground="#B91C1C",
            command=self.on_simulate_attack,
            **btn_cfg,
        ).pack(side=tk.LEFT)

        # Panel visual lado a lado
        img_container = tk.Frame(self.root, bg=self.BG_DARK, pady=10)
        img_container.pack(fill=tk.BOTH, expand=True, padx=20)

        left_card = tk.Frame(img_container, bg=self.BG_CARD, bd=1, relief=tk.SOLID)
        left_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        tk.Label(
            left_card,
            text="Pase Visual Portador (Cover Original)",
            font=("Segoe UI", 11, "bold"),
            fg=self.FG_TEXT,
            bg=self.BG_CARD,
            pady=6,
        ).pack()
        self.lbl_cover = tk.Label(left_card, bg=self.BG_CARD)
        self.lbl_cover.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        right_card = tk.Frame(img_container, bg=self.BG_CARD, bd=1, relief=tk.SOLID)
        right_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10, 0))
        tk.Label(
            right_card,
            text="Credencial Visual Estego (ZKP Incrustada)",
            font=("Segoe UI", 11, "bold"),
            fg=self.ACCENT_BLUE,
            bg=self.BG_CARD,
            pady=6,
        ).pack()
        self.lbl_stego = tk.Label(
            right_card,
            text="(Ejecuta el paso 2 para generar la imagen estego)",
            font=("Segoe UI", 10),
            fg=self.FG_MUTED,
            bg=self.BG_CARD,
        )
        self.lbl_stego.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Bitácora
        log_frame = tk.Frame(self.root, bg=self.BG_DARK, pady=8)
        log_frame.pack(fill=tk.X, padx=20, pady=(0, 14))

        tk.Label(
            log_frame,
            text="Bitácora Criptográfica y Telemetría",
            font=("Segoe UI", 10, "bold"),
            fg=self.FG_MUTED,
            bg=self.BG_DARK,
        ).pack(anchor=tk.W)

        self.log_box = scrolledtext.ScrolledText(
            log_frame,
            height=11,
            font=("Consolas", 10),
            bg="#020617",
            fg="#E2E8F0",
            insertbackground="#F8FAFC",
            relief=tk.FLAT,
            padx=10,
            pady=8,
        )
        self.log_box.pack(fill=tk.X, pady=(4, 0))

    def _log(self, msg: str) -> None:
        self.log_box.insert(tk.END, msg + "\n")
        self.log_box.see(tk.END)

    def _render_thumbnail(self, img_path: str) -> ImageTk.PhotoImage:
        img = Image.open(img_path).convert("RGB")
        img.thumbnail((480, 330), Image.Resampling.LANCZOS)
        return ImageTk.PhotoImage(img)

    def _load_cover_preview(self, path: str) -> None:
        self._cover_photo = self._render_thumbnail(path)
        self.lbl_cover.configure(image=self._cover_photo, text="")

    def _load_stego_preview(self, path: str) -> None:
        self._stego_photo = self._render_thumbnail(path)
        self.lbl_stego.configure(image=self._stego_photo, text="")

    def on_load_cover(self) -> None:
        chosen = filedialog.askopenfilename(
            title="Seleccionar Imagen Portadora",
            filetypes=[("Imágenes sin pérdida", "*.png *.bmp"), ("Todos", "*.*")],
        )
        if not chosen:
            return
        self.cover_path = chosen
        self._load_cover_preview(self.cover_path)
        self._log(f"[COVER] Nueva portadora seleccionada: {self.cover_path}")

    def on_encrypt_embed(self) -> None:
        proof = build_sample_zkp_proof()
        try:
            metrics = encrypt_and_embed(
                self.cover_path, self.stego_path, proof, self.k_enc, self.k_prng
            )
            self._load_stego_preview(self.stego_path)
            self._log("[CANAL] Modo Contingencia Óptica activo (sustituye QR visible; canal primario: NFC PN532).")
            self._log(
                "[EMBED] ZKP cifrado con AES-256-GCM e incrustado vía PRNG-LSB -> "
                f"{self.stego_path}"
            )
            self._log(
                f"        Payload: {metrics['payload_bytes']} B / "
                f"{metrics['capacity_bytes']} B ({metrics['usage_pct']:.4f}%) | "
                f"PSNR: {metrics['psnr_db']:.2f} dB | SSIM: {metrics['ssim']:.6f} | "
                f"MSE: {metrics['mse']:.6f} | Tiempo: {metrics['embed_time_ms']:.2f} ms"
            )
        except Exception as exc:
            self._log(f"[ERROR] Fallo en cifrado/incrustación: {exc}")

    def on_extract_verify(self) -> None:
        if not os.path.exists(self.stego_path):
            self._log("[WARN] Primero ejecuta '2. Cifrar e Incrustar ZKP'.")
            return
        try:
            payload, elapsed_ms = extract_and_decrypt(
                self.stego_path, self.k_enc, self.k_prng
            )
            self._log(f"[VERIFY] Extracción y descifrado exitoso en {elapsed_ms:.2f} ms.")
            self._log(json.dumps(payload, indent=2, ensure_ascii=False))
            if payload.get("proof_verified") and payload.get("action") == "GRANT_PHYSICAL_ACCESS":
                self._log(">>> RESULTADO: ACCESO CONCEDIDO (Prueba ZKP válida, privacidad preservada).")
            else:
                self._log(">>> RESULTADO: ACCESO DENEGADO (Predicado ZKP no satisfecho).")
        except InvalidTag:
            self._log("DEFENSA EXITOSA: AES-256-GCM detectó manipulación. ¡ACCESO DENEGADO!")
        except Exception as exc:
            self._log(f"[ERROR] Error al verificar: {exc}")

    def on_simulate_attack(self) -> None:
        if not os.path.exists(self.stego_path):
            self._log("[WARN] Primero ejecuta '2. Cifrar e Incrustar ZKP'.")
            return
        tamper_single_bit(self.stego_path, self.tampered_path, self.k_prng)
        self._log(f"[ATAQUE] 1 bit invertido en el criptograma estego -> {self.tampered_path}")
        try:
            extract_and_decrypt(self.tampered_path, self.k_enc, self.k_prng)
            self._log("[ALERTA] El ataque no fue detectado.")
        except InvalidTag:
            self._log("DEFENSA EXITOSA: AES-256-GCM detectó manipulación. ¡ACCESO DENEGADO!")
        except Exception as exc:
            self._log(f"DEFENSA EXITOSA: Integridad rechazada ({exc}). ¡ACCESO DENEGADO!")


def main() -> None:
    root = tk.Tk()
    StegoZKPApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
