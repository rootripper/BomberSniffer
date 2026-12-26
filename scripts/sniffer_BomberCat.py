import argparse
import i18n
import json
import os
import sys
import time
from datetime import datetime

try:
    import paho.mqtt.client as mqtt
except ImportError:
    sys.exit("Falta paho-mqtt: pip install paho-mqtt (ver scripts/requirements.txt)")

try:
    import emv_decoder as emv
except ImportError:
    sys.exit("No se encuentra emv_decoder.py (debe estar en el mismo directorio)")

CLIENT_ID = f"BomberCatSniffer-{os.getpid()}"

SESSION_TIMEOUT = 12.0

class Palette:
    def __init__(self, enabled: bool):
        self.enabled = enabled

    def _w(self, code: str, s: str) -> str:
        return f"\033[{code}m{s}\033[0m" if self.enabled else s

    def ts(self, s):     return self._w("36", s)
    def cmd(self, s):    return self._w("1;33", s)
    def resp(self, s):   return self._w("32", s)
    def ctrl(self, s):   return self._w("35", s)
    def ok(self, s):     return self._w("32", s)
    def warn(self, s):   return self._w("1;31", s)
    def pan(self, s):    return self._w("1;35", s)
    def head(self, s):   return self._w("1", s)
    def dim(self, s):    return self._w("2", s)
    def sum_(self, s):   return self._w("36", s)
    def coord(self, s):  return self._w("96", s)
    def narr(self, s):   return self._w("1;97", s)
    def tree(self, s):   return s
    def data(self, s):   return self._w("37", s)

def hexdump(payload: bytes, indent: str = "  ") -> list:
    lines = []
    for i in range(0, len(payload), 16):
        chunk = payload[i:i + 16]
        hx = " ".join(f"{b:02X}" for b in chunk)
        lines.append(f"{indent}{hx}")
    return lines or [f"{indent}(vacío)"]

def now_str(ts: float = None) -> str:
    t = datetime.now() if ts is None else datetime.fromtimestamp(ts)
    return t.strftime("%H:%M:%S.") + f"{t.microsecond // 1000:03d}"

class Coordinator:
    """Gestiona el emparejamiento client/host vía topics queue/hosts/status."""

    def __init__(self, mqtt_client, ui):
        self.client = mqtt_client
        self.ui = ui
        self.shosts = ['#'] * 84

    def start(self):
        self.publish_hosts()

    def publish_hosts(self):
        self.client.publish("hosts", "".join(self.shosts))

    def host_for_client(self, client: str):
        """Devuelve el número de host (str) asignado a un client, o None."""
        for i in range(42):
            if self.shosts[2 * i] == client[0] and self.shosts[2 * i + 1] == client[1]:
                return f"{i:02d}"
        return None

    def client_for_host(self, host: str):
        """Devuelve el número de client (str) asignado a un host, o None."""
        try:
            i = int(host)
        except ValueError:
            return None
        if 0 <= i <= 41 and self.shosts[2 * i + 1] != '#':
            return self.shosts[2 * i] + self.shosts[2 * i + 1]
        return None

    def on_queue_message(self, command: str):
        command = command.strip()
        if not command:
            return
        op = command[0]
        if op not in "chu":
            return
        print(self.ui.dim(i18n.t("coord_queue", cmd=command)))

        if op == 'u':
            self.publish_hosts()
            return

        if op == 'c':
            if len(command) < 6:
                return
            if command[4] == '#' and command[5] == '#':

                self.publish_hosts()
                return

            for i in range(0, len(self.shosts), 2):
                if self.shosts[i] == command[1] and self.shosts[i + 1] == command[2]:
                    self.shosts[i] = self.shosts[i + 1] = '#'
            idx = (ord(command[4]) - 48) * 10 + (ord(command[5]) - 48)
            if idx > 41:
                return
            if self.shosts[2 * idx + 1] == '#':
                self.shosts[2 * idx] = command[1]
                self.shosts[2 * idx + 1] = command[2]
                print(self.ui.coord(i18n.t("coord_client_up", client=command[1:3], host=command[4:6])))
                self.publish_hosts()
            else:
                print(self.ui.coord(i18n.t("coord_host_busy", host=command[4:6])))
                self.client.publish("status", 'h' + command[4] + command[5] + '-')
            return

        if op == 'h':
            if len(command) >= 3 and command[1].isdigit() and command[2].isdigit():
                idx = (ord(command[1]) - 48) * 10 + (ord(command[2]) - 48)
                if 0 <= idx <= 41:
                    self.shosts[2 * idx] = self.shosts[2 * idx + 1] = '#'
                    print(self.ui.coord(i18n.t("coord_host_free", host=command[1:3])))
            self.publish_hosts()

