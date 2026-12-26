from dataclasses import dataclass

import i18n

def hexs(data: bytes) -> str:
    return " ".join(f"{b:02X}" for b in data)

def bcd_to_str(data: bytes) -> str:
    return "".join(f"{b >> 4:X}{b & 0xF:X}" for b in data)

def mask_pan(pan: str) -> str:
    if len(pan) > 10:
        return pan[:6] + "•" * (len(pan) - 10) + pan[-4:]
    return pan

def format_pan(pan: str, mask: bool) -> str:
    p = mask_pan(pan) if mask else pan
    return " ".join(p[i:i + 4] for i in range(0, len(p), 4))

def luhn_ok(pan: str) -> bool:
    digits = [int(c) for c in pan if c.isdigit()]
    if len(digits) < 2:
        return False
    total = 0
    parity = len(digits) % 2
    for i, d in enumerate(digits):
        if i % 2 == parity:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0

def brand_from_pan(pan: str):
    if not pan or not pan.isdigit():
        return None
    p4 = int(pan[:4]) if len(pan) >= 4 else 0
    p2 = int(pan[:2]) if len(pan) >= 2 else 0
    p1 = int(pan[0])
    if p1 == 4:
        return "Visa"
    if 51 <= p2 <= 55 or 2221 <= p4 <= 2720:
        return "Mastercard"
    if p2 in (34, 37):
        return "American Express"
    if p2 == 65:
        return "Discover"
    if p2 == 62:
        return "UnionPay"
    if p2 == 35:
        return "JCB"
    if p2 == 36:
        return "Diners Club"
    return None

STATUS_WORDS = {
    0x9000: "Éxito",
    0x6200: "Sin información específica",
    0x6281: "Parte de los datos retornados puede estar corrupta",
    0x6282: "Fin de fichero alcanzado antes de leer los bytes solicitados",
    0x6283: "Fichero / aplicación suspendida",
    0x6284: "FCI no formateado según ISO 7816-4",
    0x6300: "Fallo de autenticación",
    0x6400: "Fallo causado por el estado de la Máquina de Estados",
    0x6581: "Fallo de memoria",
    0x6700: "Longitud de datos incorrecta",
    0x6800: "Función no soportada (no hay información dada)",
    0x6881: "Canal lógico no soportado",
    0x6882: "Mensajería segura no soportada",
    0x6900: "No hay información adicional disponible",
    0x6981: "Tipo de comando incompatible con la estructura del fichero",
    0x6982: "Estado de seguridad no satisfecho",
    0x6983: "Método(s) de autenticación bloqueado(s)",
    0x6984: "Datos referenciados no válidos",
    0x6985: "Condiciones de uso no satisfactorias",
    0x6986: "Comando no permitido (no existe EF seleccionado)",
    0x6987: "Objeto SM esperado faltante",
    0x6988: "Objeto SM de datos incorrecto",
    0x6A00: "Datos de comando incorrectos (no hay información dada)",
    0x6A80: "Parámetros de comando incorrectos en el campo de datos",
    0x6A81: "Función no soportada",
    0x6A82: "Fichero / DF / AID no encontrado",
    0x6A83: "Registro no encontrado",
    0x6A84: "No hay suficiente espacio de memoria en el fichero",
    0x6A86: "Parámetros P1-P2 incorrectos",
    0x6A87: "Lc inconsistente con los parámetros TLV del campo de datos",
    0x6A88: "Objeto de datos referenciado no encontrado",
    0x6B00: "Parámetros incorrectos (offset fuera de rango)",
    0x6D00: "Código de instrucción (INS) no soportado o inválido",
    0x6E00: "Clase (CLA) no soportada",
    0x6F00: "Error interno/indeterminado",
}

def sw_meaning(sw: int) -> str:
    tbl = i18n.SW.get(i18n.LANG, i18n.SW["es"])
    if sw in tbl:
        return tbl[sw]
    if 0x6100 <= sw <= 0x61FF:
        return i18n.t("sw_bytes_avail", n=sw & 0xFF)
    if 0x63C0 <= sw <= 0x63CF:
        return i18n.t("sw_tries_left", n=sw & 0x0F)
    if 0x6C00 <= sw <= 0x6CFF:
        return i18n.t("sw_wrong_len", n=sw & 0xFF)
    if 0x6400 <= sw <= 0x64FF:
        return i18n.t("sw_state_machine")
    return i18n.t("sw_unknown")

PLAIN_SW = {
    0x6A82: "La tarjeta responde: «no encuentro ese dato».",
    0x6A83: "La tarjeta responde: «ese registro no existe».",
    0x6D00: "La tarjeta responde: «no entiendo ese comando».",
    0x6E00: "La tarjeta responde: «ese tipo de comando no es para mí».",
    0x6A86: "La tarjeta responde: «esos parámetros no cuadran».",
    0x6A80: "La tarjeta responde: «los datos no me sirven».",
    0x6982: "La tarjeta rechaza: faltan condiciones de seguridad (¿PIN?).",
    0x6985: "La tarjeta rechaza: el uso pedido no está permitido.",
    0x6700: "La tarjeta responde: «el tamaño del mensaje no cuadra».",
    0x6F00: "La tarjeta responde: «error interno, algo salió mal».",
}

INS_NAMES = {
    0xA4: "SELECT",
    0xA8: "GET PROCESSING OPTIONS",
    0xB2: "READ RECORD",
    0xB0: "READ BINARY",
    0xCA: "GET DATA",
    0xCB: "GET DATA (siguiente)",
    0xC0: "GET RESPONSE",
    0x20: "VERIFY",
    0x84: "GET CHALLENGE",
    0x88: "INTERNAL AUTHENTICATE",
    0x82: "EXTERNAL AUTHENTICATE",
    0xAE: "GENERATE AC",
    0x2A: "COMPUTE CRYPTOGRAPHIC CHECKSUM",
    0xDA: "PUT DATA",
    0xDC: "UPDATE RECORD",
    0xD6: "UPDATE BINARY",
    0x70: "MANAGE CHANNEL",
    0xC2: "ENVELOPE",
}

AID_NAMES = {
    "A0000000031010": "Visa Crédito/Débito",
    "A0000000032010": "Visa Electron",
    "A0000000033010": "V PAY",
    "A0000000034010": "Visa Corporate",
    "A0000000038010": "Visa Plus",
    "A0000000041010": "Mastercard",
    "A0000000043060": "Maestro",
    "A0000000046000": "Cirrus",
    "A000000025010801": "American Express",
    "A000000025010402": "American Express",
    "A000000025010403": "American Express",
    "A0000001523010": "Discover",
    "A000000333010101": "UnionPay",
    "A000000333010102": "UnionPay Electrónica de Débito",
    "A0000000651010": "JCB",
    "A0000000421010": "Cartes Bancaires (CB)",
    "A0000002771010": "Interac",
    "A0000006581010": "MIR",
    "A0000001544442": "Elo",
}

AID_PREFIXES = [
    ("A000000003", "Visa"),
    ("A000000004", "Mastercard"),
    ("A000000025", "American Express"),
    ("A000000152", "Discover"),
    ("A000000333", "UnionPay"),
    ("A000000065", "JCB"),
    ("A000000658", "MIR"),
]

PPSE_2PAY = bytes.fromhex("325041592E5359532E4444463031")
PPSE_1PAY = bytes.fromhex("315041592E5359532E4444463031")

