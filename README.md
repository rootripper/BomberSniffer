# BomberCat EMV Sniffer

**Real-time NFC/EMV sniffer for the BomberCat with a plain-language narrative layer and full technical decoding.**

**Built on [Electronic Cats' BomberCat](https://github.com/ElectronicCats/BomberCat)** the firmware and hardware this tool works with are theirs.

Built for NFC security research and live demos: it replaces the original coordinator (same pairing logic, wire-compatible with the stock firmware) and decoding every byte between the reader and the card while the.

> **For authorized security research and education only.** Use your own cards and your own reader.

## What it looks like

Every message is rendered in **two layers at once**:

- **Plain-language layer**: one sentence per message anyone can follow (the reader greets the card, the card signs the transaction (ARQC)), with explicit alerts when sensitive data travels in the clear.
- **Technical layer**: hex dump, ISO 7816-4 APDU decode, recursive BER-TLV parsing, ~80 EMV data objects (PDOL/CDOL, AIP/AFL, IAD, CTQ, FFI…), Luhn-validated PAN, session summaries.

## Quickstart

**1. Broker** (on the PC the BomberCats connect to):

```bash
sudo apt-get install -y mosquitto
echo -e "listener 1883 0.0.0.0\nallow_anonymous true" | sudo tee /etc/mosquitto/conf.d/local.conf
sudo systemctl restart mosquitto
```

Redomendation: Give the PC a **fixed LAN IP** (the firmware stores the broker IP in flash).

**2. Firmware** flash `firmware/host_Relay_NFC_visaworks/` (card side) and
`firmware/client_Relay_NFC_visaworks/` (reader side, card emulation) with the Arduino IDE
(board: *Electronic Cats BomberCat*). Then configure over serial (9600 baud) **note the `/` separator, not space**:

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
python sniffer_BomberCat.py --broker YOUR_BROKER_IP --log capture.jsonl
```


## Demo choreography (order matters)

1. Power the **host** (card side), then the **client** and wait ~15 s each for their banners.
2. Both should announce in the sniffer (`[COORD] ← queue: h04c##` / `c00h##`).
3. Place the card **centered and still** on the host antenna.
4. `set_h/04` on client_Relay_NFC_visaworks → `OK` (a **60 s** window starts).
5. Immediately tap: hold the client firmly on the reader, ~15 s, don't move.
6. Watch the flow: `SELECT PPSE → SELECT AID → GPO → PAN + ARQC`, then the summary.

If it fails: wait 5–10 s, re-seat the card, redo `set_h/04`. After two consecutive failures,
power-cycle **both** boards (the PN7150 can wedge).

## Flags

| Flag | Effect |
|---|---|
| `--lang es\|en` | UI language (default `es`) |
| `--broker IP` | MQTT broker (default localhost) |
| `--log FILE` | JSONL capture for replay/post-analysis |
| `--mask` | mask the PAN (for projecting) |
| `--no-narr` | technical layer only |
| `--no-raw` | hide the hex dump |
| `--replay FILE --replay-delay S` | rehearse a capture without hardware |

## DEMO:

<img width="937" height="899" alt="2026-12-26 12) jpeg" src="https://github.com/user-attachments/assets/d58fa5c7-8062-45d1-a394-d34ad1a87238" />
<img width="931" height="939" alt="2026-12-26 12_" src="https://github.com/user-attachments/assets/55ca9e9e-3910-4cd0-b975-b1ac0d90a3f7" />
<img width="885" height="574" alt="2026-1 jpeg" src="https://github.com/user-attachments/assets/812a8358-f853-4535-a88c-18c8e84b5636" />



## Repo layout

```
firmware/host_Relay_NFC_visaworks/    card-side relay firmware (Visa-tested)
firmware/client_Relay_NFC_visaworks/  reader-side (card emulation)
scripts/sniffer_BomberCat.py          sniffer + coordinator replacement
scripts/emv_decoder.py                APDU/TLV/EMV engine + narrative
scripts/i18n.py                       es/en string tables
docs/WRITEUP.md                       full step-by-step reproduction guide (ES)
```

## Credits & legal

- Relay firmware and hardware: [Electronic Cats](https://electroniccats.com/) — original examples and coordinator this work builds on.
- https://medium.com/@rootripper/a-practical-guide-with-bombercat-nfc-relay-traffic-analysis-3e916eae3c8e
