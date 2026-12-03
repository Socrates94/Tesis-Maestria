# Walkthrough: Proyecto Final de Criptografía (`Stego-ZKP Access`)

## Módulo Híbrido de Triple Blindaje: AnonCreds ZKP + X25519/HKDF + AES-256-GCM + PRNG-LSB

> **Prerrequisito:** Haber leído [ESTRATEGIA_ZKP_ESTEGANOGRAFIA.md](file:///home/daniel/Escritorio/Tesis%20Codigo/codigo/proyecto_final_criptografia/ESTRATEGIA_ZKP_ESTEGANOGRAFIA.md) para entender la arquitectura y decisiones técnicas.
> **Resultado:** Aplicación de escritorio standalone (`gui_app.py`) y binario autocontenido (`dist/StegoZKP_Access`) que demuestra el esquema de triple blindaje sin depender de contenedores Docker ni alterar la infraestructura de la tesis.

---

## Tabla de Contenidos

1. [Estructura Real del Módulo](#1-estructura-real-del-módulo)
2. [Entorno Virtual e Instalación de Dependencias](#2-entorno-virtual-e-instalación-de-dependencias)
3. [Verificación Manual del Motor Criptográfico y Esteganográfico](#3-verificación-manual-del-motor-criptográfico-y-esteganográfico)
4. [Ejecución de la Suite de Pruebas (`pytest`)](#4-ejecución-de-la-suite-de-pruebas-pytest)
5. [Ejecución de la Interfaz Gráfica (`gui_app.py`)](#5-ejecución-de-la-interfaz-gráfica-gui_apppy)
6. [Compilación del Ejecutable Autocontenido (PyInstaller) y Empaquetado](#6-compilación-del-ejecutable-autocontenido-pyinstaller-y-empaquetado)
7. [Guión de Demostración en Vivo (4 Botones)](#7-guión-de-demostración-en-vivo-4-botones)
8. [Troubleshooting](#8-troubleshooting)

---

## 1. Estructura Real del Módulo

Todo el proyecto vive aislado dentro de `/home/daniel/Escritorio/Tesis Codigo/codigo/proyecto_final_criptografia/`:

```text
proyecto_final_criptografia/
├── core/
│   ├── __init__.py
│   └── stego_zkp_engine.py          # Motor ZKP + X25519 + HKDF + AES-256-GCM + PRNG-LSB + Métricas
├── assets/
│   └── portadora_buap.png           # Imagen institucional RGB 800x600 (autogenerada si falta)
├── output/
│   ├── stego_zkp_result.png         # Imagen estego generada
│   └── stego_zkp_tampered.png       # Imagen atacada (1-bit flip)
├── tests/
│   └── test_stego_zkp.py            # Suite de 4 pruebas automatizadas con pytest
├── gui_app.py                       # Interfaz gráfica Tkinter (tema oscuro #0F172A)
├── requirements.txt                 # Dependencias exactas
├── dist/
│   └── StegoZKP_Access              # Ejecutable autocontenido compilado con PyInstaller
└── StegoZKP_Access_Entrega.zip      # Paquete listo para entrega
```

---

## 2. Entorno Virtual e Instalación de Dependencias

```bash
cd "/home/daniel/Escritorio/Tesis Codigo/codigo/proyecto_final_criptografia"

# Crear entorno virtual (si aún no existe)
python3 -m venv .venv

# Activar entorno virtual
source .venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt
```

---

## 3. Verificación Manual del Motor Criptográfico y Esteganográfico

### 3.1 Prueba de ciclo completo (ECDH X25519 + HKDF + AES-256-GCM + PRNG-LSB)

```bash
cd "/home/daniel/Escritorio/Tesis Codigo/codigo/proyecto_final_criptografia"
source .venv/bin/activate

python -c "
from core.stego_zkp_engine import (
    ensure_cover_image, generate_keypair, derive_session_keys,
    build_sample_zkp_proof, encrypt_and_embed, extract_and_decrypt
)

cover = ensure_cover_image('assets/portadora_buap.png')
priv_a, priv_b = generate_keypair(), generate_keypair()
k_enc, k_prng = derive_session_keys(priv_a, priv_b.public_key())

proof = build_sample_zkp_proof()
metrics = encrypt_and_embed(cover, 'output/test_stego.png', proof, k_enc, k_prng)
print(f\"Capacidad: {metrics['capacity_bytes']:,} bytes | Payload: {metrics['payload_bytes']} bytes ({metrics['usage_pct']:.4f}%)\")
print(f\"PSNR: {metrics['psnr_db']:.2f} dB | SSIM: {metrics['ssim']:.6f} | MSE: {metrics['mse']:.6f}\")

recovered, ms = extract_and_decrypt('output/test_stego.png', k_enc, k_prng)
assert recovered == proof, 'ERROR: El payload recuperado no coincide'
print(f'✅ Cifrado + Esteganografía PRNG-LSB funcionando correctamente ({ms:.2f} ms)')
"
```

### 3.2 Prueba manual de defensa contra manipulación (1-Bit Flip)

```bash
cd "/home/daniel/Escritorio/Tesis Codigo/codigo/proyecto_final_criptografia"
source .venv/bin/activate

python -c "
from cryptography.exceptions import InvalidTag
from core.stego_zkp_engine import (
    ensure_cover_image, generate_keypair, derive_session_keys,
    build_sample_zkp_proof, encrypt_and_embed, extract_and_decrypt,
    tamper_single_bit
)

cover = ensure_cover_image('assets/portadora_buap.png')
priv_a, priv_b = generate_keypair(), generate_keypair()
k_enc, k_prng = derive_session_keys(priv_a, priv_b.public_key())

encrypt_and_embed(cover, 'output/stego_zkp_result.png', build_sample_zkp_proof(), k_enc, k_prng)
tamper_single_bit('output/stego_zkp_result.png', 'output/stego_zkp_tampered.png', k_prng)

try:
    extract_and_decrypt('output/stego_zkp_tampered.png', k_enc, k_prng)
    raise AssertionError('No se detectó la manipulación')
except InvalidTag:
    print('✅ DEFENSA EXITOSA: AES-256-GCM detectó la alteración de 1 solo bit (InvalidTag).')
"
```

---

## 4. Ejecución de la Suite de Pruebas (`pytest`)

```bash
cd "/home/daniel/Escritorio/Tesis Codigo/codigo/proyecto_final_criptografia"
source .venv/bin/activate
pytest tests/ -v
```

Salida esperada (`4 passed`):
* `test_full_encrypt_embed_extract_decrypt_cycle` — Ciclo completo cifrado + estego + descifrado con coincidencia exacta del JSON ZKP.
* `test_perceptual_quality_psnr_and_ssim` — Verifica `psnr_db > 50.0` y `ssim > 0.999`.
* `test_aead_integrity_tamper_single_bit_raises_invalid_tag` — Confirma que alterar 1 bit dispara `InvalidTag`.
* `test_wrong_derived_key_fails_extraction` — Verifica rechazo ante llaves de sesión incorrectas.

**Métricas de referencia obtenidas en `800×600` RGB:**
* **PSNR:** `78.04 dB` (meta `> 50.0 dB`)
* **SSIM:** `0.999999` (meta `> 0.999`)
* **MSE:** `0.001022` (meta `< 0.5`)
* **Payload / Capacidad:** `365 B / 180,000 B` (`0.2028%`)

---

## 5. Ejecución de la Interfaz Gráfica (`gui_app.py`)

**Opción A — Desde código fuente Python:**
```bash
cd "/home/daniel/Escritorio/Tesis Codigo/codigo/proyecto_final_criptografia"
source .venv/bin/activate
python gui_app.py
```

**Opción B — Usando el ejecutable autocontenido (sin Python ni `.venv`):**
```bash
cd "/home/daniel/Escritorio/Tesis Codigo/codigo/proyecto_final_criptografia"
./dist/StegoZKP_Access
```

---

## 6. Compilación del Ejecutable Autocontenido (PyInstaller) y Empaquetado

Si realizas cambios en `core/` o `gui_app.py`, recompila el binario y regenera el `.zip`:

```bash
cd "/home/daniel/Escritorio/Tesis Codigo/codigo/proyecto_final_criptografia"
source .venv/bin/activate

pyinstaller --onefile --windowed --name StegoZKP_Access gui_app.py

zip -r StegoZKP_Access_Entrega.zip core/ gui_app.py tests/ requirements.txt assets/ dist/StegoZKP_Access -x "*/__pycache__/*" "*.pyc"
```

---

## 7. Guión de Demostración en Vivo (4 Botones)

Al abrir `StegoZKP_Access`, la sesión **ECDH X25519 + HKDF-SHA256** se inicializa automáticamente y carga `assets/portadora_buap.png`:

1. **`1. Cargar Imagen Cover`** *(Opcional)*: Permite cargar cualquier `.png` o `.bmp` personalizado como portadora.
2. **`2. Cifrar e Incrustar ZKP`**: Comprime con `zlib`, cifra el *Proof Presentation* AnonCreds con `AES-256-GCM`, dispersa los bits con `PRNG-LSB`, muestra ambas imágenes lado a lado y reporta `PSNR`, `SSIM`, `MSE` y latencia en ms.
3. **`3. Extraer y Verificar Acceso`**: Reconstruye la secuencia con `K_prng`, valida la cabecera `SZKP`, descifra y verifica la etiqueta GCM, imprime el JSON ZKP recuperado y confirma **`ACCESO CONCEDIDO`**.
4. **`4. Simular Ataque (1-Bit Flip)`**: Invierte exactamente 1 bit dentro de una coordenada activa del criptograma en `output/stego_zkp_tampered.png` e intenta extraerlo. AES-256-GCM lanza `InvalidTag` y la bitácora muestra **`DEFENSA EXITOSA: AES-256-GCM detectó manipulación. ¡ACCESO DENEGADO!`**.

---

## 8. Troubleshooting

* **`ModuleNotFoundError: No module named 'core'` al correr `pytest`:** Asegúrate de estar dentro de `proyecto_final_criptografia/` y con `.venv` activado. `tests/test_stego_zkp.py` ya incluye el directorio raíz en `sys.path`.
* **Error de capacidad insuficiente:** La imagen portadora debe ser `.png` o `.bmp` (sin compresión con pérdida como `.jpg`) y tener suficiente resolución (la portadora por defecto de `800×600` soporta hasta `180,000` bytes).
* **No abre la ventana gráfica en Linux:** Verifica que `python3-tk` esté instalado en el sistema (`sudo apt install python3-tk`) si ejecutas desde código fuente.