def aid_name(aid: bytes):
    h = aid.hex().upper()
    if h in AID_NAMES:
        return AID_NAMES[h]
    for prefix, name in AID_PREFIXES:
        if h.startswith(prefix):
            return f"{name} (subtipo desconocido {h})"
    return None

CURRENCIES = {
    "978": "EUR", "840": "USD", "484": "MXN", "152": "CLP", "170": "COP",
    "32": "ARS", "604": "PEN", "858": "UYU", "986": "BRL", "68": "BOB",
    "188": "CRC", "320": "GTQ", "340": "HNL", "558": "NIO", "591": "PAB",
    "600": "PYG", "937": "VES", "860": "UZS", "826": "GBP", "392": "JPY",
    "156": "CNY", "643": "RUB", "36": "AUD", "124": "CAD", "756": "CHF",
    "752": "SEK", "578": "NOK", "208": "DKK", "356": "INR", "410": "KRW",
    "764": "THB", "458": "MYR", "702": "SGD", "344": "HKD", "554": "NZD",
    "710": "ZAR", "566": "NGN", "404": "KEN", "818": "EGP", "504": "MAD",
    "788": "TND", "784": "AED", "682": "SAR", "376": "ILS",
}

COUNTRIES = {
    "840": "Estados Unidos", "484": "México", "724": "España", "320": "Guatemala",
    "340": "Honduras", "558": "Nicaragua", "591": "Panamá", "600": "Paraguay",
    "170": "Colombia", "218": "Ecuador", "604": "Perú", "152": "Chile",
    "32": "Argentina", "76": "Brasil", "858": "Uruguay", "68": "Bolivia",
    "188": "Costa Rica", "214": "Rep. Dominicana", "862": "Venezuela",
    "392": "Japón", "156": "China", "826": "Reino Unido", "250": "Francia",
    "276": "Alemania", "380": "Italia", "756": "Suiza", "124": "Canadá",
    "36": "Australia", "643": "Rusia", "356": "India", "410": "Corea del Sur",
}

def _norm_code(code: str) -> str:
    return code.lstrip("0") or "0"

def fmt_country(code: str) -> str:
    code = _norm_code(code)
    if i18n.LANG == "en":
        name = i18n.COUNTRIES_EN.get(code)
        return f"{name} ({code})" if name else f"code {code}"
    name = COUNTRIES.get(code)
    return f"{name} ({code})" if name else f"código {code}"
def fmt_currency(code: str) -> str:
    code = _norm_code(code)
    if i18n.LANG == "en":
        name = i18n.CURRENCIES_EN.get(code)
        return f"{name} ({code})" if name else f"code {code}"
    name = CURRENCIES.get(code)
    return f"{name} ({code})" if name else f"código {code}"

@dataclass
class Tlv:
    tag: int
    raw: bytes
    value: bytes
    children: list = None

def read_tag(data: bytes, i: int):
    """Lee un identificador de tag BER a partir de i. Devuelve (tag:int, nuevo_i)."""
    if i >= len(data):
        raise ValueError("TLV: tag truncado")
    start = i
    b = data[i]
    i += 1
    if b & 0x1F == 0x1F:
        while True:
            if i >= len(data):
                raise ValueError("TLV: tag multibyte truncado")
            b2 = data[i]
            i += 1
            if not b2 & 0x80:
                break
    return int.from_bytes(data[start:i], "big"), i

def read_length(data: bytes, i: int):
    """Lee la longitud BER. Devuelve (longitud, nuevo_i)."""
    if i >= len(data):
        raise ValueError("TLV: longitud ausente")
    lb = data[i]
    i += 1
    if lb & 0x80:
        n = lb & 0x7F
        if n == 0 or n > 4 or i + n > len(data):
            raise ValueError("TLV: forma de longitud no soportada")
        length = int.from_bytes(data[i:i + n], "big")
        i += n
    else:
        length = lb
    if i + length > len(data):
        raise ValueError("TLV: valor truncado")
    return length, i

def parse_tlv(data: bytes) -> list:
    res = []
    i = 0
    n = len(data)
    while i < n:
        if data[i] in (0x00, 0xFF):
            i += 1
            continue
        start = i
        tag, i = read_tag(data, i)
        length, i = read_length(data, i)
        value = data[i:i + length]
        i += length
        constructed = bool(data[start] & 0x20)
        children = None
        if constructed:
            try:
                children = parse_tlv(value)
            except ValueError:
                children = None
        res.append(Tlv(tag=tag, raw=data[start:i], value=value, children=children))
    return res

def find_tag(tlvs, tag: int):
    """Búsqueda recursiva del primer tag."""
    for t in tlvs:
        if t.tag == tag:
            return t
        if t.children:
            r = find_tag(t.children, tag)
            if r is not None:
                return r
    return None

def iter_tags(tlvs, tag: int):
    for t in tlvs:
        if t.tag == tag:
            yield t
        if t.children:
            yield from iter_tags(t.children, tag)

