import re
import unicodedata

arrStopWordsEs = {
    "a", "al", "algo", "como", "con", "cual", "de", "del", "el", "ella", "en",
    "es", "esta", "este", "esto", "la", "las", "lo", "los", "me", "mi", "mis",
    "no", "para", "por", "que", "se", "si", "su", "sus", "te", "tu", "un", "una",
    "uno", "y", "ya", "yo", "eso", "esa", "ese", "esto", "hacer", "hago", "hacerlo"
}


def normalizar_texto(strTexto: str) -> str:
    if not strTexto:
        return ""

    strTexto = strTexto.strip().lower()

    strTexto = unicodedata.normalize("NFD", strTexto)
    strTexto = "".join(
        c for c in strTexto if unicodedata.category(c) != "Mn"
    )

    strTexto = re.sub(r"[^a-z0-9\s]", " ", strTexto)
    strTexto = re.sub(r"\s+", " ", strTexto).strip()

    return strTexto


def tokenizar_texto(strTexto: str) -> list[str]:
    strTexto = normalizar_texto(strTexto)
    if not strTexto:
        return []

    arrTokens = strTexto.split()

    arrFiltrados = []
    for strToken in arrTokens:
        if len(strToken) <= 2:
            continue
        if strToken in arrStopWordsEs:
            continue
        arrFiltrados.append(strToken)

    return arrFiltrados