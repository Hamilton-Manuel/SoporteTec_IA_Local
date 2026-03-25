import mysql.connector
from utilidades import normalizar_texto


def get_connection():
    return mysql.connector.connect(
        host="localhost",
        port=3306,
        user="root",
        password="homeland",
        database="db_soportetec_ia_local"
    )


def registrar_caso_no_resuelto(strPreguntaUsuario: str):
    objConexion = get_connection()
    objCursor = objConexion.cursor()

    strQuery = """
        INSERT INTO st_caso_no_resuelto (
            pregunta_usuario,
            pregunta_normalizada,
            categoria_sugerida,
            id_articulo_sugerido,
            nivel_confianza,
            respuesta_mostrada,
            estado_revision,
            origen
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """

    objCursor.execute(
        strQuery,
        (
            strPreguntaUsuario,
            strPreguntaUsuario.lower(),
            None,
            None,
            0.00,
            "No se encontró coincidencia suficiente",
            "pendiente",
            "chat"
        )
    )

    objConexion.commit()
    objCursor.close()
    objConexion.close()


def get_articulos_con_faqs():
    objConexion = get_connection()
    objCursor = objConexion.cursor(dictionary=True)

    strQuery = """
        SELECT
            A.id_articulo,
            A.titulo,
            A.problema_resumen,
            A.solucion_resumen,
            A.palabras_clave,
            A.prioridad,
            PF.pregunta
        FROM st_articulo AS A
        LEFT JOIN st_pregunta_frecuente AS PF
            ON PF.id_articulo = A.id_articulo
           AND PF.estado = 'activo'
        WHERE A.estado = 'activo'
        ORDER BY A.id_articulo, PF.prioridad DESC, PF.id_pregunta ASC
    """

    objCursor.execute(strQuery)
    arrResultados = objCursor.fetchall()

    objCursor.close()
    objConexion.close()

    return arrResultados


def get_sinonimos():
    objConexion = get_connection()
    objCursor = objConexion.cursor(dictionary=True)

    strQuery = """
        SELECT
            palabra_base,
            sinonimo,
            prioridad
        FROM st_sinonimo
        WHERE estado = 'activo'
        ORDER BY prioridad DESC, id_sinonimo ASC
    """

    objCursor.execute(strQuery)
    arrResultados = objCursor.fetchall()

    objCursor.close()
    objConexion.close()

    return arrResultados


def get_pasos_por_articulo(intArticuloId: int):
    objConexion = get_connection()
    objCursor = objConexion.cursor(dictionary=True)

    strQuery = """
        SELECT descripcion_paso
        FROM st_paso_solucion
        WHERE id_articulo = %s
          AND estado = 'activo'
        ORDER BY orden_paso ASC
    """

    objCursor.execute(strQuery, (intArticuloId,))
    arrResultados = objCursor.fetchall()

    objCursor.close()
    objConexion.close()

    return arrResultados

def get_articulo_por_id(intArticuloId: int):
    objConexion = get_connection()
    objCursor = objConexion.cursor(dictionary=True)

    strQuery = """
        SELECT
            id_articulo,
            titulo,
            solucion_resumen
        FROM st_articulo
        WHERE id_articulo = %s
          AND estado = 'activo'
        LIMIT 1
    """

    objCursor.execute(strQuery, (intArticuloId,))
    rTMP = objCursor.fetchone()

    objCursor.close()
    objConexion.close()

    return rTMP


def buscar_respuesta_aprendida(strPregunta: str):
    strPreguntaNorm = normalizar_texto(strPregunta)

    if not strPreguntaNorm:
        return None

    objConexion = get_connection()
    objCursor = objConexion.cursor(dictionary=True)

    strQuery = """
        SELECT
            id_caso_no_resuelto,
            pregunta_usuario,
            pregunta_normalizada,
            respuesta_aprobada,
            fecha_revision
        FROM st_caso_no_resuelto
        WHERE pregunta_normalizada = %s
          AND respuesta_aprobada IS NOT NULL
          AND respuesta_aprobada <> ''
        ORDER BY fecha_revision DESC, id_caso_no_resuelto DESC
        LIMIT 1
    """

    objCursor.execute(strQuery, (strPreguntaNorm,))
    objResultado = objCursor.fetchone()

    objCursor.close()
    objConexion.close()

    return objResultado


def guardar_respuesta_aprendida(
    strPreguntaOriginal: str,
    strRespuesta: str,
    strObservacion: str = "Respuesta enseñada desde el chat"
):
    strPreguntaOriginal = (strPreguntaOriginal or "").strip()
    strRespuesta = (strRespuesta or "").strip()
    strPreguntaNorm = normalizar_texto(strPreguntaOriginal)

    if not strPreguntaOriginal or not strPreguntaNorm or not strRespuesta:
        return {
            "ok": False,
            "mensaje": "Pregunta o respuesta inválida."
        }

    # Comentario: primero aseguro que exista el caso
    registrar_caso_no_resuelto(strPreguntaOriginal)

    objConexion = get_connection()
    objCursor = objConexion.cursor()

    try:
        strQuery = """
            UPDATE st_caso_no_resuelto
            SET respuesta_aprobada = %s,
                estado_revision = 'aprendido_directo',
                observaciones_revision = %s,
                fecha_revision = NOW()
            WHERE pregunta_normalizada = %s
            ORDER BY id_caso_no_resuelto DESC
            LIMIT 1
        """

        objCursor.execute(strQuery, (strRespuesta, strObservacion, strPreguntaNorm))
        objConexion.commit()

        return {
            "ok": True,
            "mensaje": "Respuesta aprendida correctamente."
        }

    except Exception as objError:
        objConexion.rollback()
        return {
            "ok": False,
            "mensaje": f"Error al guardar respuesta aprendida: {objError}"
        }

    finally:
        objCursor.close()
        objConexion.close()