TAGS = {
    0x4F: ("AID (Nombre del DF)", "aid"),
    0x50: ("Etiqueta de la aplicación", "ascii"),
    0x56: ("Track 1 (datos)", "track1eq"),
    0x57: ("Track 2 Equivalente", "track2"),
    0x5A: ("Número de cuenta (PAN)", "pan"),
    0x5F20: ("Titular de la tarjeta", "ascii"),
    0x5F24: ("Fecha de expiración", "expiry"),
    0x5F25: ("Fecha de inicio", "date"),
    0x5F28: ("País del emisor", "country"),
    0x5F2A: ("Divisa de la transacción", "currency"),
    0x5F2D: ("Idioma preferido", "ascii"),
    0x5F30: ("Código de servicio", "service"),
    0x5F34: ("Número de secuencia del PAN", "int"),
    0x5F36: ("Tipo de transacción (otro)", "hex"),
    0x5F50: ("URL del emisor", "ascii"),
    0x5F53: ("Código IBAN", "ascii"),
    0x61: ("Plantilla de aplicación", None),
    0x6F: ("Plantilla FCI", None),
    0x70: ("Plantilla de mensaje de respuesta (registro)", None),
    0x71: ("Plantilla de respuesta Issuer Script 1", None),
    0x72: ("Plantilla de respuesta Issuer Script 2", None),
    0x73: ("Plantilla de directorio de aplicaciones", None),
    0x77: ("Plantilla de mensaje de respuesta (formato 2)", None),
    0x80: ("Plantilla de respuesta (formato 1: AIP+AFL)", "resp80"),
    0x82: ("Perfil de Intercambio de Aplicación (AIP)", "aip"),
    0x83: ("Plantilla de datos del titular", None),
    0x84: ("Nombre del DF", "dfname"),
    0x87: ("Indicador de prioridad de aplicación", "priority"),
    0x88: ("Identificador de fichero corto (SFI)", "sfi"),
    0x8A: ("Código de respuesta de autorización", "arc"),
    0x8C: ("CDOL1 (lista de objetos del 1er GENERATE AC)", "dol"),
    0x8D: ("CDOL2 (lista de objetos del 2º GENERATE AC)", "dol"),
    0x8E: ("Lista de métodos de verificación (CVM List)", "cvmlist"),
    0x8F: ("Índice de clave pública de CA", "int"),
    0x90: ("Certificado de clave pública del emisor", "hex"),
    0x92: ("Resto de clave pública del emisor", "hex"),
    0x93: ("Datos de autenticación estática firmados (SSAD)", "hex"),
    0x94: ("Archivo de Localización de Aplicación (AFL)", "afl"),
    0x95: ("Resultados de Verificación del Terminal (TVR)", "tvr"),
    0x97: ("TDOL", "dol"),
    0x98: ("TC hash", "hex"),
    0x99: ("Datos PIN de la transacción", "pinblock"),
    0x9A: ("Fecha de la transacción", "date"),
    0x9B: ("Información de estado de la transacción (TSI)", "tsi"),
    0x9C: ("Tipo de transacción", "txtype"),
    0x9F02: ("Importe autorizado", "amount"),
    0x9F03: ("Otros importes", "amount"),
    0x9F06: ("AID (del terminal)", "aid"),
    0x9F07: ("Control de uso de la aplicación (AUC)", "auc"),
    0x9F08: ("Versión de la aplicación", "hex"),
    0x9F0D: ("IAC - predeterminado", "iac"),
    0x9F0E: ("IAC - denegación", "iac"),
    0x9F0F: ("IAC - en línea", "iac"),
    0x9F10: ("Datos de aplicación del emisor (IAD)", "iad"),
    0x9F11: ("Código de tabla de selección de aplicación", "int"),
    0x9F12: ("Nombre preferido de la aplicación", "ascii"),
    0x9F13: ("Último ATC en línea", "int"),
    0x9F17: ("Contador de intentos de PIN", "int"),
    0x9F1A: ("País del terminal", "country"),
    0x9F1B: ("Terminal Floor Limit", "int"),
    0x9F1C: ("Identificación del terminal (TID)", "ascii"),
    0x9F1E: ("Número de serie de la interfaz del dispositivo", "ascii"),
    0x9F21: ("Hora de la transacción", "time"),
    0x9F26: ("Criptograma de aplicación (AC)", "hex"),
    0x9F27: ("Información de criptograma (CID)", "cid"),
    0x9F32: ("Exponente de clave pública del emisor", "int"),
    0x9F33: ("Capacidades del terminal", "hex"),
    0x9F34: ("Resultados del CVM", "cvmresults"),
    0x9F35: ("Tipo de terminal", "hex"),
    0x9F36: ("Contador de transacciones de la aplicación (ATC)", "int"),
    0x9F37: ("Número impredecible (UN)", "hex"),
    0x9F38: ("PDOL (datos que la tarjeta pide al terminal)", "dol"),
    0x9F40: ("Capacidades adicionales del terminal", "hex"),
    0x9F41: ("Contador de secuencia de transacciones del terminal", "int"),
    0x9F46: ("Certificado de clave pública del ICC", "hex"),
    0x9F47: ("Exponente de clave pública del ICC", "int"),
    0x9F48: ("Resto de clave pública del ICC", "hex"),
    0x9F49: ("DDOL", "dol"),
    0x9F4A: ("Lista de tags para autenticación estática (SDA)", "dol"),
    0x9F4B: ("Datos dinámicos firmados (SDAD)", "hex"),
    0x9F4C: ("Número dinámico del ICC", "hex"),
    0x9F4D: ("Entrada del registro de transacciones (Log Entry)", "logentry"),
    0x9F4E: ("Nombre del comercio", "ascii"),
    0x9F4F: ("Formato del registro de transacciones (Log Format)", "dol"),
    0x9F53: ("Código de hash del TC", "int"),
    0x9F5A: ("Identificador de programa de aplicación", "hex"),
    0x9F5D: ("Importe disponible offline", "amount"),
    0x9F66: ("Cualificadores de transacción del terminal (TTQ)", "ttq"),
    0x9F6C: ("Cualificadores de transacción de la tarjeta (CTQ)", "ctq"),
    0x9F6D: ("Límite VLP (reset)", "amount"),
    0x9F6E: ("Indicador de formato del dispositivo (FFI) / Terceros", "ffi"),
    0x9F7C: ("Datos personalizados del comercio", "hex"),
    0xA5: ("Plantilla propietaria FCI", None),
    0xBF0C: ("Plantilla discrecional del emisor (FCI)", None),
}

def tag_label(tag: int) -> str:
    return i18n.tag_name(tag)

def tag_kind(tag: int) -> str:
    return TAGS.get(tag, (None, "hex"))[1]
def tag_str(tag: int) -> str:
    return f"[{tag:02X}]" if tag <= 0xFF else f"[{tag:04X}]"

def _ascii_or_hex(v: bytes) -> str:
    try:
        s = v.decode("latin-1")
        if all(32 <= ord(c) <= 126 for c in s):
            return f'"{s}"'
    except Exception:
        pass
    return hexs(v)

def decode_aip(v: bytes) -> str:
    if len(v) < 2:
        return hexs(v)
    b1, b2 = v[0], v[1]
    tbl = i18n.AIP_FLAGS.get(i18n.LANG, i18n.AIP_FLAGS["es"])
    flags = []
    for bit in (0x80, 0x40, 0x20, 0x10, 0x08, 0x04, 0x02, 0x01):
        if b1 & bit and bit in tbl:
            flags.append(tbl[bit])
    for bit, val in ((0x8000, 0x80), (0x4000, 0x40), (0x2000, 0x20)):
        if b2 & val and bit in tbl:
            flags.append(tbl[bit])
    return f"[{hexs(v[:2])}] " + ("; ".join(flags) if flags else i18n.t("aip_none"))
def decode_ttq(v: bytes) -> str:
    if len(v) < 4:
        return hexs(v)
    out = [f"[{hexs(v[:4])}]"]
    b1, b2, b3, b4 = v[0], v[1], v[2], v[3]
    t1 = i18n.TTQ_B1.get(i18n.LANG, i18n.TTQ_B1["es"])
    t2 = i18n.TTQ_B2.get(i18n.LANG, i18n.TTQ_B2["es"])
    t3 = i18n.TTQ_B3.get(i18n.LANG, i18n.TTQ_B3["es"])
    f1 = [t1[bit] for bit in (0x80, 0x20, 0x10, 0x04, 0x02, 0x01) if b1 & bit and bit in t1]
    f1.append(t1[0x08] if (b1 & 0x08) else i18n.t("ttq_online_capable"))
    out.append("B1: " + "; ".join(f1))
    f2 = [t2[bit] for bit in (0x80, 0x40, 0x20) if b2 & bit and bit in t2]
    out.append("B2: " + ("; ".join(f2) if f2 else i18n.t("ttq_none")))
    f3 = [t3[bit] for bit in (0x80, 0x40) if b3 & bit and bit in t3]
    out.append("B3: " + ("; ".join(f3) if f3 else "RFU"))
    return "\n    ".join(out)
def decode_ctq(v: bytes) -> str:
    if len(v) < 2:
        return hexs(v)
    t1 = i18n.CTQ_B1.get(i18n.LANG, i18n.CTQ_B1["es"])
    t2 = i18n.CTQ_B2.get(i18n.LANG, i18n.CTQ_B2["es"])
    f1 = [t1[bit] for bit in (0x80, 0x40, 0x20, 0x10, 0x08, 0x04, 0x02, 0x01) if v[0] & bit and bit in t1]
    f2 = [t2[bit] for bit in (0x80, 0x40, 0x02) if v[1] & bit and bit in t2]
    note = i18n.CTQ_LAYOUT_NOTE.get(i18n.LANG, i18n.CTQ_LAYOUT_NOTE["es"])
    s1 = "; ".join(f1) if f1 else i18n.t("ctq_none1")
    s2 = "; ".join(f2) if f2 else i18n.t("ctq_none2")
    return f"[{hexs(v[:2])}] {note}\n    B1: {s1}\n    B2: {s2}"
