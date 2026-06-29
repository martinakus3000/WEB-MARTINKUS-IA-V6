import re
import unicodedata


PREFIXOS = sorted(
    {
        "si us plau",
        "sisplau",
        "per favor",
        "em podries explicar",
        "podries explicarme",
        "podries explicar",
        "em pots explicar",
        "pots explicarme",
        "pots explicar",
        "mho pots explicar",
        "explicam",
        "expliquem",
        "explicans",
        "explicame",
        "explica",
        "diguesme coses de",
        "diguem coses de",
        "digues coses de",
        "que em pots dir de",
        "que pots dir de",
        "que saps sobre",
        "que saps de",
        "saps alguna cosa de",
        "diguesme",
        "diguem",
        "digues",
        "dime",
        "contam",
        "contame",
        "conta",
        "cuentame",
        "parlem una mica de",
        "parlem una mica sobre",
        "podem parlar de",
        "podem parlar sobre",
        "vull parlar de",
        "vull parlar sobre",
        "parlem sobre",
        "parlem de",
        "parlam de",
        "parlam sobre",
        "parla sobre",
        "parla de",
        "donam informacio sobre",
        "donam informacio de",
        "dona informacio sobre",
        "dona informacio de",
        "dona'm informacio sobre",
        "dona'm informacio de",
        "informam sobre",
        "informam de",
        "informacio sobre",
        "informacio de",
        "vull saber coses de",
        "vull saber sobre",
        "vull saber de",
        "vull aprendre sobre",
        "vull aprendre de",
        "magradaria saber coses de",
        "magradaria saber sobre",
        "magradaria saber de",
        "tinc curiositat per saber",
        "tinc curiositat per",
        "busca informacio sobre",
        "busca informacio de",
        "cerca informacio sobre",
        "cerca informacio de",
        "fesme cinc centims de",
        "fes cinc centims de",
        "fesme un resum de",
        "fes un resum de",
        "resumeixme",
        "resumeix",
        "resum de",
        "que vol dir",
        "que significa",
        "que es",
        "qui es",
        "qui era",
        "qui va crear",
        "qui ha creat",
        "qui va inventar",
        "qui es el creador de",
        "com funciona",
        "com va",
        "per a que serveix",
        "per que serveix",
        "quan es va crear",
        "quan va sortir",
        "de quin any es",
        "on puc trobar",
        "curiositats sobre",
        "curiositats de",
        "sobre",
    },
    key=len,
    reverse=True,
)

FORMES_CANONIQUES = (
    "que es {tema}",
    "explica {tema}",
    "explicam {tema}",
    "que saps de {tema}",
    "parlem de {tema}",
    "informacio de {tema}",
    "resum de {tema}",
    "curiositats de {tema}",
    "com funciona {tema}",
    "per que serveix {tema}",
    "qui va crear {tema}",
    "quan va sortir {tema}",
)


def normalitzar_variant(text):
    text = unicodedata.normalize("NFD", str(text).lower().strip())
    text = "".join(lletra for lletra in text if unicodedata.category(lletra) != "Mn")

    for caracter in ".,;:!?¿¡()[]{}\"'`´’“”":
        text = text.replace(caracter, "")

    substitucions = {
        "explica-me": "explicam",
        "digues-me": "diguesme",
        "dona-me": "donam",
        "conta-me": "contam",
        "fes-me": "fesme",
        "resumeix-me": "resumeixme",
        "xistes": "acudits",
        "xiste": "acudit",
        "chistes": "acudits",
        "chiste": "acudit",
        "bromes": "acudits",
        "broma": "acudit",
        "que vol dir": "que es",
        "que significa": "que es",
        "com va": "com funciona",
        "per a que serveix": "per que serveix",
        "qui ha creat": "qui va crear",
        "qui va inventar": "qui va crear",
        "qui es el creador de": "qui va crear",
        "quan es va crear": "quan va sortir",
        "de quin any es": "quan va sortir",
    }

    for original, substitut in substitucions.items():
        text = re.sub(r"(?<!\w)" + re.escape(original) + r"(?!\w)", substitut, text)

    text = " ".join(text.split())

    for cortesia in (" si us plau", " sisplau", " per favor", " gracies"):
        if text.endswith(cortesia):
            text = text[: -len(cortesia)].strip()

    return text


def extreure_temes_variants(text):
    inicial = normalitzar_variant(text)
    pendents = [inicial]
    resultat = []

    while pendents and len(resultat) < 24:
        actual = pendents.pop(0).strip()
        if not actual or actual in resultat:
            continue

        resultat.append(actual)

        for prefix in PREFIXOS:
            if actual == prefix:
                continue
            if actual.startswith(prefix + " "):
                resta = actual[len(prefix) :].strip()
                if resta and resta not in resultat and resta not in pendents:
                    pendents.append(resta)

    return resultat


def tema_principal(text):
    temes = extreure_temes_variants(text)
    if not temes:
        return normalitzar_variant(text)
    return min(temes, key=lambda tema: (len(tema.split()), len(tema)))


def generar_variants_pregunta(text):
    temes = extreure_temes_variants(text)
    variants = list(temes)
    tema = tema_principal(text)

    if len(tema) >= 2:
        for plantilla in FORMES_CANONIQUES:
            variant = plantilla.format(tema=tema)
            if variant not in variants:
                variants.append(variant)

    return variants
