from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
import requests
import sys
import os

# Comentario: agrego la carpeta app al path
strRootDir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
strAppDir = os.path.join(strRootDir, "app")

if strAppDir not in sys.path:
    sys.path.append(strAppDir)

from db import guardar_respuesta_aprendida
from aprendizaje import (
    listar_casos_pendientes,
    get_caso_no_resuelto,
    sugerir_articulo_para_caso,
    listar_articulos,
    aprender_caso_con_articulo_existente,
    crear_articulo_desde_caso,
    descartar_caso,
    listar_categorias_subcategorias
)

app = Flask(__name__, template_folder="templates", static_folder="static")
app.secret_key = "soportetec_ia_local_secret"

strRasaWebhook = "http://127.0.0.1:5005/webhooks/rest/webhook"


def agrupar_categorias_subcategorias(arrFilas: list[dict]) -> dict:
    objCategorias = {}

    for rTMP in arrFilas:
        intCategoriaId = rTMP["id_categoria"]

        if intCategoriaId not in objCategorias:
            objCategorias[intCategoriaId] = {
                "id_categoria": intCategoriaId,
                "categoria": rTMP["categoria"],
                "subcategorias": []
            }

        if rTMP["id_subcategoria"]:
            objCategorias[intCategoriaId]["subcategorias"].append({
                "id_subcategoria": rTMP["id_subcategoria"],
                "subcategoria": rTMP["subcategoria"]
            })

    return objCategorias


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def api_chat():
    objData = request.get_json(force=True)

    strSender = (objData.get("sender") or "").strip()
    strMensaje = (objData.get("message") or "").strip()

    if not strSender or not strMensaje:
        return jsonify({"ok": False, "error": "Datos incompletos"}), 400

    objResponse = requests.post(
        strRasaWebhook,
        json={
            "sender": strSender,
            "message": strMensaje
        },
        timeout=60
    )

    objResponse.raise_for_status()
    arrMensajes = objResponse.json()

    return jsonify({"ok": True, "messages": arrMensajes})


@app.route("/api/ensenar", methods=["POST"])
def api_ensenar():
    objData = request.get_json(force=True)

    strPreguntaOriginal = (objData.get("pregunta_original") or "").strip()
    strRespuesta = (objData.get("respuesta") or "").strip()

    if not strPreguntaOriginal or not strRespuesta:
        return jsonify({
            "ok": False,
            "mensaje": "Falta la pregunta original o la respuesta."
        }), 400

    objResultado = guardar_respuesta_aprendida(
        strPreguntaOriginal=strPreguntaOriginal,
        strRespuesta=strRespuesta,
        strObservacion="Respuesta enseñada desde interfaz web"
    )

    if not objResultado["ok"]:
        return jsonify(objResultado), 500

    return jsonify(objResultado)


@app.route("/casos", methods=["GET"])
def casos():
    arrCasos = listar_casos_pendientes(200)
    return render_template("casos.html", arrCasos=arrCasos)


@app.route("/casos/<int:intCasoId>", methods=["GET"])
def caso_detalle(intCasoId: int):
    objCaso = get_caso_no_resuelto(intCasoId)

    if not objCaso:
        flash(f"No existe el caso {intCasoId}.", "error")
        return redirect(url_for("casos"))

    objSugerencia = sugerir_articulo_para_caso(intCasoId)
    return render_template(
        "caso_detalle.html",
        objCaso=objCaso,
        objSugerencia=objSugerencia
    )


@app.route("/casos/<int:intCasoId>/resolver-existente", methods=["GET", "POST"])
def resolver_existente(intCasoId: int):
    objCaso = get_caso_no_resuelto(intCasoId)

    if not objCaso:
        flash(f"No existe el caso {intCasoId}.", "error")
        return redirect(url_for("casos"))

    if request.method == "POST":
        try:
            intArticuloId = int(request.form.get("id_articulo", "").strip())
        except ValueError:
            flash("Artículo inválido.", "error")
            return redirect(url_for("resolver_existente", intCasoId=intCasoId))

        objResultado = aprender_caso_con_articulo_existente(
            intCasoId=intCasoId,
            intArticuloId=intArticuloId,
            strUsuarioResponsable="admin_web"
        )

        if objResultado["ok"]:
            flash(objResultado["mensaje"], "success")
            return redirect(url_for("casos"))
        else:
            flash(objResultado["mensaje"], "error")
            return redirect(url_for("resolver_existente", intCasoId=intCasoId))

    arrArticulos = listar_articulos(1000)
    return render_template(
        "resolver_existente.html",
        objCaso=objCaso,
        arrArticulos=arrArticulos
    )