def decode_tvr(v: bytes) -> str:
    if len(v) < 5:
        return hexs(v)
    t = i18n.TVR.get(i18n.LANG, i18n.TVR["es"])
    lines = [f"[{hexs(v[:5])}]"]
    for key, seccion, b in zip(("b1", "b2", "b3", "b4", "b5"), t["secciones"], v[:5]):
        f = [t[key][bit] for bit in sorted(t[key], reverse=True) if b & bit]
        lines.append(f"{seccion}: " + ("; ".join(f) if f else t["ok"]))
    return "\n    ".join(lines)
def decode_tsi(v: bytes) -> str:
    if len(v) < 2:
        return hexs(v)
    tbl = i18n.TSI.get(i18n.LANG, i18n.TSI["es"])
    f = [tbl[bit] for bit in (0x80, 0x40, 0x20, 0x10, 0x08, 0x04) if v[0] & bit and bit in tbl]
    return f"[{hexs(v[:2])}] " + ("; ".join(f) if f else i18n.t("tsi_none"))
def decode_cid(v: bytes) -> str:
    if not v:
        return ""
    names = i18n.CID_TYPES.get(i18n.LANG, i18n.CID_TYPES["es"])
    adv = i18n.CID_ADVICE.get(i18n.LANG, i18n.CID_ADVICE["es"])
    tipo = (v[0] & 0xC0) >> 6
    return f"[{v[0]:02X}] {names[tipo]} ({adv[0] if v[0] & 0x10 else adv[1]})"
def decode_afl(v: bytes) -> str:
    if len(v) % 4 != 0 or not v:
        return hexs(v)
    parts = i18n.AFL_PARTS.get(i18n.LANG, i18n.AFL_PARTS["es"])
    out = []
    for i in range(0, len(v), 4):
        sfi = v[i] >> 3
        first, last, oda = v[i + 1], v[i + 2], v[i + 3]
        rec = parts["rec_one"].format(a=first) if first == last else parts["rec_many"].format(a=first, b=last)
        out.append(f"SFI {sfi} ({rec}; {parts['oda'].format(n=oda)})")
    return "; ".join(out)
def decode_dol(v: bytes) -> str:
    """Plantilla DOL: lista de (tag, longitud)."""
    items = []
    i = 0
    try:
        while i < len(v):
            tag, i = read_tag(v, i)
            if i >= len(v):
                raise ValueError
            ln = v[i]
            i += 1
            items.append(f"{tag:02X}({ln})")
    except ValueError:
        return hexs(v)
    return " ".join(items)

def decode_iad(v: bytes) -> str:
    if len(v) < 2:
        return hexs(v)
    p = i18n.IAD_PARTS.get(i18n.LANG, i18n.IAD_PARTS["es"])
    parts = [p["len"].format(v=v[0])]
    if len(v) >= 3:
        parts.append(p["dki"].format(v=f"{v[1]:02X}"))
    if len(v) >= 4:
        parts.append(p["cvn"].format(v=f"{v[2]:02X}"))
    if len(v) >= 8:
        parts.append(p["cvr"].format(v=hexs(v[3:7])))
    if len(v) > 8:
        parts.append(p["rest"].format(v=hexs(v[7:])))
    return f"[{hexs(v)}]\n    " + "; ".join(parts) + f"\n    {p['note']}"
CVM_CODES = {
    0x00: "Fallar verificación",
    0x01: "PIN en claro verificado por el ICC",
    0x02: "PIN cifrado verificado online",
    0x03: "PIN en claro por el ICC + firma",
    0x04: "PIN cifrado por el ICC",
    0x05: "PIN cifrado por el ICC + firma",
    0x1E: "Firma (papel)",
    0x1F: "Sin CVM requerido",
}

CVM_CONDITIONS = {
    0x00: "siempre",
    0x01: "si efectivo no atendido",
    0x02: "si no es efectivo/manual ni compra con cashback",
    0x03: "si el terminal soporta el CVM",
    0x04: "si efectivo manual",
    0x05: "si compra con cashback",
    0x06: "si divisa de aplicación e importe < X",
    0x07: "si divisa de aplicación e importe > X",
    0x08: "si divisa de aplicación e importe < Y",
    0x09: "si divisa de aplicación e importe > Y",
}

def decode_cvm_list(v: bytes) -> str:
    if len(v) < 8:
        return hexs(v)
    codes = i18n.CVM_CODES.get(i18n.LANG, i18n.CVM_CODES["es"])
    conds = i18n.CVM_CONDITIONS.get(i18n.LANG, i18n.CVM_CONDITIONS["es"])
    x = bcd_to_str(v[0:4])
    y = bcd_to_str(v[4:8])
    rules = []
    rest = v[8:]
    for i in range(0, len(rest) - 1, 2):
        code = rest[i] & 0x3F
        cname = codes.get(code, f"code {code:02X} (RFU)")
        if rest[i] & 0x40:
            cname += i18n.misc("cvm_apply_next")
        cond = conds.get(rest[i + 1],
                         (f"condition {rest[i+1]:02X}" if i18n.LANG == "en"
                          else f"condición {rest[i+1]:02X}"))
        rules.append(f"{code:02X} {cname} → {cond}")
    out = f"X={x} Y={y}"
    for r in rules:
        out += f"\n    {r}"
    return out
def decode_cvm_results(v: bytes) -> str:
    if len(v) < 3:
        return hexs(v)
    codes = i18n.CVM_CODES.get(i18n.LANG, i18n.CVM_CODES["es"])
    conds = i18n.CVM_CONDITIONS.get(i18n.LANG, i18n.CVM_CONDITIONS["es"])
    code = v[0] & 0x3F
    cname = codes.get(code, f"code {code:02X}")
    cond = conds.get(v[1], (f"condition {v[1]:02X}" if i18n.LANG == "en" else f"condición {v[1]:02X}"))
    result = {0x00: i18n.misc("cvm_result_unknown"), 0x01: i18n.misc("cvm_result_fail"),
              0x02: i18n.misc("cvm_result_ok"), 0x03: i18n.misc("cvm_result_limit")}.get(v[2], f"{v[2]:02X}")
    return f"[{hexs(v[:3])}] {cname}; {cond}; result={result}"
def decode_service(v: bytes) -> str:
    tbl = i18n.SERVICE.get(i18n.LANG, i18n.SERVICE["es"])
    s = bcd_to_str(v)[:3]
    d1 = tbl["d1"].get(s[0], "?")
    d3 = tbl["d3"].get(s[2], "?")
    return tbl["fmt"].format(s=s, d1=d1, d3=d3)
def decode_arc(v: bytes) -> str:
    s = _ascii_or_hex(v)
    known = i18n.ARC.get(i18n.LANG, i18n.ARC["es"]).get(v.hex().upper())
    if known:
        return f"{s} → {known}"
    return s
def decode_track2_value(v: bytes, mask: bool):
    """Devuelve (descripción, dict con pan/expiry/service)."""
    nibs = "".join(f"{b >> 4:X}{b & 0xF:X}" for b in v)
    nibs = nibs.rstrip("F")
    info = {}
    if "D" in nibs:
        pan_part, rest = nibs.split("D", 1)
        info["pan"] = pan_part
        if len(rest) >= 4:
            info["expiry"] = rest[:4]
        if len(rest) >= 7:
            info["service"] = rest[4:7]
        disc = rest[7:]
        desc = f"PAN={format_pan(pan_part, mask)}"
        if "expiry" in info:
            desc += i18n.misc("track2_exp", mm=info["expiry"][2:4], yy=info["expiry"][0:2])
        if "service" in info:
            desc += i18n.misc("track2_sc", sc=info["service"])
        if disc:
            desc += i18n.misc("track2_disc", d=disc)
        return desc, info
    return nibs, info
