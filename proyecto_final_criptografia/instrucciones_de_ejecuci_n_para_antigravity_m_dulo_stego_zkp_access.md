# Instrucciones de Implementación Autónoma: Módulo `Stego-ZKP Access`

> **Para el Agente de Desarrollo (Antigravity):** Lee atentamente estas instrucciones y ejecuta la construcción completa del módulo experimental para el proyecto final de la materia de **Criptografía** (entrega: 3 de diciembre de 2026).

---

## ⚠️ REGLA DE SEGURIDAD CRÍTICA (CERO IMPACTO EN LA TESIS)

1. **Aislamiento Total:** Todo el código, assets, outputs y binarios deben crearse **exclusivamente** dentro del directorio:
   `/home/daniel/Escritorio/Tesis Codigo/Tesis-Maestria/proyecto_final_criptografia/`
2. **Prohibido modificar archivos existentes:** **NO** edites, borres ni reinicies ningún archivo, contenedor Docker, red (`ssi-network`), servicio FastAPI ni configuración existente del proyecto de tesis (`emisor`, `verificador_borde`, `von-network`, `mosquitto`, `esp32`, etc.).
3. **Ejecución Standalone:** Este módulo debe funcionar de manera 100% autónoma (sin depender de contenedores levantados) y compilarse en un ejecutable independiente para la demostración en vivo.

---

## 1. Objetivo Técnico

Construir y empaquetar la aplicación **Stego-ZKP Access**, un sistema híbrido de control de acceso privado que implementa un esquema de **triple blindaje**:
1. **Capa de Privacidad (ZKP):** Simulación/estructuración de un *Proof Presentation* verificado de Hyperledger Indy / AnonCreds (`nivel_acceso >= 3` y `estado == "Activo"` sin revelar matrícula, nombre ni DID).
2. **Capa de Confidencialidad e Integridad (AEAD):** Derivación de llaves efímeras mediante intercambio **ECDH sobre curva X25519** + **HKDF-SHA256**, compresión `zlib` y cifrado autenticado con **AES-256-GCM** (Nonce de 96 bits + Tag de 128 bits).
3. **Capa de Ocultamiento (Esteganografía Adaptativa):** Dispersión pseudoaleatoria de bits menos significativos (**PRNG-LSB** mediante permutación determinista sembrada con `K_prng`) sobre imágenes portadoras sin pérdida (`.png`).

---

## 2. Estructura de Directorios a Crear

Dentro de `/home/daniel/Escritorio/Tesis Codigo/Tesis-Maestria/proyecto_final_criptografia/`, crea la siguiente estructura:

```text
proyecto_final_criptografia/
├── core/
│   ├── __init__.py
│   └── stego_zkp_engine.py      # Motor X25519 + HKDF + AES-256-GCM + PRNG-LSB + Métricas
├── assets/
│   └── portadora_buap.png       # Generada automáticamente si no existe
├── output/                      # Imágenes estego y pruebas de ataque generadas
├── tests/
│   └── test_stego_zkp.py        # Suite de pruebas automatizadas (pytest)
├── gui_app.py                   # Interfaz gráfica (Tkinter) con 4 acciones de demostración
├── requirements.txt             # Dependencias exactas
└── dist/                        # Ejecutable autocontenido compilado con PyInstaller
```

---

## 3. Especificación de Archivos a Implementar

### 3.1 `requirements.txt`
```text
cryptography>=42.0.0
pillow>=10.0.0
numpy>=1.26.0
pyinstaller>=6.0.0
pytest>=8.0.0
```

### 3.2 `core/stego_zkp_engine.py`
Debe contener las siguientes funciones exactas:
* `ensure_cover_image(path="assets/portadora_buap.png") -> str`: Si no existe una imagen PNG en `assets/portadora_buap.png`, genera automáticamente una imagen institucional PNG de `800x600` píxeles en modo RGB.
* `generate_keypair()`: Genera un par de llaves efímeras `X25519PrivateKey`.
* `derive_session_keys(priv_key, peer_pub_key) -> tuple[bytes, bytes]`: Ejecuta intercambio ECDH X25519 y expande el secreto con `HKDF(SHA256, length=64, salt=b"BUAP-FCC-CRIPTO-2026", info=b"stego-zkp-session")` retornando `(k_enc, k_prng)` de 32 bytes cada una.
* `build_sample_zkp_proof() -> dict`: Construye el JSON de prueba ZKP verificado (`protocol: "anoncreds-zkp-v1"`, predicado `nivel_acceso >= 3`, `hidden_attrs_disclosed: False`, `action: "GRANT_PHYSICAL_ACCESS"`).
* `encrypt_and_embed(cover_path, output_path, zkp_payload, k_enc, k_prng) -> dict`:
  * Serializa a JSON compacto y comprime con `zlib.compress(..., level=9)`.
  * Cifra con `AESGCM(k_enc).encrypt(nonce, compressed, associated_data=b"SZKP")` usando `nonce = os.urandom(12)`.
  * Empaqueta como: `MAGIC (4B: b"SZKP") + NONCE (12B) + LEN (4B uint32 big-endian) + CIPHERTEXT_WITH_TAG`.
  * Convierte a bits (`np.unpackbits`) y usa un generador `np.random.default_rng(seed)` (con `seed` derivada de `SHA256(k_prng)[:8]`) para seleccionar índices únicos sin reemplazo (`rng.choice(..., replace=False)`) sobre el arreglo aplanado RGB e insertar cada bit en el LSB (`(val & 0xFE) | bit`).
  * Guarda el PNG en `output_path` y retorna métricas: `mse`, `psnr_db`, `ssim`, `payload_bytes`, `capacity_bytes`, `usage_pct`, `embed_time_ms`.