class Sniffer:
    def __init__(self, ui, mask=False, show_raw=True, log_file=None, timeout=SESSION_TIMEOUT,
                 narr_enabled=True):
        self.ui = ui
        self.mask = mask
        self.show_raw = show_raw
        self.timeout = timeout
        self.narr_enabled = narr_enabled
        self.sessions = {}
        self.coordinator = None
        self.log_file = open(log_file, "a", buffering=1) if log_file else None

    def session_key(self, topic: str) -> str:
        num = topic[-2:]
        if topic.startswith("RelayHost"):
            return "h" + num

        if self.coordinator is not None:
            host = self.coordinator.host_for_client(num)
            if host is not None:
                return "h" + host
        return "c" + num

    def get_session(self, key: str, ts: float):
        entry = self.sessions.get(key)
        if entry is None:

            if key.startswith("h") and self.coordinator is not None:
                client = self.coordinator.client_for_host(key[1:])
                prov = "c" + client if client else None
                if prov and prov in self.sessions:
                    entry = self.sessions.pop(prov)
                    self.sessions[key] = entry
                    print(self.ui.coord(i18n.t("coord_session_moved", client=client, host=key[1:])))
        if entry is None:
            entry = {"sess": emv.EmvSession(mask=self.mask), "last": 0.0}
            self.sessions[key] = entry
        sess = entry["sess"]
        if entry["last"] and (ts - entry["last"]) > self.timeout and sess.has_data():
            self._print_block(i18n.t("short_session", s=key), "ctrl", None, ts, sess.summary())
            sess.reset()
        return entry

    def _log(self, ts, topic, direction, payload):
        if self.log_file:
            rec = {"ts": now_str(ts), "topic": topic, "dir": direction,
                   "hex": payload.hex().upper()}
            self.log_file.write(json.dumps(rec) + "\n")

    def process(self, topic: str, payload: bytes, ts: float = None):
        ts = time.time() if ts is None else ts
        key = self.session_key(topic)
        direction = "cmd" if topic.startswith("RelayClient") else "resp"
        self._log(ts, topic, direction, payload)

        if payload == b'N':
            entry = self.get_session(key, ts)
            lines = [("narr", i18n.t("ctrl_no_card_narr")),
                     ("warn", i18n.t("ctrl_no_card"))]
            if entry["sess"].has_data():
                lines += entry["sess"].summary()
                entry["sess"].reset()
            self._print_block(topic, "ctrl", payload, ts, lines)
            entry["last"] = ts
            return

        if payload == b'M':
            lines = [("narr", i18n.t("ctrl_mag_mode_narr")),
                     ("ctrl", i18n.t("ctrl_mag_mode"))]
            self._print_block(topic, "ctrl", payload, ts, lines)
            return

        if direction == "resp" and payload[:1] in (b'%', b';'):
            tracks = emv.parse_tracks_ascii(payload)
            lines = [("narr", i18n.t("ctrl_tracks_narr")),
                     ("ctrl", i18n.t("ctrl_tracks"))]
            if tracks:
                t2 = tracks.get("track2")
                if t2 and t2.get("pan"):
                    brand = emv.brand_from_pan(t2["pan"])
                    shown = emv.format_pan(t2["pan"], self.mask)
                    exp = ""
                    if t2.get("expiry"):
                        exp = f"  exp={t2['expiry'][2:4]}/20{t2['expiry'][0:2]}"
                    lines.append(("pan", f"  * Track2 PAN: {shown}" + (f" ({brand})" if brand else "") + exp))
                t1 = tracks.get("track1")
                if t1 and t1.get("pan"):
                    lines.append(("pan", f"  * Track1 PAN: {emv.format_pan(t1['pan'], self.mask)}"
                                         + (f"  titular={t1['name']}" if t1.get('name') else "")))
            else:
                lines.append(("data", i18n.t("ctrl_tracks_parse_fail")))
            self._print_block(topic, "ctrl", payload, ts, lines)
            return

        if len(payload) < 4:
            self._print_block(topic, "ctrl", payload, ts,
                              [("warn", i18n.t("ctrl_short", n=len(payload), hexs=emv.hexs(payload)))])
            return

        entry = self.get_session(key, ts)
        events = entry["sess"].feed(direction, payload)
        self._print_block(topic, direction, payload, ts, events)
        entry["last"] = ts

    def _print_block(self, topic, direction, payload, ts, events):
        ui = self.ui
        if direction == "cmd":
            head = f"[{now_str(ts)}] {i18n.t("dir_cmd")} | {topic}"
            print(ui.cmd(head))
        elif direction == "resp":
            head = f"[{now_str(ts)}] {i18n.t("dir_resp")} | {topic}"
            print(ui.resp(head))
        else:
            head = f"[{now_str(ts)}] {i18n.t("dir_ctrl")}          | {topic}"
            print(ui.ctrl(head))

        narr = [t for k, t in events if k == "narr"]
        rest = [(k, t) for k, t in events if k != "narr"]
        if self.narr_enabled:
            for text in narr:
                color = ui.pan if text.lstrip().startswith("!") else ui.narr
                print("  " + color(text))

        if payload is not None and self.show_raw and direction in ("cmd", "resp"):
            for line in hexdump(payload):
                print(ui.dim(line))

        first = True
        for kind, text in rest:
            if first and kind == "cmd":
                print(ui.head("  └ " + text))
            elif first and kind in ("ok", "warn"):
                print("  └ " + self._color(kind, text))
            elif first:
                print("  └ " + self._color(kind, text))
            else:
                print(self._color(kind, text))
            first = False
        print()

    def _color(self, kind, text):
        return getattr(self.ui, "sum_" if kind == "sum" else kind, self.ui.data)(text)

    def close_all(self):
        printed = False
        for key, entry in self.sessions.items():
            if entry["sess"].has_data():
                if not printed:
                    print(self.ui.head("\n- Cierre de sesiones -"))
                    printed = True
                self._print_block(i18n.t("close_session", s=key), "ctrl", None, time.time(), entry["sess"].summary())
        if self.log_file:
            self.log_file.close()

