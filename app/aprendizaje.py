from typing import Any
from db import get_connection
from utilidades import normalizar_texto
from buscador import buscar_mejor_respuesta


def registrar_bitacora(
    strTipoEvento: str,
    intReferenciaId: int | None,
    strDescripcion: str,
    strUsuarioResponsable: str | None = None
):
    objConexion = get_connection()
    objCursor = objConexion.cursor()

    strQuery = """
        INSERT INTO st_bitacora_aprendizaje (
            tipo_evento,
            referencia_id,
            descripcion,
            usuario_responsable
        ) VALUES (%s, %s, %s, %s)
    """

    objCursor.execute(
        strQuery,
        (
            strTipoEvento,
            intReferenciaId,
            strDescripcion,
            strUsuarioResponsable
        )
    )

    objConexion.commit()
    objCursor.close()
    objConexion.close()


def listar_casos_pendientes(intLimite: int = 50) -> list[dict[str, Any]]:
    objConexion = get_connection()
    objCursor = objConexion.cursor(dictionary=True)

    strQuery = """
        SELECT
            id_caso_no_resuelto,
            pregunta_usuario,
            pregunta_normalizada,
            categoria_sugerida,
            id_articulo_sugerido,
            nivel_confianza,
            respuesta_mostrada,
            estado_revision,
            fecha_registro
        FROM st_caso_no_resuelto
        WHERE estado_revision IN ('pendiente', 'en_revision')
        ORDER BY fecha_registro ASC
        LIMIT %s
    """

    objCursor.execute(strQuery, (intLimite,))
    arrResultados = objCursor.fetchall()

    objCursor.close()
    objConexion.close()

    return arrResultados


def listar_articulos(intLimite: int = 200) -> list[dict[str, Any]]:
    objConexion = get_connection()
    objCursor = objConexion.cursor(dictionary=True)

    strQuery = """
        SELECT
            A.id_articulo,
            A.titulo,
            C.nombre AS categoria,
            SC.nombre AS subcategoria,
            A.estado
        FROM st_articulo AS A
        INNER JOIN st_categoria AS C
            ON C.id_categoria = A.id_categoria
        LEFT JOIN st_subcategoria AS SC
            ON SC.id_subcategoria = A.id_subcategoria
        WHERE A.estado = 'activo'
        ORDER BY A.id_articulo ASC
        LIMIT %s
    """

    objCursor.execute(strQuery, (intLimite,))
    arrResultados = objCursor.fetchall()

    objCursor.close()
    objConexion.close()

    return arrResultados


def get_caso_no_resuelto(intCasoId: int) -> dict[str, Any] | None:
    objConexion = get_connection()
    objCursor = objConexion.cursor(dictionary=True)

    strQuery = """
        SELECT
            id_caso_no_resuelto,
            pregunta_usuario,
            pregunta_normalizada,
            categoria_sugerida,
            id_articulo_sugerido,
            nivel_confianza,
            respuesta_mostrada,
            estado_revision,
            respuesta_aprobada,
            observaciones_revision,
            fecha_registro,
            fecha_revision
        FROM st_caso_no_resuelto
        WHERE id_caso_no_resuelto = %s
        LIMIT 1
    """

    objCursor.execute(strQuery, (intCasoId,))
    rTMP = objCursor.fetchone()

    objCursor.close()
    objConexion.close()

    return rTMP


def get_articulo_por_id_admin(intArticuloId: int) -> dict[str, Any] | None:
    objConexion = get_connection()
    objCursor = objConexion.cursor(dictionary=True)

    strQuery = """
        SELECT
            id_articulo,
            titulo,
            estado
        FROM st_articulo
        WHERE id_articulo = %s
        LIMIT 1
    """

    objCursor.execute(strQuery, (intArticuloId,))
    rTMP = objCursor.fetchone()

    objCursor.close()
    objConexion.close()

    return rTMP


def sugerir_articulo_para_caso(intCasoId: int) -> dict[str, Any]:
    objCaso = get_caso_no_resuelto(intCasoId)

    if not objCaso:
        return {
            "ok": False,
            "mensaje": f"No existe el caso {intCasoId}."
        }

    objResultado = buscar_mejor_respuesta(objCaso["pregunta_usuario"])

    return {
        "ok": True,
        "caso": objCaso,
        "sugerencia": objResultado
    }


