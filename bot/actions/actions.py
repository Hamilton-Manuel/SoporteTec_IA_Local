from typing import Any, Text, Dict, List
from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher
from rasa_sdk.events import SlotSet, FollowupAction
import sys
import os
import json
import re

# Comentario: agrego la carpeta app al path para importar nuestro buscador local
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "app")))

from buscador import buscar_mejor_respuesta
from db import registrar_caso_no_resuelto, get_articulo_por_id, get_pasos_por_articulo
from utilidades import normalizar_texto


def extraer_numero(strTexto: str):
    objMatch = re.search(r"\b(\d+)\b", strTexto)
    if objMatch:
        return int(objMatch.group(1))
    return None


def es_rechazo_de_opciones(strTextoNorm: str) -> bool:
    arrPatrones = [
        "ninguna",
        "ninguno",
        "ninguna respuesta",
        "ninguna opcion",
        "ninguno de estos",
        "ninguna de estas",
        "no es ninguna",
        "no es ninguno",
        "ninguna es correcta",
        "ninguno es correcto",
        "ninguna respuesta es correcta",
        "no era esa",
        "no es correcta",
    ]

    for strPatron in arrPatrones:
        if strPatron in strTextoNorm:
            return True

    return False


def es_pedir_detalle_paso(strTextoNorm: str) -> bool:
    arrPatrones = [
        "paso",
        "numero",
        "detalle",
        "explicame el",
        "explicame el numero",
        "explicame el paso",
    ]

    for strPatron in arrPatrones:
        if strPatron in strTextoNorm:
            return True

    return False

def es_seguimiento_claro(strTextoNorm: str) -> bool:
    if not strTextoNorm:
        return False

    if es_rechazo_de_opciones(strTextoNorm):
        return True

    if es_pedir_detalle_paso(strTextoNorm):
        return True

    if es_pedir_mas_detalle(strTextoNorm):
        return True

    arrPatrones = [
        "general",
        "todo el tiempo",
        "cuando la uso",
        "no funciono",
        "sigue igual",
        "aun no funciona",
        "todavia sigue",
        "aplicaciones",
        "programas",
        "desactivar",
        "deshabilitar",
        "eliminar",
        "quitar"
    ]

    for strPatron in arrPatrones:
        if strPatron in strTextoNorm:
            return True

    return False

def es_pedir_mas_detalle(strTextoNorm: str) -> bool:
    arrPatrones = [
        "como lo hago",
        "como hago eso",
        "como se hace",
        "explicamelo mejor",
        "explicame mejor",
        "ayudame con eso",
        "ayudame con ese paso",
        "como lo hag",   # Comentario: cubre typos como "hagp"
    ]

    for strPatron in arrPatrones:
        if strPatron in strTextoNorm:
            return True

    return False


class ActionBuscarSolucion(Action):
    def name(self) -> Text:
        return "action_buscar_solucion"

    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any]
    ) -> List[Dict[Text, Any]]:

        strMensaje = tracker.latest_message.get("text", "").strip()

        if not strMensaje:
            dispatcher.utter_message(text="No recibí una consulta válida.")
            return []

        objResultado = buscar_mejor_respuesta(strMensaje)

        if objResultado["tipo"] == "ok":
            strRespuesta = f"Encontré una posible solución para: {objResultado['titulo']}\n\n"
            strRespuesta += f"Resumen: {objResultado['solucion_resumen']}\n\n"

            if objResultado["pasos"]:
                strRespuesta += "Pasos sugeridos:\n"
                for intIndex, strPaso in enumerate(objResultado["pasos"], start=1):
                    strRespuesta += f"{intIndex}. {strPaso}\n"

            dispatcher.utter_message(text=strRespuesta)

            return [
                SlotSet("strUltimaConsultaOriginal", strMensaje),
                SlotSet("strUltimoArticuloId", str(objResultado["id_articulo"])),
                SlotSet("strUltimoTituloArticulo", objResultado["titulo"]),
                SlotSet("strUltimosPasosJson", json.dumps(objResultado["pasos"], ensure_ascii=False)),
                SlotSet("strUltimasOpcionesJson", ""),
                SlotSet("strUltimoPasoSolicitado", ""),
                SlotSet("boolEsperandoOpcion", False)
            ]

        if objResultado["tipo"] == "ambiguo":
            strRespuesta = "Encontré varias opciones parecidas. Indícame cuál se acerca más a tu problema:\n\n"

            for intIndex, objOpcion in enumerate(objResultado["opciones"], start=1):
                strRespuesta += f"{intIndex}. {objOpcion['titulo']}\n"

            dispatcher.utter_message(text=strRespuesta)

            return [
                SlotSet("strUltimaConsultaOriginal", strMensaje),
                SlotSet("strUltimoArticuloId", ""),
                SlotSet("strUltimoTituloArticulo", ""),
                SlotSet("strUltimosPasosJson", ""),
                SlotSet("strUltimasOpcionesJson", json.dumps(objResultado["opciones"], ensure_ascii=False)),
                SlotSet("strUltimoPasoSolicitado", ""),
                SlotSet("boolEsperandoOpcion", True)
            ]

        dispatcher.utter_message(
                text=(
                    "No encontré una solución validada para ese caso. Voy a registrar tu consulta para revisión.\n"
                    "Si quieres, también puedes enseñarme la respuesta correcta en este chat y la guardaré para la próxima vez."
                )
        )
        registrar_caso_no_resuelto(strMensaje)

        return [
            SlotSet("strUltimaConsultaOriginal", strMensaje),
            SlotSet("strUltimoArticuloId", ""),
            SlotSet("strUltimoTituloArticulo", ""),
            SlotSet("strUltimosPasosJson", ""),
            SlotSet("strUltimasOpcionesJson", ""),
            SlotSet("strUltimoPasoSolicitado", ""),
            SlotSet("boolEsperandoOpcion", False)
        ]


