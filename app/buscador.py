from collections import defaultdict
from db import get_articulos_con_faqs, get_sinonimos, get_pasos_por_articulo
from utilidades import normalizar_texto, tokenizar_texto
from db import buscar_respuesta_aprendida


def expandir_con_sinonimos(arrTokensUsuario: list[str], arrSinonimos: list[dict]) -> set[str]:
    setExpandido = set(arrTokensUsuario)

    for rTMP in arrSinonimos:
        strBase = normalizar_texto(rTMP["palabra_base"])
        strSinonimo = normalizar_texto(rTMP["sinonimo"])

        if strSinonimo in setExpandido:
            setExpandido.add(strBase)

        if strBase in setExpandido:
            setExpandido.add(strSinonimo)

    return setExpandido


def agrupar_articulos(arrFilas: list[dict]) -> dict:
    objArticulos = {}

    for rTMP in arrFilas:
        intArticuloId = rTMP["id_articulo"]

        if intArticuloId not in objArticulos:
            objArticulos[intArticuloId] = {
                "id_articulo": intArticuloId,
                "titulo": rTMP["titulo"],
                "problema_resumen": rTMP["problema_resumen"] or "",
                "solucion_resumen": rTMP["solucion_resumen"] or "",
                "palabras_clave": rTMP["palabras_clave"] or "",
                "prioridad": rTMP["prioridad"] or 1,
                "preguntas": []
            }

        if rTMP["pregunta"]:
            objArticulos[intArticuloId]["preguntas"].append(rTMP["pregunta"])

    return objArticulos


def calcular_puntaje(strConsultaNorm: str, setTokensUsuario: set[str], objArticulo: dict) -> int:
    intPuntaje = 0

    strTituloNorm = normalizar_texto(objArticulo["titulo"])
    strResumenNorm = normalizar_texto(objArticulo["problema_resumen"])
    strPalabrasNorm = normalizar_texto(objArticulo["palabras_clave"])

    setTokensArticulo = set(tokenizar_texto(strTituloNorm))
    setTokensArticulo.update(tokenizar_texto(strResumenNorm))
    setTokensArticulo.update(tokenizar_texto(strPalabrasNorm))

    for strPregunta in objArticulo["preguntas"]:
        strPreguntaNorm = normalizar_texto(strPregunta)

        if strConsultaNorm == strPreguntaNorm:
            intPuntaje += 100

        elif strConsultaNorm in strPreguntaNorm:
            intPuntaje += 60

        elif strPreguntaNorm in strConsultaNorm:
            intPuntaje += 50

    intCoincidencias = len(setTokensUsuario.intersection(setTokensArticulo))
    intPuntaje += intCoincidencias * 8

    if strConsultaNorm in strTituloNorm:
        intPuntaje += 25

    if strConsultaNorm in strResumenNorm:
        intPuntaje += 20

    intPuntaje += int(objArticulo["prioridad"])

    return intPuntaje

def buscar_mejor_respuesta(strTextoUsuario: str):
    strConsultaNorm = normalizar_texto(strTextoUsuario)
    arrTokensUsuario = tokenizar_texto(strConsultaNorm)

    if not strConsultaNorm:
        return {
            "encontrado": False,
            "titulo": "",
            "solucion_resumen": "",
            "pasos": [],
            "tipo": "sin_texto"
        }

    # Comentario: primero reviso si ya existe una respuesta aprendida directamente
    objRespuestaAprendida = buscar_respuesta_aprendida(strTextoUsuario)
    print(f"Respuesta aprendida encontrada: {objRespuestaAprendida is not None}")

    if objRespuestaAprendida:
        print(f"Usando respuesta aprendida: {objRespuestaAprendida['respuesta_aprobada'][:50]}...")
        return {
            "encontrado": True,
            "id_articulo": 0,
            "titulo": "Respuesta aprendida",
            "solucion_resumen": objRespuestaAprendida["respuesta_aprobada"],
            "pasos": [],
            "tipo": "ok",
            "puntaje": 999
        }

    arrArticulosRaw = get_articulos_con_faqs()
    arrSinonimos = get_sinonimos()

    setTokensUsuario = expandir_con_sinonimos(arrTokensUsuario, arrSinonimos)
    objArticulos = agrupar_articulos(arrArticulosRaw)

    arrResultados = []

    for _, objArticulo in objArticulos.items():
        intPuntaje = calcular_puntaje(strConsultaNorm, setTokensUsuario, objArticulo)

        if intPuntaje > 0:
            arrResultados.append({
                "id_articulo": objArticulo["id_articulo"],
                "titulo": objArticulo["titulo"],
                "solucion_resumen": objArticulo["solucion_resumen"],
                "puntaje": intPuntaje
            })

    if not arrResultados:
        return {
            "encontrado": False,
            "titulo": "",
            "solucion_resumen": "",
            "pasos": [],
            "tipo": "sin_resultados"
        }

    arrResultados.sort(key=lambda x: (-x["puntaje"], x["id_articulo"]))

    objMejor = arrResultados[0]
    arrTop = arrResultados[:3]

    if len(arrTop) > 1 and arrTop[0]["puntaje"] - arrTop[1]["puntaje"] <= 10:
        return {
            "encontrado": False,
            "titulo": "",
            "solucion_resumen": "",
            "pasos": [],
            "tipo": "ambiguo",
            "opciones": arrTop
        }

    if objMejor["puntaje"] < 15:
        return {
            "encontrado": False,
            "titulo": "",
            "solucion_resumen": "",
            "pasos": [],
            "tipo": "baja_confianza"
        }

    arrPasosRaw = get_pasos_por_articulo(objMejor["id_articulo"])
    arrPasos = [rTMP["descripcion_paso"] for rTMP in arrPasosRaw]

    return {
        "encontrado": True,
        "id_articulo": objMejor["id_articulo"],
        "titulo": objMejor["titulo"],
        "solucion_resumen": objMejor["solucion_resumen"],
        "pasos": arrPasos,
        "tipo": "ok",
        "puntaje": objMejor["puntaje"]
    }