def aprender_caso_con_articulo_existente(
    intCasoId: int,
    intArticuloId: int,
    strUsuarioResponsable: str = "admin",
    intPrioridadPregunta: int = 10
) -> dict[str, Any]:
    objConexion = get_connection()
    objCursor = objConexion.cursor(dictionary=True)

    try:
        strQuery = """
            SELECT
                id_caso_no_resuelto,
                pregunta_usuario,
                estado_revision
            FROM st_caso_no_resuelto
            WHERE id_caso_no_resuelto = %s
            LIMIT 1
        """
        objCursor.execute(strQuery, (intCasoId,))
        objCaso = objCursor.fetchone()

        if not objCaso:
            return {
                "ok": False,
                "mensaje": f"No existe el caso {intCasoId}."
            }

        strQuery = """
            SELECT
                id_articulo,
                titulo,
                estado
            FROM st_articulo
            WHERE id_articulo = %s
            LIMIT 1
        """
        objCursor.execute(strQuery, (intArticuloId,))
        objArticulo = objCursor.fetchone()

        if not objArticulo:
            return {
                "ok": False,
                "mensaje": f"No existe el artículo {intArticuloId}."
            }

        if objArticulo["estado"] != "activo":
            return {
                "ok": False,
                "mensaje": f"El artículo {intArticuloId} no está activo."
            }

        strPreguntaUsuario = objCaso["pregunta_usuario"].strip()
        strPreguntaNormalizada = normalizar_texto(strPreguntaUsuario)

        strQuery = """
            SELECT
                PF.id_pregunta,
                PF.pregunta
            FROM st_pregunta_frecuente AS PF
            WHERE PF.id_articulo = %s
              AND PF.estado = 'activo'
        """
        objCursor.execute(strQuery, (intArticuloId,))
        arrPreguntas = objCursor.fetchall()

        for rTMP in arrPreguntas:
            if normalizar_texto(rTMP["pregunta"]) == strPreguntaNormalizada:
                strQuery = """
                    UPDATE st_caso_no_resuelto
                    SET id_articulo_sugerido = %s,
                        respuesta_aprobada = %s,
                        observaciones_revision = %s,
                        estado_revision = 'resuelto',
                        fecha_revision = NOW()
                    WHERE id_caso_no_resuelto = %s
                """
                objCursor.execute(
                    strQuery,
                    (
                        intArticuloId,
                        f"La consulta ya existía como pregunta frecuente del artículo '{objArticulo['titulo']}'.",
                        "Caso resuelto vinculando a artículo existente sin crear nueva pregunta.",
                        intCasoId
                    )
                )

                objConexion.commit()

                registrar_bitacora(
                    "caso_actualizado",
                    intCasoId,
                    f"El caso {intCasoId} se marcó como resuelto usando el artículo existente {intArticuloId}.",
                    strUsuarioResponsable
                )

                return {
                    "ok": True,
                    "mensaje": "El caso se resolvió con un artículo existente. La pregunta ya estaba registrada.",
                    "id_caso_no_resuelto": intCasoId,
                    "id_articulo": intArticuloId,
                    "titulo_articulo": objArticulo["titulo"]
                }

        strQuery = """
            INSERT INTO st_pregunta_frecuente (
                id_articulo,
                pregunta,
                prioridad,
                estado
            ) VALUES (%s, %s, %s, 'activo')
        """
        objCursor.execute(
            strQuery,
            (
                intArticuloId,
                strPreguntaUsuario,
                intPrioridadPregunta
            )
        )

        intPreguntaId = objCursor.lastrowid

        strQuery = """
            UPDATE st_caso_no_resuelto
            SET id_articulo_sugerido = %s,
                respuesta_aprobada = %s,
                observaciones_revision = %s,
                estado_revision = 'resuelto',
                fecha_revision = NOW()
            WHERE id_caso_no_resuelto = %s
        """
        objCursor.execute(
            strQuery,
            (
                intArticuloId,
                f"La consulta se vinculó al artículo '{objArticulo['titulo']}' y se agregó como nueva pregunta frecuente.",
                "Caso resuelto vinculando a artículo existente.",
                intCasoId
            )
        )

        objConexion.commit()

        registrar_bitacora(
            "caso_actualizado",
            intCasoId,
            f"El caso {intCasoId} se vinculó al artículo {intArticuloId} y se creó la pregunta frecuente {intPreguntaId}.",
            strUsuarioResponsable
        )

        return {
            "ok": True,
            "mensaje": "Caso aprendido con artículo existente.",
            "id_caso_no_resuelto": intCasoId,
            "id_articulo": intArticuloId,
            "titulo_articulo": objArticulo["titulo"],
            "id_pregunta": intPreguntaId
        }

    except Exception as objError:
        objConexion.rollback()
        return {
            "ok": False,
            "mensaje": f"Error al aprender el caso con artículo existente: {objError}"
        }

    finally:
        objCursor.close()
        objConexion.close()


