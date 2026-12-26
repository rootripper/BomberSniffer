# BomberCat EMV Sniffer

**Sniffer NFC/EMV en tiempo real para BomberCat con capa narrativa en lenguaje simple y decodificación técnica completa.**
**Construido en base a [Electronic Cats' BomberCat](https://github.com/ElectronicCats/BomberCat)**.

Construido para investigación de seguridad NFC y demos en vivo: reemplaza al coordinador original (misma lógica de emparejamiento, compatible con el firmware de fábrica) y se monta como suscriptor pasivo sobre el tráfico MQTT `RelayClient##` / `RelayHost##`, decodificando cada byte entre el lector y la tarjeta.

>  **Solo para investigación de seguridad autorizada y fines educativos.**. Usa tus propias tarjetas y tu propio lector.

## Cómo se ve

Cada mensaje se muestra en **dos capas a la vez**:

- **Capa narrativa:** una frase por mensaje que cuenta qué está pasando (el lector saluda a la tarjeta, la tarjeta firma la operación (ARQC)), con alertas explícitas cuando datos sensibles viajan en claro.
- **Capa técnica:** volcado hexadecimal, APDUs ISO 7816-4, parser BER-TLV recursivo, ~80 objetos EMV (PDOL/CDOL, AIP/AFL, IAD, CTQ, FFI…), PAN validado con Luhn y resúmenes de sesión.
  
## Inicio rápido

**1. Broker** (en el PC al que se conectan las placas):

```bash
sudo apt-get install -y mosquitto
echo -e "listener 1883 0.0.0.0\nallow_anonymous true" | sudo tee /etc/mosquitto/conf.d/local.conf
sudo systemctl restart mosquitto
```

Recomendado darle al PC una **IP fija** en la LAN (el firmware guarda la IP del broker en flash).

**2. Firmware** — flashea `firmware/host_Relay_NFC_visaworks/` (lado tarjeta) y
`firmware/client_Relay_NFC_visaworks/` (lado lector, emulación de tarjeta) con el Arduino IDE
(placa: *Electronic Cats BomberCat*). Después configura por el Monitor Serie (9600 baud) — **ojo: el separador es `/`, no espacio**:

host_Relay_NFC_visaworks:
```
setup_wifi/YOUR_SSID/YOUR_PASSWORD
setup_mqtt/YOUR_BROKER_IP
set_n/04        
```
client_Relay_NFC_visaworks:
```
setup_wifi/YOUR_SSID/YOUR_PASSWORD
setup_mqtt/YOUR_BROKER_IP   
```

**3. Sniffer**:

```bash
cd scripts
pip install -r requirements.txt
python sniffer_BomberCat.py --broker TU_IP_BROKER --log captura.jsonl
```

## Coreografía del demo (el orden importa)

1. Enciende la **host** (lado tarjeta) y luego la **client**, espera ~15 s cada una a sus banners.
2. Ambas deben anunciar en el sniffer (`[COORD] ← queue: h04c##` / `c00h##`).
3. Coloca la tarjeta **centrada y quieta** sobre la antena de la host.
4. `set_h/04` en client_Relay_NFC_visaworks → `OK` (arranca una **ventana de 60 s**).
5. Inmediatamente: apoya la client firme contra el lector, ~15 s, sin moverla.
6. Mira el flujo: `SELECT PPSE → SELECT AID → GPO → PAN + ARQC`, y el resumen final.

Si falla: espera 5–10 s, recoloca la tarjeta y repite el `set_h/04`. Tras dos fallos seguidos,
reinicia **ambas** placas. 

## Flags

| Flag | Efecto |
|---|---|
| `--lang es\|en` | idioma de la interfaz (por defecto `es`) |
| `--broker IP` | broker MQTT (default: localhost) |
| `--log FILE` | captura JSONL para replay/post-análisis |
| `--mask` | enmascara el PAN (para proyectar) |
| `--no-narr` | solo capa técnica |
| `--no-raw` | oculta el hex crudo |
| `--replay FILE --replay-delay S` | ensaya una captura sin hardware |

## DEMO:

<img width="937" height="899" alt="2026-12-26 12) jpeg" src="https://github.com/user-attachments/assets/d58fa5c7-8062-45d1-a394-d34ad1a87238" />
<img width="931" height="939" alt="2026-12-26 12_" src="https://github.com/user-attachments/assets/55ca9e9e-3910-4cd0-b975-b1ac0d90a3f7" />
<img width="885" height="574" alt="2026-1 jpeg" src="https://github.com/user-attachments/assets/812a8358-f853-4535-a88c-18c8e84b5636" />


## Estructura del repo

```
firmware/host_Relay_NFC_visaworks/    firmware lado tarjeta (probado con Visa)
firmware/client_Relay_NFC_visaworks/  firmware lado lector (emulación)
scripts/sniffer_BomberCat.py          sniffer + reemplazo del coordinador
scripts/emv_decoder.py                motor APDU/TLV/EMV + narrativa
scripts/i18n.py                       tablas de cadenas es/en
docs/WRITEUP.md                       guía de reproducción paso a paso (ES)
```

## Créditos y legal

- Firmware de relay y hardware: [Electronic Cats](https://electroniccats.com/) / [github.com/ElectronicCats/BomberCat](https://github.com/ElectronicCats/BomberCat)  sobre cuyo trabajo se construye esta herramienta.
- https://medium.com/@rootripper/a-practical-guide-with-bombercat-nfc-relay-traffic-analysis-3e916eae3c8e