@app.route("/casos/<int:intCasoId>/crear-articulo", methods=["GET", "POST"])
def crear_articulo_web(intCasoId: int):
    objCaso = get_caso_no_resuelto(intCasoId)

    if not objCaso:
        flash(f"No existe el caso {intCasoId}.", "error")
        return redirect(url_for("casos"))

    arrCategoriasSubcategorias = listar_categorias_subcategorias()
    objCategorias = agrupar_categorias_subcategorias(arrCategoriasSubcategorias)

    if request.method == "POST":
        try:
            intCategoriaId = int(request.form.get("id_categoria", "").strip())

            strSubcat = (request.form.get("id_subcategoria") or "").strip()
            intSubcategoriaId = int(strSubcat) if strSubcat else None

            strTitulo = (request.form.get("titulo") or "").strip()
            strProblemaResumen = (request.form.get("problema_resumen") or "").strip()
            strDescripcionProblema = (request.form.get("descripcion_problema") or "").strip()
            strCausaProbable = (request.form.get("causa_probable") or "").strip()
            strSolucionResumen = (request.form.get("solucion_resumen") or "").strip()
            strPalabrasClave = (request.form.get("palabras_clave") or "").strip()

            strNivelDificultad = (request.form.get("nivel_dificultad") or "media").strip()
            intTiempoEstimadoMin = int((request.form.get("tiempo_estimado_min") or "20").strip())
            strRequiereReinicio = (request.form.get("requiere_reinicio") or "no").strip()
            strRequiereHerramientas = (request.form.get("requiere_herramientas") or "no").strip()
            strRequiereInternet = (request.form.get("requiere_internet") or "no").strip()
            strRiesgo = (request.form.get("riesgo") or "bajo").strip()
            intPrioridad = int((request.form.get("prioridad") or "5").strip())

            strPasos = (request.form.get("pasos") or "").strip()
            arrPasos = [x.strip() for x in strPasos.splitlines() if x.strip()]

            strPreguntasExtra = (request.form.get("preguntas_extra") or "").strip()
            arrPreguntasExtra = [x.strip() for x in strPreguntasExtra.splitlines() if x.strip()]

        except ValueError:
            flash("Hay campos numéricos inválidos.", "error")
            return redirect(url_for("crear_articulo_web", intCasoId=intCasoId))

        objResultado = crear_articulo_desde_caso(
            intCasoId=intCasoId,
            intCategoriaId=intCategoriaId,
            intSubcategoriaId=intSubcategoriaId,
            strTitulo=strTitulo,
            strProblemaResumen=strProblemaResumen,
            strDescripcionProblema=strDescripcionProblema,
            strCausaProbable=strCausaProbable,
            strSolucionResumen=strSolucionResumen,
            strPalabrasClave=strPalabrasClave,
            strNivelDificultad=strNivelDificultad,
            intTiempoEstimadoMin=intTiempoEstimadoMin,
            strRequiereReinicio=strRequiereReinicio,
            strRequiereHerramientas=strRequiereHerramientas,
            strRequiereInternet=strRequiereInternet,
            strRiesgo=strRiesgo,
            intPrioridad=intPrioridad,
            arrPasos=arrPasos,
            arrPreguntasExtra=arrPreguntasExtra,
            strUsuarioResponsable="admin_web"
        )

        if objResultado["ok"]:
            flash(objResultado["mensaje"], "success")
            return redirect(url_for("casos"))
        else:
            flash(objResultado["mensaje"], "error")
            return redirect(url_for("crear_articulo_web", intCasoId=intCasoId))

    return render_template(
        "crear_articulo.html",
        objCaso=objCaso,
        objCategorias=objCategorias
    )


@app.route("/casos/<int:intCasoId>/descartar", methods=["POST"])
def descartar_caso_web(intCasoId: int):
    strMotivo = (request.form.get("motivo") or "Caso descartado desde interfaz web").strip()

    objResultado = descartar_caso(
        intCasoId=intCasoId,
        strMotivo=strMotivo,
        strUsuarioResponsable="admin_web"
    )

    if objResultado["ok"]:
        flash(objResultado["mensaje"], "success")
    else:
        flash(objResultado["mensaje"], "error")

    return redirect(url_for("casos"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True)