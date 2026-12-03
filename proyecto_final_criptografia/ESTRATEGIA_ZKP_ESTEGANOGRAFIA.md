# Estrategia del Proyecto Final de Criptografía
## Módulo `Stego-ZKP Access`: Triple Blindaje (AnonCreds ZKP + X25519/HKDF + AES-256-GCM + PRNG-LSB)

> **Materia:** Criptografía (BUAP - FCC)
> **Fecha de Entrega / Presentación:** 3 de diciembre de 2026
> **Alumno:** Daniel
> **Requisito:** Proyecto que combine Criptografía Moderna + Esteganografía

---

## 1. Visión Estratégica

En lugar de construir un ejemplo artificial desconectado de la tesis, el módulo **`Stego-ZKP Access`** implementa una capa experimental de **defensa en profundidad** alineada con la arquitectura SSI-IoT de control de acceso físico BUAP, pero empaquetada como una aplicación **100% standalone** (sin depender de contenedores Docker ni alterar `emisor`, `verificador_borde`, `von-network` o `mosquitto`).

### ¿Qué demuestra ante la profesora?
1. **Capa de Privacidad (ZKP):** Un *Proof Presentation* verificado de Hyperledger Indy / AnonCreds demuestra que `nivel_acceso >= 3` y `estado == "Activo"` sin revelar matrícula, nombre ni DID del alumno (`hidden_attrs_disclosed: false`).
2. **Capa de Confidencialidad e Integridad (AEAD):** El payload ZKP se comprime con `zlib` y se cifra con **AES-256-GCM** usando llaves efímeras derivadas por **ECDH X25519 + HKDF-SHA256** (separación de llaves `K_enc` y `K_prng`).
3. **Capa de Ocultamiento (Esteganografía PRNG-LSB):** El criptograma se dispersa en posiciones pseudoaleatorias únicas (permutación determinista sembrada con `SHA256(K_prng)[:8]`) sobre el bit menos significativo (LSB) de los canales RGB de una imagen PNG institucional (`800×600`).

---

## 2. Arquitectura del Módulo Implementado

```mermaid
flowchart LR
    ZKP["Proof Presentation ZKP<br/>(AnonCreds JSON)"] --> ZLIB["Compresión zlib<br/>(nivel 9)"]
    ECDH["ECDH X25519<br/>+ HKDF-SHA256"] -->|"K_enc (32B)"| AES["AES-256-GCM<br/>Nonce 96b + Tag 128b"]
    ECDH -->|"K_prng (32B)"| PRNG["Permutación PRNG<br/>SHA256(K_prng)[:8]"]
    ZLIB --> AES
    AES -->|"SZKP || Nonce || Len || CT+Tag"| PRNG
    COVER["Portadora PNG<br/>800x600 RGB"] --> PRNG
    PRNG -->|"Incrustación LSB"| STEGO["Imagen Estego PNG<br/>PSNR ~78 dB | SSIM ~0.999999"]
```

> [!IMPORTANT]
> **Cero impacto en la tesis:** Todo el código, pruebas, assets y ejecutable viven aislados en `/home/daniel/Escritorio/Tesis Codigo/codigo/proyecto_final_criptografia/`.

---

## 3. Conceptos Criptográficos y Esteganográficos Cubiertos

| Concepto | Implementación Exacta | Propiedad Demostrada |
| :--- | :--- | :--- |
| **Zero-Knowledge Proof (ZKP)** | Estructura AnonCreds (`anoncreds-zkp-v1`, predicado `nivel_acceso >= 3`) | Completitud, solidez y conocimiento cero (privacidad del alumno) |
| **Intercambio de Llaves** | ECDH sobre curva elíptica **X25519** | Secreto compartido efímero con Forward Secrecy |
| **Derivación de Llaves (KDF)** | **HKDF-SHA256** (`salt=b"BUAP-FCC-CRIPTO-2026"`, `info=b"stego-zkp-session"`, 64B) | Separación criptográfica de `K_enc` (32B) y `K_prng` (32B) |
| **Cifrado Autenticado (AEAD)** | **AES-256-GCM** con Nonce CSPRNG de 96 bits (`os.urandom(12)`) y AAD `b"SZKP"` | Confidencialidad + Autenticidad + Detección de 1-bit flip (`InvalidTag`) |
| **Esteganografía Adaptativa** | **PRNG-LSB** (`np.random.default_rng(seed)` sin reemplazo) sobre PNG RGB | Imperceptibilidad visual (`PSNR > 50 dB`, `SSIM > 0.999`) y resistencia a lectura secuencial |