def decode_ffi(v: bytes) -> str:
    if len(v) < 4:
        return hexs(v)
    forms = i18n.FFI_FORMS.get(i18n.LANG, i18n.FFI_FORMS["es"])
    techs = i18n.FFI_TECH.get(i18n.LANG, i18n.FFI_TECH["es"])
    ver = v[0] >> 5
    form = forms.get(v[0] & 0x1F, f"{v[0] & 0x1F}")
    tech = techs.get(v[3] & 0x0F, f"{v[3] & 0x0F}")
    return f"[{hexs(v[:4])}] " + i18n.t("ffi_fmt", v=ver, f=form, t=tech)
TX_TYPES = {0x00: "Compra", 0x01: "Compra con devolución de efectivo (cashback)",
            0x09: "Compra con cashback", 0x20: "Devolución", 0x21: "Devolución parcial",
            0x30: "Consulta de saldo", 0x40: "Transferencia de fondos",
            0x90: "Pago de servicios", 0x91: "Depósito", 0xC0: "Inquiry (RFU)",
            0xC1: "Pago", 0xC2: "Carga (load)", 0xC3: "Recarga (top-up)",
            0xC4: "Descarga (unload)", 0xC5: "Cash advances?", 0xC6: "Disbursement",
            0xC7: "CashBack Deposit", 0xC8: "Funds Disbursement",
            0x50: "Pago a plazos (payment plan)"}

def decode_txtype(v: bytes) -> str:
    if not v:
        return ""
    tbl = i18n.TX_TYPES.get(i18n.LANG, i18n.TX_TYPES["es"])
    name = tbl.get(v[0], i18n.t("txtype_fallback", t=v[0]))
    return f"{name} ({v[0]:02X})"
def format_value(tag: int, v: bytes, mask: bool) -> str:
    kind = tag_kind(tag)
    if kind == "aid":
        n = aid_name(v)
        return f"{hexs(v)}" + (f" → {n}" if n else "")
    if kind == "dfname":
        if v == PPSE_2PAY:
            return '"2PAY.SYS.DDF01" ' + i18n.t("ppse2")
        if v == PPSE_1PAY:
            return '"1PAY.SYS.DDF01" ' + i18n.t("ppse1")
        return _ascii_or_hex(v)
    if kind == "ascii":
        return _ascii_or_hex(v)
    if kind == "pan":
        pan = bcd_to_str(v).rstrip("F")
        return format_pan(pan, mask)
    if kind == "expiry":
        s = bcd_to_str(v)[:6]
        return i18n.misc("exp_fmt", mm=s[2:4], yy=s[0:2]) if len(s) == 6 else s
    if kind == "date":
        s = bcd_to_str(v)[:6]
        return i18n.misc("date_fmt", dd=s[4:6], mm=s[2:4], yy=s[0:2]) if len(s) == 6 else s
    if kind == "time":
        s = bcd_to_str(v)[:6]
        return i18n.misc("time_fmt", hh=s[0:2], mi=s[2:4], ss=s[4:6]) if len(s) == 6 else s
    if kind == "country":
        return fmt_country(bcd_to_str(v))
    if kind == "currency":
        return fmt_currency(bcd_to_str(v))
    if kind == "amount":
        try:
            val = int(bcd_to_str(v))
            return f"{val / 100:,.2f}".replace(",", ".")
        except ValueError:
            return hexs(v)
    if kind == "int":
        return str(int.from_bytes(v, "big"))
    if kind == "track2":
        desc, _ = decode_track2_value(v, mask)
        return desc
    if kind == "aip":
        return decode_aip(v)
    if kind == "ttq":
        return decode_ttq(v)
    if kind == "ctq":
        return decode_ctq(v)
    if kind == "tvr":
        return decode_tvr(v)
    if kind == "tsi":
        return decode_tsi(v)
    if kind == "cid":
        return decode_cid(v)
    if kind == "afl":
        return decode_afl(v)
    if kind == "dol":
        return decode_dol(v)
    if kind == "iad":
        return decode_iad(v)
    if kind == "cvmlist":
        return decode_cvm_list(v)
    if kind == "cvmresults":
        return decode_cvm_results(v)
    if kind == "service":
        return decode_service(v)
    if kind == "arc":
        return decode_arc(v)
    if kind == "ffi":
        return decode_ffi(v)
    if kind == "txtype":
        return decode_txtype(v)
    if kind == "priority":
        return i18n.misc("priority", n=v[0] >> 4) + (i18n.misc("priority_exact") if v[0] & 0x04 else "")
    if kind == "sfi":
        return i18n.misc("sfi", n=v[0] >> 3)
    if kind == "logentry":
        if len(v) >= 2:
            return i18n.misc("logentry", sfi=v[0] >> 3, n=v[1])
        return hexs(v)
    if kind == "resp80":
        if len(v) >= 2:
            return i18n.misc("resp80", aip=hexs(v[:2]), afl=hexs(v[2:]))
        return hexs(v)
    if kind == "pinblock":
        return i18n.misc("pinblock", h=hexs(v))
    if kind == "track1eq":
        return _ascii_or_hex(v)
    return hexs(v)
def render_tree(tlvs, mask: bool, indent: int = 0, max_lines: list = None):
    """Renderiza el árbol TLV como lista de líneas de texto."""
    lines = []
    pad = "  " * indent
    for t in tlvs:
        name = tag_label(t.tag)
        if t.children is not None:
            lines.append(f"{pad}[{t.tag:02X}] {name}")
            lines.extend(render_tree(t.children, mask, indent + 1))
        else:
            desc = format_value(t.tag, t.value, mask)
            dlines = desc.split("\n")
            first = f"{pad}[{t.tag:02X}] {name}: {dlines[0]}"
            lines.append(first)
            for extra in dlines[1:]:
                lines.append(f"{pad}{extra}")
    return lines

@dataclass
class CommandAPDU:
    raw: bytes
    cla: int
    ins: int
    p1: int
    p2: int
    data: bytes = b""
    le: int = None

    @property
    def ins_name(self) -> str:
        return INS_NAMES.get(self.ins, f"INS 0x{self.ins:02X} (no documentado)")

def parse_command_apdu(data: bytes) -> CommandAPDU:
    if len(data) < 4:
        raise ValueError(f"longitud {len(data)} < 4 bytes: no es una APDU de mando")
    cla, ins, p1, p2 = data[0], data[1], data[2], data[3]
    i = 4
    body = b""
    le = None
    if i < len(data):
        if data[i] == 0x00 and i + 2 < len(data):
            lc = (data[i + 1] << 8) | data[i + 2]
            body = data[i + 3:i + 3 + lc]
            rest = data[i + 3 + lc:]
            if len(rest) >= 2:
                le = (rest[0] << 8) | rest[1]
            elif len(rest) == 1:
                le = rest[0]
        else:
            lc = data[i]
            body = data[i + 1:i + 1 + lc]
            rest = data[i + 1 + lc:]
            if len(rest) == 1:
                le = rest[0]
            elif len(rest) > 1:
                raise ValueError("sobran bytes tras el campo de datos")
    return CommandAPDU(raw=data, cla=cla, ins=ins, p1=p1, p2=p2, data=body, le=le)