def crear_articulo_desde_caso(
    intCasoId: int,
    intCategoriaId: int,
    intSubcategoriaId: int | None,
    strTitulo: str,
    strProblemaResumen: str,
    strDescripcionProblema: str,
    strCausaProbable: str,
    strSolucionResumen: str,
    strPalabrasClave: str,
    strNivelDificultad: str = "media",
    intTiempoEstimadoMin: int = 20,
    strRequiereReinicio: str = "no",
    strRequiereHerramientas: str = "no",
    strRequiereInternet: str = "no",
    strRiesgo: str = "bajo",
    intPrioridad: int = 5,
    arrPasos: list[str] | None = None,
    arrPreguntasExtra: list[str] | None = None,
    strUsuarioResponsable: str = "admin"
) -> dict[str, Any]:
    objConexion = get_connection()
    objCursor = objConexion.cursor(dictionary=True)

    try:
        strQuery = """
            SELECT
                id_caso_no_resuelto,
                pregunta_usuario,
                estado_revision
            FROM st_caso_no_resuelto
            WHERE id_caso_no_resuelto = %s
            LIMIT 1
        """
        objCursor.execute(strQuery, (intCasoId,))
        objCaso = objCursor.fetchone()

        if not objCaso:
            return {
                "ok": False,
                "mensaje": f"No existe el caso {intCasoId}."
            }

        strQuery = """
            INSERT INTO st_articulo (
                id_categoria,
                id_subcategoria,
                titulo,
                problema_resumen,
                descripcion_problema,
                causa_probable,
                solucion_resumen,
                palabras_clave,
                nivel_dificultad,
                tiempo_estimado_min,
                requiere_reinicio,
                requiere_herramientas,
                requiere_internet,
                riesgo,
                prioridad,
                estado,
                fuente
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'activo', 'aprendizaje')
        """
        objCursor.execute(
            strQuery,
            (
                intCategoriaId,
                intSubcategoriaId,
                strTitulo,
                strProblemaResumen,
                strDescripcionProblema,
                strCausaProbable,
                strSolucionResumen,
                strPalabrasClave,
                strNivelDificultad,
                intTiempoEstimadoMin,
                strRequiereReinicio,
                strRequiereHerramientas,
                strRequiereInternet,
                strRiesgo,
                intPrioridad
            )
        )

        intArticuloId = objCursor.lastrowid

        arrTodasPreguntas = [objCaso["pregunta_usuario"].strip()]

        if arrPreguntasExtra:
            for strPregunta in arrPreguntasExtra:
                if strPregunta and strPregunta.strip():
                    arrTodasPreguntas.append(strPregunta.strip())

        intPrioridadBase = 10
        for strPregunta in arrTodasPreguntas:
            strQuery = """
                INSERT INTO st_pregunta_frecuente (
                    id_articulo,
                    pregunta,
                    prioridad,
                    estado
                ) VALUES (%s, %s, %s, 'activo')
            """
            objCursor.execute(
                strQuery,
                (
                    intArticuloId,
                    strPregunta,
                    intPrioridadBase
                )
            )
            intPrioridadBase = max(5, intPrioridadBase - 1)

        if arrPasos:
            intOrdenPaso = 1
            for strPaso in arrPasos:
                if strPaso and strPaso.strip():
                    strQuery = """
                        INSERT INTO st_paso_solucion (
                            id_articulo,
                            orden_paso,
                            titulo_paso,
                            descripcion_paso,
                            observacion,
                            tipo_paso,
                            obligatorio,
                            estado
                        ) VALUES (%s, %s, %s, %s, %s, 'solucion', 'si', 'activo')
                    """
                    objCursor.execute(
                        strQuery,
                        (
                            intArticuloId,
                            intOrdenPaso,
                            f"Paso {intOrdenPaso}",
                            strPaso.strip(),
                            None
                        )
                    )
                    intOrdenPaso += 1

        strQuery = """
            UPDATE st_caso_no_resuelto
            SET id_articulo_sugerido = %s,
                respuesta_aprobada = %s,
                observaciones_revision = %s,
                estado_revision = 'resuelto',
                fecha_revision = NOW()
            WHERE id_caso_no_resuelto = %s
        """
        objCursor.execute(
            strQuery,
            (
                intArticuloId,
                f"Se creó el artículo nuevo '{strTitulo}' a partir del caso no resuelto.",
                "Caso resuelto creando un nuevo artículo.",
                intCasoId
            )
        )

        objConexion.commit()

        registrar_bitacora(
            "articulo_creado",
            intArticuloId,
            f"Se creó el artículo {intArticuloId} desde el caso {intCasoId}.",
            strUsuarioResponsable
        )

        return {
            "ok": True,
            "mensaje": "Se creó un nuevo artículo a partir del caso no resuelto.",
            "id_caso_no_resuelto": intCasoId,
            "id_articulo": intArticuloId,
            "titulo_articulo": strTitulo
        }

    except Exception as objError:
        objConexion.rollback()
        return {
            "ok": False,
            "mensaje": f"Error al crear artículo desde caso: {objError}"
        }

    finally:
        objCursor.close()
        objConexion.close()