class ActionContinuarContexto(Action):
    def name(self) -> Text:
        return "action_continuar_contexto"

    def run(
        self,
        dispatcher: CollectingDispatcher,
        tracker: Tracker,
        domain: Dict[Text, Any]
    ) -> List[Dict[Text, Any]]:

        strMensaje = tracker.latest_message.get("text", "").strip()
        strMensajeNorm = normalizar_texto(strMensaje)

        strUltimaConsultaOriginal = tracker.get_slot("strUltimaConsultaOriginal") or ""
        strUltimoArticuloId = tracker.get_slot("strUltimoArticuloId") or ""
        strUltimoTituloArticulo = tracker.get_slot("strUltimoTituloArticulo") or ""
        strUltimosPasosJson = tracker.get_slot("strUltimosPasosJson") or ""
        strUltimasOpcionesJson = tracker.get_slot("strUltimasOpcionesJson") or ""
        strUltimoPasoSolicitado = tracker.get_slot("strUltimoPasoSolicitado") or ""
        boolEsperandoOpcion = tracker.get_slot("boolEsperandoOpcion") or False

        boolHayContextoActivo = bool(
            boolEsperandoOpcion
            or strUltimoArticuloId
            or strUltimosPasosJson
            or strUltimasOpcionesJson
        )

        boolEsSeguimientoClaro = es_seguimiento_claro(strMensajeNorm)

        # Comentario: si NO hay contexto activo y el mensaje parece seguimiento,
        # mejor avisar que no hay un caso abierto.
        if not boolHayContextoActivo and boolEsSeguimientoClaro:
            dispatcher.utter_message(
                text="No tengo un caso activo en este momento. Hazme una consulta nueva, por ejemplo: mi pc está lenta o no tengo internet."
            )
            return []

        # Comentario: si NO hay contexto activo y NO parece seguimiento,
        # tratarlo como consulta nueva.
        if not boolHayContextoActivo and not boolEsSeguimientoClaro:
            return [
                SlotSet("strUltimaConsultaOriginal", ""),
                SlotSet("strUltimoArticuloId", ""),
                SlotSet("strUltimoTituloArticulo", ""),
                SlotSet("strUltimosPasosJson", ""),
                SlotSet("strUltimasOpcionesJson", ""),
                SlotSet("strUltimoPasoSolicitado", ""),
                SlotSet("boolEsperandoOpcion", False),
                FollowupAction("action_buscar_solucion")
            ]

        # Comentario: si sí hay contexto, pero el mensaje ya no parece seguimiento,
        # entonces se toma como una nueva consulta.
        if boolHayContextoActivo and not boolEsSeguimientoClaro:
            return [
                SlotSet("strUltimaConsultaOriginal", ""),
                SlotSet("strUltimoArticuloId", ""),
                SlotSet("strUltimoTituloArticulo", ""),
                SlotSet("strUltimosPasosJson", ""),
                SlotSet("strUltimasOpcionesJson", ""),
                SlotSet("strUltimoPasoSolicitado", ""),
                SlotSet("boolEsperandoOpcion", False),
                FollowupAction("action_buscar_solucion")
            ]

        # Comentario: si el bot estaba esperando una opción de varias
        if boolEsperandoOpcion and strUltimasOpcionesJson:
            try:
                arrOpciones = json.loads(strUltimasOpcionesJson)
            except Exception:
                arrOpciones = []

            # Comentario: si el usuario dice que ninguna opción sirve
            if es_rechazo_de_opciones(strMensajeNorm):
                if strUltimaConsultaOriginal:
                    registrar_caso_no_resuelto(strUltimaConsultaOriginal)

                dispatcher.utter_message(
                    text=(
                        "Entendido. Ninguna opción coincide con tu caso. "
                        "Ya registré tu consulta original para revisión y aprendizaje.\n"
                        "Si quieres, también puedes enseñarme la respuesta correcta en este chat y la guardaré para la próxima vez."
                    )
                )

                return [
                    SlotSet("strUltimasOpcionesJson", ""),
                    SlotSet("strUltimoArticuloId", ""),
                    SlotSet("strUltimoTituloArticulo", ""),
                    SlotSet("strUltimosPasosJson", ""),
                    SlotSet("strUltimoPasoSolicitado", ""),
                    SlotSet("boolEsperandoOpcion", False)
                ]

            intNumero = extraer_numero(strMensajeNorm)

            if intNumero and 1 <= intNumero <= len(arrOpciones):
                objOpcion = arrOpciones[intNumero - 1]
                objArticulo = get_articulo_por_id(objOpcion["id_articulo"])

                if objArticulo:
                    arrPasosRaw = get_pasos_por_articulo(objArticulo["id_articulo"])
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