---

## 4. Estructura de Archivos del Módulo

```text
proyecto_final_criptografia/
├── README.md
├── ESTRATEGIA_ZKP_ESTEGANOGRAFIA.md
├── WALKTHROUGH_CRIPTOGRAFIA.md
├── instrucciones_de_ejecuci_n_para_antigravity_m_dulo_stego_zkp_access.md
├── requirements.txt
├── gui_app.py                       # Interfaz gráfica Tkinter (tema oscuro #0F172A)
├── core/
│   ├── __init__.py
│   └── stego_zkp_engine.py          # Motor completo X25519 + HKDF + AES-GCM + PRNG-LSB
├── tests/
│   └── test_stego_zkp.py            # Suite pytest (4/4 pruebas pasando)
├── assets/
│   └── portadora_buap.png           # Portadora institucional RGB 800x600
├── output/
│   ├── stego_zkp_result.png         # Imagen estego generada
│   └── stego_zkp_tampered.png       # Imagen alterada (prueba de ataque 1-bit flip)
├── dist/
│   └── StegoZKP_Access              # Binario autocontenido (PyInstaller)
└── StegoZKP_Access_Entrega.zip      # Entregable comprimido
```

---

## 5. Métricas Reales Obtenidas

En las pruebas ejecutadas sobre la portadora `800×600` RGB (`180,000` bytes de capacidad):
* **Tamaño del paquete cifrado:** `365` bytes (`0.2028%` de capacidad)
* **PSNR:** `78.04 dB` (muy por encima del umbral imperceptible de `50.0 dB`)
* **SSIM:** `0.999999` (similitud estructural casi perfecta)
* **MSE:** `0.001022` (error cuadrático medio despreciable)
* **Latencia:** `~35 ms` incrustación / `~16 ms` extracción y verificación
* **Suite `pytest`:** `4/4 passed`

---

## 6. Guión de Presentación en Clase (5–8 minutos)

1. **Acto 1 — El Problema:** Mostrar que en un sistema de acceso físico, interceptar la orden de apertura en texto plano expone el canal de control.
2. **Acto 2 — Inicialización de Sesión (`StegoZKP_Access`):** Abrir `./dist/StegoZKP_Access` (o `python gui_app.py`) y mostrar en la bitácora la generación automática de llaves efímeras **X25519** y derivación de `K_enc` y `K_prng` vía **HKDF-SHA256**.
3. **Acto 3 — Cifrado e Incrustación (Botón 2):** Presionar **`2. Cifrar e Incrustar ZKP`**. Mostrar la portadora y la estego lado a lado (*visualmente indistinguibles*, `PSNR ~78 dB`, `SSIM 0.999999`).
4. **Acto 4 — Extracción y Verificación (Botón 3):** Presionar **`3. Extraer y Verificar Acceso`**. Mostrar el JSON ZKP recuperado (`nivel_acceso >= 3`, `hidden_attrs_disclosed: false`) y el veredicto **`ACCESO CONCEDIDO`**.
5. **Acto 5 — Ataque de Integridad (Botón 4):** Presionar **`4. Simular Ataque (1-Bit Flip)`**. Explicar cómo alterar un solo bit del criptograma invalida la etiqueta de autenticación GCM (`InvalidTag`), disparando **`DEFENSA EXITOSA: AES-256-GCM detectó manipulación. ¡ACCESO DENEGADO!`**.

---

> **Próximo paso:** Consulta [WALKTHROUGH_CRIPTOGRAFIA.md](file:///home/daniel/Escritorio/Tesis%20Codigo/codigo/proyecto_final_criptografia/WALKTHROUGH_CRIPTOGRAFIA.md) para ver los comandos exactos de verificación, pruebas y compilación.
