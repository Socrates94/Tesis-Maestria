# Stego-ZKP Access — Proyecto Final de Criptografía (BUAP-FCC)

Aplicación standalone de control de acceso físico privado basada en un esquema de **triple blindaje**:

1. **Privacidad (ZKP):** Estructura de *Proof Presentation* AnonCreds / Hyperledger Indy (`nivel_acceso >= 3` y `estado == "Activo"` sin revelar matrícula, nombre ni DID).
2. **Confidencialidad e Integridad (AEAD):** Intercambio efímero **ECDH X25519** + **HKDF-SHA256** (`K_enc`, `K_prng`), compresión `zlib` y cifrado autenticado **AES-256-GCM** (Nonce 96 bits + Tag 128 bits).
3. **Ocultamiento (Esteganografía Adaptativa):** Dispersión pseudoaleatoria **PRNG-LSB** sembrada con `SHA256(K_prng)[:8]` sobre imágenes portadoras sin pérdida (`.png` / `.bmp`).

---

## Ejecución Rápida

### Ejecutar el binario compilado (no requiere Python)
```bash
./dist/StegoZKP_Access
```

### Ejecutar desde código fuente
```bash
source .venv/bin/activate
python gui_app.py
```

### Ejecutar pruebas automatizadas (`pytest`)
```bash
source .venv/bin/activate
pytest tests/ -v
```

---

## Resultados Verificados
* **Pruebas `pytest`:** `4/4 passed`
* **PSNR:** `78.04 dB` (`> 50 dB`, imperceptible)
* **SSIM:** `0.999999` (`> 0.999`)
* **MSE:** `0.001022` (`< 0.5`)
* **Detección de manipulación (1-Bit Flip):** `InvalidTag` detectada al instante por AES-256-GCM.

---

## Documentación Relacionada
* [ESTRATEGIA_ZKP_ESTEGANOGRAFIA.md](file:///home/daniel/Escritorio/Tesis%20Codigo/codigo/proyecto_final_criptografia/ESTRATEGIA_ZKP_ESTEGANOGRAFIA.md) — Fundamento teórico, primitivas y guión de exposición.
* [WALKTHROUGH_CRIPTOGRAFIA.md](file:///home/daniel/Escritorio/Tesis%20Codigo/codigo/proyecto_final_criptografia/WALKTHROUGH_CRIPTOGRAFIA.md) — Guía paso a paso de pruebas manuales, `pytest`, GUI y PyInstaller.
* [instrucciones_de_ejecuci_n_para_antigravity_m_dulo_stego_zkp_access.md](file:///home/daniel/Escritorio/Tesis%20Codigo/codigo/proyecto_final_criptografia/instrucciones_de_ejecuci_n_para_antigravity_m_dulo_stego_zkp_access.md) — Especificación técnica del módulo.
