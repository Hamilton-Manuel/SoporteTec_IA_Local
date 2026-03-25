from aprendizaje import (
    listar_casos_pendientes,
    listar_articulos,
    sugerir_articulo_para_caso,
    aprender_caso_con_articulo_existente,
    crear_articulo_desde_caso,
)
from db import get_connection


def descartar_caso(intCasoId: int, strMotivo: str = "Caso descartado manualmente"):
    objConexion = get_connection()
    objCursor = objConexion.cursor()

    strQuery = """
        UPDATE st_caso_no_resuelto
        SET estado_revision = 'descartado',
            observaciones_revision = %s,
            fecha_revision = NOW()
        WHERE id_caso_no_resuelto = %s
    """

    objCursor.execute(strQuery, (strMotivo, intCasoId))
    objConexion.commit()

    objCursor.close()
    objConexion.close()


def mostrar_casos():
    arrCasos = listar_casos_pendientes()

    if not arrCasos:
        print("\nNo hay casos pendientes.\n")
        return

    print("\n=== CASOS PENDIENTES ===")
    for rTMP in arrCasos:
        print(f"[{rTMP['id_caso_no_resuelto']}] {rTMP['pregunta_usuario']} | {rTMP['estado_revision']}")
    print("")


def mostrar_articulos():
    arrArticulos = listar_articulos(500)

    print("\n=== ARTÍCULOS ACTIVOS ===")
    for rTMP in arrArticulos:
        print(f"[{rTMP['id_articulo']}] {rTMP['titulo']} | {rTMP['categoria']} | {rTMP['subcategoria']}")
    print("")


def mostrar_sugerencia():
    try:
        intCasoId = int(input("Ingresa el ID del caso: ").strip())
    except ValueError:
        print("ID inválido.\n")
        return

    objResultado = sugerir_articulo_para_caso(intCasoId)
    print("\n=== SUGERENCIA ===")
    print(objResultado)
    print("")


def vincular_caso_existente():
    try:
        intCasoId = int(input("ID del caso: ").strip())
        intArticuloId = int(input("ID del artículo existente: ").strip())
    except ValueError:
        print("IDs inválidos.\n")
        return

    objResultado = aprender_caso_con_articulo_existente(
        intCasoId=intCasoId,
        intArticuloId=intArticuloId,
        strUsuarioResponsable="admin"
    )

    print("\n=== RESULTADO ===")
    print(objResultado)
    print("")


def crear_articulo_desde_menu():
    try:
        intCasoId = int(input("ID del caso: ").strip())
        intCategoriaId = int(input("ID categoría: ").strip())

        strSubcat = input("ID subcategoría (vacío si no aplica): ").strip()
        intSubcategoriaId = int(strSubcat) if strSubcat else None

        strTitulo = input("Título del artículo: ").strip()
        strProblemaResumen = input("Problema resumen: ").strip()
        strDescripcionProblema = input("Descripción del problema: ").strip()
        strCausaProbable = input("Causa probable: ").strip()
        strSolucionResumen = input("Solución resumen: ").strip()
        strPalabrasClave = input("Palabras clave (separadas por coma): ").strip()

        strNivelDificultad = input("Nivel dificultad [baja/media/alta] (default media): ").strip() or "media"
        strTiempo = input("Tiempo estimado en minutos (default 20): ").strip()
        intTiempoEstimadoMin = int(strTiempo) if strTiempo else 20

        strRequiereReinicio = input("¿Requiere reinicio? [si/no] (default no): ").strip() or "no"
        strRequiereHerramientas = input("¿Requiere herramientas? [si/no] (default no): ").strip() or "no"
        strRequiereInternet = input("¿Requiere internet? [si/no] (default no): ").strip() or "no"
        strRiesgo = input("Riesgo [bajo/medio/alto] (default bajo): ").strip() or "bajo"

        strPrioridad = input("Prioridad (default 5): ").strip()
        intPrioridad = int(strPrioridad) if strPrioridad else 5

        print("\nIngresa pasos. Escribe FIN para terminar.")
        arrPasos = []
        while True:
            strPaso = input(f"Paso {len(arrPasos)+1}: ").strip()
            if strPaso.upper() == "FIN":
                break
            if strPaso:
                arrPasos.append(strPaso)

        print("\nIngresa preguntas extra. Escribe FIN para terminar.")
        arrPreguntasExtra = []
        while True:
            strPregunta = input(f"Pregunta extra {len(arrPreguntasExtra)+1}: ").strip()
            if strPregunta.upper() == "FIN":
                break
            if strPregunta:
                arrPreguntasExtra.append(strPregunta)

    except ValueError:
        print("Dato numérico inválido.\n")
        return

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
        strUsuarioResponsable="admin"
    )

    print("\n=== RESULTADO ===")
    print(objResultado)
    print("")


def descartar_caso_menu():
    try:
        intCasoId = int(input("ID del caso a descartar: ").strip())
    except ValueError:
        print("ID inválido.\n")
        return

    strMotivo = input("Motivo del descarte: ").strip() or "Caso descartado manualmente"
    descartar_caso(intCasoId, strMotivo)
    print("Caso descartado.\n")


def mostrar_menu():
    print("======================================")
    print("  SoporteTec IA Local - Aprendizaje")
    print("======================================")
    print("1. Ver casos pendientes")
    print("2. Ver artículos activos")
    print("3. Sugerir artículo para un caso")
    print("4. Vincular caso a artículo existente")
    print("5. Crear artículo nuevo desde caso")
    print("6. Descartar caso")
    print("0. Salir")
    print("")


if __name__ == "__main__":
    while True:
        mostrar_menu()
        strOpcion = input("Selecciona una opción: ").strip()

        if strOpcion == "1":
            mostrar_casos()
        elif strOpcion == "2":
            mostrar_articulos()
        elif strOpcion == "3":
            mostrar_sugerencia()
        elif strOpcion == "4":
            vincular_caso_existente()
        elif strOpcion == "5":
            crear_articulo_desde_menu()
        elif strOpcion == "6":
            descartar_caso_menu()
        elif strOpcion == "0":
            print("Saliendo...")
            break
        else:
            print("Opción no válida.\n")