* `extract_and_decrypt(stego_path, k_enc, k_prng) -> tuple[dict, float]`:
  * Reconstruye la misma secuencia pseudoaleatoria con `k_prng`, lee los primeros 160 bits (20 bytes de cabecera), valida `MAGIC == b"SZKP"`, lee la longitud `ct_len`, extrae el resto de bits del paquete y descifra con `AESGCM(k_enc).decrypt(...)`.
  * Si un solo bit fue modificado, deja propagar `cryptography.exceptions.InvalidTag`.
* `tamper_single_bit(stego_path, tampered_path, k_prng)`: Invierte exactamente 1 bit (`^= 1`) en una coordenada activa del criptograma dentro de la imagen estego y la guarda en `tampered_path` para demostrar detección de manipulación.
* `compute_metrics(cover_arr, stego_arr) -> dict`: Calcula `MSE`, `PSNR` (en dB) y `SSIM`.

### 3.3 `gui_app.py`
Aplicación gráfica en `tkinter` (tema oscuro `#0F172A`, limpia y lista para proyectar en clase) con:
* Inicialización automática de llaves de sesión X25519 y generación/carga de `assets/portadora_buap.png`.
* **4 botones principales:**
  1. `1. Cargar Imagen Cover` (permite elegir cualquier `.png` o `.bmp`).
  2. `2. Cifrar e Incrustar ZKP` (ejecuta `encrypt_and_embed`, muestra ambas imágenes lado a lado en la GUI e imprime en bitácora el tamaño del payload, PSNR, SSIM, MSE y latencia en ms).
  3. `3. Extraer y Verificar Acceso` (ejecuta `extract_and_decrypt`, imprime el JSON ZKP recuperado y confirma `ACCESO CONCEDIDO`).
  4. `4. Simular Ataque (1-Bit Flip)` (ejecuta `tamper_single_bit` e intenta extraer, capturando `InvalidTag` para mostrar en bitácora `DEFENSA EXITOSA: AES-256-GCM detectó manipulación. ¡ACCESO DENEGADO!`).

### 3.4 `tests/test_stego_zkp.py`
Suite con `pytest` que valide:
1. Ciclo completo `encrypt_and_embed` $\rightarrow$ `extract_and_decrypt` con coincidencia exacta del diccionario ZKP.
2. Calidad perceptual: `psnr_db > 50.0` y `ssim > 0.999`.
3. Integridad AEAD: `tamper_single_bit` seguido de `extract_and_decrypt` lanza `InvalidTag`.
4. Autenticación de llaves: extracción con una llave derivada incorrecta falla.

---

## 4. Secuencia de Comandos a Ejecutar por el Agente

Ejecuta los siguientes pasos en orden y reporta los resultados finales:

1. **Crear estructura de carpetas y archivos** dentro de `proyecto_final_criptografia/`.
2. **Verificar entorno Python e instalar dependencias** (preferentemente en un entorno virtual local `proyecto_final_criptografia/.venv` para no alterar dependencias globales del sistema):
   ```bash
   cd "/home/daniel/Escritorio/Tesis Codigo/Tesis-Maestria/proyecto_final_criptografia"
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. **Ejecutar los tests automatizados** y confirmar que pasan al 100%:
   ```bash
   pytest tests/ -v
   ```
4. **Ejecutar una prueba headless** del motor para generar imágenes de muestra en `output/stego_zkp_result.png` y registrar los valores reales de `PSNR`, `SSIM`, `MSE` y tiempos de ejecución.
5. **Compilar el binario ejecutable autocontenido** con PyInstaller:
   ```bash
   pyinstaller --onefile --windowed --name StegoZKP_Access gui_app.py
   ```
6. **Empaquetar el entregable** en un archivo `.zip` limpio (`proyecto_final_criptografia/StegoZKP_Access_Entrega.zip`) que incluya `core/`, `gui_app.py`, `tests/`, `requirements.txt`, `assets/` y el ejecutable generado en `dist/`.

---

## 5. Criterios de Finalización

Al terminar, muestra un resumen breve con:
* Confirmación de que ningún archivo fuera de `proyecto_final_criptografia/` fue tocado.
* Resultados de `pytest` y métricas obtenidas (`PSNR`, `SSIM`, `MSE`).
* Ruta exacta del ejecutable compilado (`dist/StegoZKP_Access`) y del `.zip` listo para entregar.