def replay(ui, sniffer, path, delay):
    try:
        with open(path) as f:
            records = [json.loads(l) for l in f if l.strip()]
    except OSError as e:
        sys.exit(f"No se pudo leer {path}: {e}")

    clients, hosts = [], []
    for rec in records:
        t = rec.get("topic", "")
        if t.startswith("RelayClient") and t[-2:] not in clients:
            clients.append(t[-2:])
        elif t.startswith("RelayHost") and t[-2:] not in hosts:
            hosts.append(t[-2:])
    mapping = {c: hosts[i] if i < len(hosts) else "00"
               for i, c in enumerate(clients)}

    class _ReplayCoord:
        def host_for_client(self, c):
            return mapping.get(c)

        def client_for_host(self, h):
            for c, hh in mapping.items():
                if hh == h:
                    return c
            return None

    sniffer.coordinator = _ReplayCoord()
    print(ui.coord(i18n.t("replay_hello", n=len(records), path=path)))
    for rec in records:
        topic = rec["topic"]
        payload = bytes.fromhex(rec["hex"])
        ts = time.time()
        try:
            ts = datetime.strptime(rec["ts"], "%H:%M:%S.%f").replace(
                year=datetime.now().year, month=datetime.now().month,
                day=datetime.now().day).timestamp()
        except Exception:
            pass
        if rec.get("dir") in ("cmd", "resp", "ctrl"):
            sniffer.process(topic, payload, ts)
        if delay:
            time.sleep(delay)