@dataclass
class ResponseAPDU:
    raw: bytes
    data: bytes
    sw: int

    @property
    def sw_ok(self) -> bool:
        return self.sw == 0x9000

def parse_response_apdu(data: bytes) -> ResponseAPDU:
    if len(data) < 2:
        raise ValueError("respuesta sin SW1SW2")
    return ResponseAPDU(raw=data, data=data[:-2], sw=(data[-2] << 8) | data[-1])

@dataclass
class DolItem:
    tag: int
    length: int
    value: bytes

def parse_dol(template: bytes, values: bytes) -> list:
    items = []
    i = 0
    vi = 0
    while i < len(template):
        tag, i = read_tag(template, i)
        if i >= len(template):
            break
        ln = template[i]
        i += 1
        val = values[vi:vi + ln]
        vi += ln
        items.append(DolItem(tag=tag, length=ln, value=val))
    return items

def parse_tracks_ascii(payload: bytes):
    """Parsea el formato del firmware: track1 hasta '?', luego track2 hasta '?'."""
    try:
        s = payload.decode("latin-1")
    except Exception:
        return None
    if "?" not in s:
        return None
    t1, _, rest = s.partition("?")
    t2, _, _ = rest.partition("?")
    out = {}
    if t1.startswith("%"):
        body = t1[2:] if len(t1) > 1 and t1[1] in "AB" else t1[1:]
        if "^" in body:
            pan, _, tail = body.partition("^")
            name, _, add = tail.partition("^")
            out["track1"] = {"pan": pan, "name": name, "extra": add}
    if t2.startswith(";") and "=" in t2:
        pan, _, rest2 = t2[1:].partition("=")
        info = {"pan": pan}
        if len(rest2) >= 4:
            info["expiry"] = rest2[:4]
        if len(rest2) >= 7:
            info["service"] = rest2[4:7]
            info["discretionary"] = rest2[7:]
        out["track2"] = info
    return out or None

def _lower_first(s: str) -> str:
    return s[:1].lower() + s[1:] if s else s

def _field_name(tag: int) -> str:
    clave = {0x9F36: "field_atc", 0x9F17: "field_pinc", 0x9F13: "field_lastatc",
             0x9F4F: "field_logfmt", 0x9F4D: "field_logentry", 0x9F4A: "field_sdalist",
             0x9F02: "field_amount", 0x5F28: "field_isscountry"}.get(tag)
    if clave:
        return i18n.t(clave)
    return i18n.t("field_generic", tag=tag_str(tag))
