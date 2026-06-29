import json
import random
import re
import unicodedata
from pathlib import Path


RUTA_ACUDITS = Path(__file__).resolve().with_name("acudits_curats.json")

ACUDITS_RESERVA = [
    "¿Qué le dice un jardinero a otro? Nos vemos cuando podamos.",
    "¿Cómo se llama un boomerang que no vuelve? Palo.",
    "¿Qué le dice una pared a otra? ¡Nos vemos en la esquina!",
    "¿Por qué llora un libro de matemáticas? Porque tiene muchos problemas.",
    "¿Qué hace una abeja en el gimnasio? Zumba.",
]


def _carregar_acudits():
    try:
        with RUTA_ACUDITS.open(encoding="utf-8") as fitxer:
            acudits = json.load(fitxer)
    except (OSError, json.JSONDecodeError):
        return ACUDITS_RESERVA.copy()

    acudits = [str(acudit).strip() for acudit in acudits if str(acudit).strip()]
    return list(dict.fromkeys(acudits)) or ACUDITS_RESERVA.copy()


ACUDITS = _carregar_acudits()
_ALEATORI = random.SystemRandom()
_INDEXS_PENDENTS = []


def _normalitzar(text):
    text = unicodedata.normalize("NFD", str(text).lower())
    text = "".join(lletra for lletra in text if unicodedata.category(lletra) != "Mn")
    for caracter in ".,;:!?¿¡()[]{}\"'`´’“”":
        text = text.replace(caracter, "")
    return " ".join(text.split())


def es_peticio_acudit(text):
    text = _normalitzar(text)
    substitucions = {
        "xistes": "acudits",
        "xiste": "acudit",
        "chistes": "acudits",
        "chiste": "acudit",
        "bromes": "acudits",
        "broma": "acudit",
    }
    for original, substitut in substitucions.items():
        text = re.sub(r"(?<!\w)" + original + r"(?!\w)", substitut, text)

    text = text.replace("explica-me", "explicam").replace("digues-me", "diguesme")

    if text in {
        "acudit", "un acudit", "acudits", "un altre acudit", "un altre",
        "fesme riure", "fes riure", "alguna cosa graciosa"
    }:
        return True
    return "acudit" in text and any(
        paraula in text
        for paraula in (
            "explica", "explicam", "expliquem", "explicame", "digues", "diguesme",
            "diguem", "dime", "fes", "conta", "contam", "cuentame", "altre"
        )
    )


def obtenir_acudit():
    if not _INDEXS_PENDENTS:
        _INDEXS_PENDENTS.extend(range(len(ACUDITS)))
        _ALEATORI.shuffle(_INDEXS_PENDENTS)

    index = _INDEXS_PENDENTS.pop()
    return f"😄 Acudit {index + 1} de {len(ACUDITS)}\n\n{ACUDITS[index]}"


def respondre_peticio_acudit(text):
    if not es_peticio_acudit(text):
        return None
    return obtenir_acudit()