def main():
    try:

        sys.stdout.reconfigure(line_buffering=True)
    except Exception:
        pass
    import signal

    def _sigterm(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, _sigterm)

    ap = argparse.ArgumentParser(
        description="Sniffer/puente EMV en tiempo real para BomberCat (cliente/host relay)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__)
    ap.add_argument("--lang", choices=["es", "en"], default=os.environ.get("BOMBERCAT_LANG", "es"),
                    help="idioma de la salida / UI language (default: es)")
    ap.add_argument("--broker", default="localhost", help="broker MQTT (default: localhost)")
    ap.add_argument("--port", type=int, default=1883, help="puerto MQTT (default: 1883)")
    ap.add_argument("--host", type=int, default=None,
                    help="observar solo el host N (0-41). Por defecto se observan todos")
    ap.add_argument("--mask", action="store_true", help="enmascarar el PAN (xxxx••••xxxx)")
    ap.add_argument("--no-raw", action="store_true", help="ocultar el volcado hexadecimal crudo")
    ap.add_argument("--no-narr", action="store_true", help="desactivar la narrativa en español llano")
    ap.add_argument("--no-color", action="store_true", help="salida sin colores ANSI")
    ap.add_argument("--log", metavar="ARCHIVO", help="guardar la captura en JSONL")
    ap.add_argument("--replay", metavar="ARCHIVO", help="reproducir una captura JSONL en vez de conectarse")
    ap.add_argument("--replay-delay", type=float, default=0.0,
                    help="segundos entre mensajes en modo replay (p.ej. 0.4 para ensayar la demo)")
    ap.add_argument("--timeout", type=float, default=SESSION_TIMEOUT,
                    help="segundos de silencio para cerrar una sesión (default: 12)")
    args = ap.parse_args()
    i18n.set_lang(args.lang)

    ui = Palette(enabled=not args.no_color)
    sniffer = Sniffer(ui, mask=args.mask, show_raw=not args.no_raw,
                      log_file=None if args.replay else args.log,
                      timeout=args.timeout, narr_enabled=not args.no_narr)

    print(ui.head(i18n.t("banner1")))
    print(ui.head(i18n.t("banner2")))
    print(ui.head(i18n.t("banner3")))
    print(ui.dim(i18n.t("startup", broker=args.broker, port=args.port, mask=args.mask) + "\n"))

    if args.replay:
        try:
            replay(ui, sniffer, args.replay, args.replay_delay)
        except KeyboardInterrupt:
            pass
        sniffer.close_all()
        return

    try:
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1, client_id=CLIENT_ID)
    except AttributeError:
        client = mqtt.Client(client_id=CLIENT_ID)

    coordinator = Coordinator(client, ui)
    sniffer.coordinator = coordinator

    def on_connect(client, userdata, flags, rc):
        if rc != 0:
            print(ui.warn(i18n.t("conn_err", rc=rc)))
            return
        print(ui.ok(i18n.t("connected", broker=args.broker, port=args.port) + "\n"))

        client.subscribe("#", 0)
        coordinator.start()

    def on_message(client, userdata, msg):
        if msg.topic == "queue":
            coordinator.on_queue_message(msg.payload.decode("utf-8", "replace"))
        elif msg.topic.startswith("RelayClient") or msg.topic.startswith("RelayHost"):
            if args.host is not None and msg.topic[-2:] != f"{args.host:02d}":
                return
            sniffer.process(msg.topic, bytes(msg.payload))

    def on_disconnect(client, userdata, rc):
        if rc != 0:
            print(ui.warn(i18n.t("disc_err")))

    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect

    try:
        client.connect(args.broker, args.port, 60)
    except Exception as e:
        sys.exit(ui.warn(i18n.t("broker_conn_fail", broker=args.broker, port=args.port, e=e) + "\n"
                         + i18n.t("broker_hint")))

    client.loop_start()
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        print(ui.dim("\n" + i18n.t("exiting")))
    finally:
        sniffer.close_all()
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()