class EmvSession:
    """Consume APDUs de mando/respuesta y produce eventos interpretados.

    feed(direction, payload) devuelve una lista de tuplas (tipo, texto):
      tipo ∈ {"info", "ok", "warn", "data", "pan", "tree", "cmd"}
    """

    def __init__(self, mask: bool = False):
        self.mask = mask
        self.reset()

    def reset(self):
        self.aid = None
        self.aid_name = None
        self.label = None
        self.pdol = None
        self.cdol1 = None
        self.cdol2 = None
        self.pan = None
        self.expiry = None
        self.service = None
        self.holder = None
        self.aip = None
        self.afl = None
        self.atc = None
        self.cid = None
        self.ac = None
        self.iad = None
        self.ctq = None
        self.ttq = None
        self.amount = None
        self.currency = None
        self.tx_date = None
        self.tx_time = None
        self.country = None
        self.un = None
        self.tx_type = None
        self.records_read = []
        self.apps_found = []
        self.last_ins = None
        self.last_cmd_name = None
        self.pending_getdata = None
        self.pending_61xx = False
        self.gpo_seen = False
        self.started = False

    def has_data(self) -> bool:
        return bool(self.pan or self.aid or self.apps_found or self.amount
                    or self.atc is not None or self.ac or self.aip)

    def feed(self, direction: str, payload: bytes) -> list:
        if direction == "cmd":
            return self._feed_command(payload)
        return self._feed_response(payload)

    def _feed_command(self, payload: bytes) -> list:
        ev = []
        try:
            apdu = parse_command_apdu(payload)
        except ValueError as e:
            return [("warn", i18n.t("cmd_not_apdu", e=e))]

        self.last_ins = apdu.ins
        name = apdu.ins_name
        self.last_cmd_name = name
        head = i18n.t("cmd_head", name=name, cla=apdu.cla, p1=apdu.p1, p2=apdu.p2,
                      le=(i18n.t("le_part", le=apdu.le) if apdu.le is not None else ""))
        ev.append(("cmd", head))

        if apdu.ins == 0xA4:
            ev.extend(self._cmd_select(apdu))
        elif apdu.ins == 0xA8:
            ev.extend(self._cmd_gpo(apdu))
        elif apdu.ins == 0xB2:
            sfi = apdu.p2 >> 3
            self.records_read.append((sfi, apdu.p1))
            ev.append(("narr", i18n.t("narr_read_rec", rec=apdu.p1, sfi=sfi)))
            ev.append(("info", i18n.t("read_rec", rec=apdu.p1, sfi=sfi)))
        elif apdu.ins in (0xCA, 0xCB):
            tag = (apdu.p1 << 8) | apdu.p2
            names = {0x9F36: i18n.t("sum_atc_tech"),
                     0x9F17: i18n.t("field_pinc"),
                     0x9F13: i18n.t("field_lastatc"),
                     0x9F4F: i18n.t("field_logfmt"),
                     0x9F4D: i18n.t("field_logentry"),
                     0x9F4A: i18n.t("field_sdalist"),
                     0x9F02: i18n.t("field_amount"),
                     0x5F28: i18n.t("field_isscountry")}
            label = names.get(tag, tag_label(tag))
            self.pending_getdata = tag
            ev.append(("narr", i18n.t("narr_getdata", field=_field_name(tag))))
            ev.append(("info", i18n.t("getdata_req", label=label, tag=tag)))
        elif apdu.ins == 0xAE:
            t = (apdu.p1 & 0xC0) >> 6
            cname = {0: "AAC", 1: "TC", 2: "ARQC", 3: "RFU"}[t]
            ev.append(("narr", i18n.t("narr_genac", cname=cname)))
            ev.append(("info", i18n.t("genac_type", cname=cname)))
            dol = self.cdol1 or self.cdol2
            if dol and apdu.data:
                try:
                    items = parse_dol(dol, apdu.data)
                    ev.append(("data", i18n.t("genac_cdol")))
                    for it in items:
                        desc = format_value(it.tag, it.value, self.mask)
                        dl = desc.split("\n")[0]
                        ev.append(("data", f"    {tag_str(it.tag)} {tag_label(it.tag)}: {dl}"))
                        self._mine_terminal_data(it.tag, it.value)
                except ValueError:
                    ev.append(("warn", i18n.t("genac_cdol_err")))
            elif apdu.data:
                ev.append(("data", i18n.t("genac_cdol_unknown", data=hexs(apdu.data))))
        elif apdu.ins == 0x20:
            ev.append(("narr", i18n.t("narr_verify")))
            ev.append(("warn", i18n.t("verify_warn")))
        elif apdu.ins == 0x88:
            ev.append(("info", i18n.t("ins_internal_auth")))
        elif apdu.ins == 0x2A:
            ev.append(("info", i18n.t("ins_compute_checksum")))
        elif apdu.ins == 0x82:
            ev.append(("info", i18n.t("ins_ext_auth")))
        elif apdu.ins == 0x84:
            ev.append(("info", i18n.t("ins_get_challenge")))
        elif apdu.ins == 0xC0:
            ev.append(("info", i18n.t("ins_get_response")))
        return ev

    def _cmd_select(self, apdu) -> list:
        ev = []
        data = apdu.data
        is_ppse = data in (PPSE_2PAY, PPSE_1PAY)
        if is_ppse or apdu.p1 == 0x04:

            if self.gpo_seen and self.has_data():
                ev.extend(self.summary())
                ev.append(("info", i18n.t("new_tx")))
                self.reset()
            elif not self.started:
                self.reset()
            self.started = True
            if is_ppse:
                ev.append(("narr", i18n.t("narr_ppse")))
                ev.append(("info", i18n.t("sel_ppse", name=data.decode())))
            else:
                self.aid = data
                n = aid_name(data)
                self.aid_name = n
                ev.append(("narr", i18n.t("narr_select_aid", name=n or i18n.t("generic_app"))))
                ev.append(("info", i18n.t("sel_aid", aid=hexs(data), name=(i18n.t("sel_aid_name", name=n) if n else ""))))
        else:
            ev.append(("info", i18n.t("sel_file", p1=apdu.p1, data=hexs(data))))
        self.last_ins = apdu.ins
        return ev

    def _cmd_gpo(self, apdu) -> list:
        self.gpo_seen = True
        ev = [("info", i18n.t("gpo_info"))]
        data = apdu.data
        try:
            tlvs = parse_tlv(data)
        except ValueError:
            tlvs = []
        t83 = find_tag(tlvs, 0x83) if tlvs else None
        if t83 is None and data:
            ev.append(("warn", i18n.t("gpo_no83")))
            return ev
        if t83 is None:
            return ev
        vals = t83.value
        if self.pdol:
            try:
                items = parse_dol(self.pdol, vals)
                ev.append(("data", i18n.t("gpo_pdol")))
                for it in items:
                    desc = format_value(it.tag, it.value, self.mask)
                    dl = desc.split("\n")
                    ev.append(("data", f"    {tag_str(it.tag)} {tag_label(it.tag)}: {dl[0]}"))
                    for extra in dl[1:]:
                        ev.append(("data", f"      {extra}"))
                    self._mine_terminal_data(it.tag, it.value)
            except ValueError:
                ev.append(("warn", i18n.t("gpo_parse_err")))
        else:
            ev.append(("data", i18n.t("gpo_pdol_unknown", vals=hexs(vals))))
        ev = self._narr_gpo(ev)
        return ev

    def _narr_gpo(self, ev: list) -> list:
        frase = ""
        if self.tx_type:
            frase += i18n.t("narr_gpo_prefix") + _lower_first(self.tx_type.split(" (")[0])
        else:
            frase += i18n.t("narr_gpo_generic")
        if self.amount:
            mon = (self.currency or "").split(" (")[0]
            frase += f" {_lower_first(i18n.t('sum_amount_of'))} {self.amount} {mon}".rstrip()
        if self.country:
            frase += f" {_lower_first(i18n.t('sum_amount_in'))} {self.country.split(' (')[0]}"
        if self.tx_date:
            frase += f", {i18n.t('sum_date_on')} {self.tx_date}"
        frase += "."
        if self.un:
            frase += i18n.t("narr_gpo_un")
        ev.append(("narr", i18n.t("narr_gpo", frase=frase)))
        return ev
    def _mine_terminal_data(self, tag: int, value: bytes):
        if tag == 0x9F02:
            self.amount = format_value(tag, value, self.mask)
        elif tag == 0x5F2A:
            self.currency = format_value(tag, value, self.mask)
        elif tag == 0x9A:
            self.tx_date = format_value(tag, value, self.mask)
        elif tag == 0x9F21:
            self.tx_time = format_value(tag, value, self.mask)
        elif tag == 0x9F1A:
            self.country = format_value(tag, value, self.mask)
        elif tag == 0x9F37:
            self.un = hexs(value)
        elif tag == 0x9C:
            self.tx_type = format_value(tag, value, self.mask)
        elif tag == 0x9F66:
            self.ttq = value

    def _feed_response(self, payload: bytes) -> list:
        ev = []
        try:
            resp = parse_response_apdu(payload)
        except ValueError as e:
            return [("warn", i18n.t("resp_no_sw", e=e))]

        if resp.sw == 0x9000:
            ev.append(("ok", f"← 9000 {i18n.t('ok_success')}"))
        elif 0x6100 <= resp.sw <= 0x61FF:
            self.pending_61xx = True
            ev.append(("narr", i18n.t("narr_61xx")))
            ev.append(("warn", f"← {resp.sw:04X}: {sw_meaning(resp.sw)}"))
        else:
            _psw = i18n.PLAIN_SW.get(i18n.LANG, i18n.PLAIN_SW["es"]).get(resp.sw)
            if _psw:
                ev.append(("narr", "" + _psw))
            ev.append(("warn" if resp.sw >> 8 != 0x90 else "info",
                       f"← {resp.sw:04X}: {sw_meaning(resp.sw)}"))

        data = resp.data
        if not data:
            return ev

        if self.pending_getdata is not None:
            tag = self.pending_getdata
            self.pending_getdata = None
            if resp.sw_ok:
                if tag == 0x9F36 and len(data) >= 2:
                    self.atc = int.from_bytes(data[:2], "big")
                    ev.append(("narr", i18n.t("narr_atc", n=self.atc)))
                    ev.append(("pan", i18n.t("getdata_atc_hit", n=self.atc)))
                else:
                    ev.append(("data", i18n.t("getdata_value", label=tag_label(tag), val=format_value(tag, data, self.mask))))
            return ev

        try:
            tlvs = parse_tlv(data)
        except ValueError as e:
            ev.append(("data", i18n.t("no_tlv", hexs=hexs(data), e=e)))
            return ev

        if not tlvs:
            return ev

        ev.append(("tree", i18n.t("tlv_tree")))
        for line in render_tree(tlvs, self.mask):
            ev.append(("tree", "  " + line))

        self._mine_card_data(tlvs, ev)
        return ev

    def _mine_card_data(self, tlvs, ev):
        def first(tag):
            return find_tag(tlvs, tag)

        apps_antes = len(self.apps_found)
        for t in iter_tags(tlvs, 0x61):
            aid_t = find_tag(t.children or [], 0x4F)
            label_t = find_tag(t.children or [], 0x50)
            if aid_t:
                entry = (aid_t.value, aid_name(aid_t.value),
                         label_t.value.decode("latin-1", "replace") if label_t else None)
                self.apps_found.append(entry)
        if len(self.apps_found) > apps_antes and self.last_ins == 0xA4:
            nombres = [n or (lbl or "una app de pago") for _, n, lbl in self.apps_found[apps_antes:]]
            ev.append(("narr", i18n.t("narr_apps", apps=", ".join(nombres))))

        t = first(0x50)
        if t:
            self.label = t.value.decode("latin-1", "replace")
        t = first(0x9F12)
        if t and not self.label:
            self.label = t.value.decode("latin-1", "replace")
        t = first(0x9F38)
        if t:
            self.pdol = t.value
            if self.last_ins == 0xA4:
                ev.append(("narr", i18n.t("narr_pdol")))
            ev.append(("info", i18n.t("pdol_req", dol=decode_dol(t.value))))
        t = first(0x8C)
        if t:
            self.cdol1 = t.value
        t = first(0x8D)
        if t:
            self.cdol2 = t.value

        t = first(0x82)
        if t and self.last_ins in (0xA8, 0xB2):
            self.aip = t.value
        t = first(0x80)
        if t and self.last_ins == 0xA8 and len(t.value) >= 2:
            self.aip = t.value[:2]
            self.afl = t.value[2:]
            ev.append(("info", i18n.t("gpo_fmt1", aip=hexs(self.aip), afl=decode_afl(self.afl))))
        t = first(0x94)
        if t:
            self.afl = t.value

        t = first(0x5A)
        if t:
            pan = bcd_to_str(t.value).rstrip("F")
            self._set_pan(pan, ev)
        t = first(0x57)
        if t:
            desc, info = decode_track2_value(t.value, self.mask)
            if "pan" in info:
                self._set_pan(info["pan"], ev)
            if info.get("expiry"):
                self.expiry = f"{info['expiry'][2:4]}/20{info['expiry'][0:2]}"
            if info.get("service"):
                self.service = info["service"]
        t = first(0x5F24)
        if t:
            s = bcd_to_str(t.value)[:6]
            if len(s) == 6:
                self.expiry = f"{s[2:4]}/20{s[0:2]}"
        t = first(0x5F20)
        if t:
            self.holder = t.value.decode("latin-1", "replace").strip()
        t = first(0x5F30)
        if t:
            self.service = bcd_to_str(t.value)[:3]

        t = first(0x9F36)
        if t:
            self.atc = int.from_bytes(t.value, "big")
        t = first(0x9F27)
        if t:
            self.cid = decode_cid(t.value)
        t = first(0x9F26)
        if t:
            self.ac = hexs(t.value)
        t = first(0x9F10)
        if t:
            self.iad = hexs(t.value)
        t = first(0x9F6C)
        if t:
            self.ctq = t.value
        if self.last_ins == 0xAE and (self.ac or self.cid):
            cname = self.cid.split("(")[0].strip() if self.cid else "?"
            ev.append(("narr", i18n.t("narr_genac_resp", cname=cname)))
            ev.append(("pan", i18n.t("crypt_hit", cname=cname, ac=self.ac or "—", atc=self.atc)))
        elif self.last_ins == 0xA8 and (self.pan or self.ac):
            detalle = ""
            if self.pan:
                detalle += f" {i18n.t('sum_pan_word')} ({format_pan(self.pan, self.mask)})"
            if self.expiry:
                detalle += (" " + i18n.t('sum_exp_word_and') if detalle else " " + i18n.t('sum_exp_word')) + f" ({self.expiry})"
            extra = i18n.t("narr_gpo_resp_extra", detalle=detalle) if detalle else ""
            ev.append(("narr", i18n.t("narr_gpo_resp", extra=extra)))

    def _set_pan(self, pan: str, ev):
        if pan and pan != self.pan:
            self.pan = pan
            brand = brand_from_pan(pan)
            luhn = i18n.t("luhn_ok") if luhn_ok(pan) else i18n.t("luhn_bad")
            shown = format_pan(pan, self.mask)
            ev.append(("narr", i18n.t("narr_pan", pan=shown,
                                     brand=(i18n.t("narr_pan_brand", brand=brand) if brand else ""))))
            ev.append(("pan", i18n.t("pan_hit", pan=shown,
                                    brand=(i18n.t("pan_hit_brand", brand=brand) if brand else ""),
                                    luhn=luhn)))

    def _narr_resumen(self) -> list:
        compra = ""
        if self.amount:
            mon = (self.currency or "").split(" (")[0]
            compra = f" {_lower_first(i18n.t('sum_amount_of'))} {self.amount} {mon}".rstrip()
        if self.country:
            compra += f" {_lower_first(i18n.t('sum_amount_in'))} {self.country.split(' (')[0]}"
        marca = brand_from_pan(self.pan) if self.pan else (self.aid_name or i18n.t("generic_card"))
        lineas = [("narr", i18n.t("sum_short", marca=marca, compra=compra))]
        if self.pan:
            lineas.append(("narr", i18n.t("sum_short_pan")))
        if self.atc is not None:
            lineas.append(("narr", i18n.t("sum_short_atc", n=self.atc)))
        return lineas
    def summary(self) -> list:
        out = [("sum", "═" * 56), ("sum", i18n.t("sum_title")), ("sum", "═" * 56)]
        out += self._narr_resumen()
        has = False
        if self.apps_found:
            apps = ", ".join(f"{n or hexs(a)} ({lbl})" if lbl else (n or hexs(a))
                             for a, n, lbl in self.apps_found)
            out.append(("sum", i18n.t("sum_apps", apps=apps)))
            has = True
        if self.aid:
            out.append(("sum", i18n.t("sum_aid", aid=hexs(self.aid))
                               + (f" → {self.aid_name}" if self.aid_name else "")))
            has = True
        if self.label:
            out.append(("sum", i18n.t("sum_label", label=self.label)))
        if self.pan:
            brand = brand_from_pan(self.pan)
            shown = format_pan(self.pan, self.mask)
            out.append(("sum", i18n.t("sum_pan", pan=shown) + (f" ({brand})" if brand else "")))
            out.append(("sum", i18n.t("sum_luhn", res=i18n.t("sum_luhn_ok") if luhn_ok(self.pan) else i18n.t("sum_luhn_bad"))))
            has = True
        if self.expiry:
            out.append(("sum", i18n.t("sum_expiry", exp=self.expiry)))
            has = True
        if self.service:
            out.append(("sum", i18n.t("sum_service", sc=self.service)))
        if self.holder:
            out.append(("sum", i18n.t("sum_holder", h=self.holder)))
        if self.aip:
            flags = decode_aip(self.aip)
            if flags.startswith("["):
                flags = flags.split("] ", 1)[1]
            flags = flags.split("; ")
            out.append(("sum", i18n.t("sum_aip", aip=hexs(self.aip))))
            for f_ in flags[:6]:
                out.append(("sum", f"    | {f_}"))
            has = True
        if self.afl:
            out.append(("sum", i18n.t("sum_afl", afl=decode_afl(self.afl))))
        if self.amount:
            mon = (self.currency or "").split(" (")[0]
            out.append(("sum", i18n.t("sum_amount", amt=self.amount, cur=mon)))
            has = True
        if self.tx_type:
            out.append(("sum", i18n.t("sum_txtype", tt=self.tx_type)))
        if self.tx_date:
            out.append(("sum", i18n.t("sum_date", d=self.tx_date, ti=self.tx_time or "")))
        if self.country:
            out.append(("sum", i18n.t("sum_country", c=self.country)))
        if self.un:
            out.append(("sum", i18n.t("sum_un", un=self.un)))
        if self.atc is not None:
            out.append(("sum", i18n.t("sum_atc", n=self.atc)))
            has = True
        if self.cid:
            out.append(("sum", i18n.t("sum_cid", cid=self.cid)))
            has = True
        if self.ac:
            out.append(("sum", i18n.t("sum_ac", ac=self.ac)))
        if self.iad:
            out.append(("sum", i18n.t("sum_iad", iad=self.iad)))
        if self.ctq:
            out.append(("sum", i18n.t("sum_ctq", ctq=hexs(self.ctq))))
        if not has:
            out.append(("sum", i18n.t("sum_empty")))
        out.append(("sum", "═" * 56))
        return out