def descartar_caso(
    intCasoId: int,
    strMotivo: str = "Caso descartado manualmente",
    strUsuarioResponsable: str = "admin"
) -> dict[str, Any]:
    objConexion = get_connection()
    objCursor = objConexion.cursor(dictionary=True)

    try:
        strQuery = """
            SELECT
                id_caso_no_resuelto,
                pregunta_usuario,
                estado_revision
            FROM st_caso_no_resuelto
            WHERE id_caso_no_resuelto = %s
            LIMIT 1
        """
        objCursor.execute(strQuery, (intCasoId,))
        objCaso = objCursor.fetchone()

        if not objCaso:
            return {
                "ok": False,
                "mensaje": f"No existe el caso {intCasoId}."
            }

        strQuery = """
            UPDATE st_caso_no_resuelto
            SET estado_revision = 'descartado',
                observaciones_revision = %s,
                fecha_revision = NOW()
            WHERE id_caso_no_resuelto = %s
        """
        objCursor.execute(strQuery, (strMotivo, intCasoId))
        objConexion.commit()

        registrar_bitacora(
            "caso_descartado",
            intCasoId,
            f"El caso {intCasoId} fue descartado. Motivo: {strMotivo}",
            strUsuarioResponsable
        )

        return {
            "ok": True,
            "mensaje": "Caso descartado correctamente."
        }

    except Exception as objError:
        objConexion.rollback()
        return {
            "ok": False,
            "mensaje": f"Error al descartar caso: {objError}"
        }

    finally:
        objCursor.close()
        objConexion.close()


def listar_categorias_subcategorias() -> list[dict[str, Any]]:
    objConexion = get_connection()
    objCursor = objConexion.cursor(dictionary=True)

    strQuery = """
        SELECT
            C.id_categoria,
            C.nombre AS categoria,
            SC.id_subcategoria,
            SC.nombre AS subcategoria
        FROM st_categoria AS C
        LEFT JOIN st_subcategoria AS SC
            ON SC.id_categoria = C.id_categoria
        ORDER BY C.nombre ASC, SC.nombre ASC
    """

    objCursor.execute(strQuery)
    arrResultados = objCursor.fetchall()

    objCursor.close()
    objConexion.close()

    return arrResultados       