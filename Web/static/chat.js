const objChatForm = document.getElementById("chatForm");
const objTxtMensaje = document.getElementById("txtMensaje");
const objChatMessages = document.getElementById("chatMessages");
const objBtnMic = document.getElementById("btnMic");
const objBtnVoice = document.getElementById("btnVoice");
const objLblEstadoVoz = document.getElementById("lblEstadoVoz");
const objBtnNuevaConversacion = document.getElementById("btnNuevaConversacion");
const objChatHistoryList = document.getElementById("chatHistoryList");

const strVoiceEnabledKey = "soportetec_voice_enabled";
const strSessionsKey = "soportetec_chat_sessions";
const strCurrentSessionKey = "soportetec_current_session_id";
const objTeachBanner = document.getElementById("teachBanner");
const objTeachBannerText = document.getElementById("teachBannerText");
const objBtnCancelarEnsenanza = document.getElementById("btnCancelarEnsenanza");

let objModoEnsenanza = {
    activo: false,
    preguntaOriginal: ""
};

let boolVoiceEnabled = localStorage.getItem(strVoiceEnabledKey);
boolVoiceEnabled = boolVoiceEnabled === null ? true : boolVoiceEnabled === "true";

let objRecognition = null;
let boolGrabando = false;
let arrSesiones = [];
let strSesionActualId = null;

function generarIdSesion() {
    return "web_" + Date.now() + "_" + Math.floor(Math.random() * 100000);
}

function actualizarEstadoVoz(strTexto) {
    objLblEstadoVoz.textContent = strTexto;
}

function actualizarBotonVoz() {
    if (boolVoiceEnabled) {
        objBtnVoice.classList.add("active");
        objBtnVoice.textContent = "🔊 Voz activada";
    } else {
        objBtnVoice.classList.remove("active");
        objBtnVoice.textContent = "🔇 Voz desactivada";
    }
}

function hablarTexto(strTexto) {
    if (!boolVoiceEnabled) {
        return;
    }

    if (!("speechSynthesis" in window)) {
        return;
    }

    window.speechSynthesis.cancel();

    const objUtterance = new SpeechSynthesisUtterance(strTexto);
    objUtterance.lang = "es-ES";
    objUtterance.rate = 1;
    objUtterance.pitch = 1;

    window.speechSynthesis.speak(objUtterance);
}

function cargarSesiones() {
    const strRaw = localStorage.getItem(strSessionsKey);

    if (!strRaw) {
        arrSesiones = [];
        return;
    }

    try {
        arrSesiones = JSON.parse(strRaw) || [];
    } catch (objError) {
        arrSesiones = [];
    }
}

function guardarSesiones() {
    localStorage.setItem(strSessionsKey, JSON.stringify(arrSesiones));
}

function obtenerSesionActual() {
    return arrSesiones.find(objSesion => objSesion.id === strSesionActualId) || null;
}

function crearNuevaSesion(boolSaludar = true) {
    const strNuevaId = generarIdSesion();

    const objSesion = {
        id: strNuevaId,
        titulo: "Nueva conversación",
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        messages: []
    };

    arrSesiones.unshift(objSesion);
    strSesionActualId = strNuevaId;

    guardarSesiones();
    localStorage.setItem(strCurrentSessionKey, strSesionActualId);

    if (boolSaludar) {
        agregarMensajeASesion("Hola, soy tu asistente local de soporte técnico. ¿Qué problema tienes con tu equipo?", "bot", false);
    }

    renderizarHistorial();
    renderizarSesionActual();
}

function inicializarSesiones() {
    cargarSesiones();

    strSesionActualId = localStorage.getItem(strCurrentSessionKey);

    if (!arrSesiones.length) {
        crearNuevaSesion(true);
        return;
    }

    const objSesion = arrSesiones.find(objItem => objItem.id === strSesionActualId);

    if (!objSesion) {
        strSesionActualId = arrSesiones[0].id;
        localStorage.setItem(strCurrentSessionKey, strSesionActualId);
    }

    renderizarHistorial();
    renderizarSesionActual();
}

function formatearFecha(strFecha) {
    const objFecha = new Date(strFecha);
    return objFecha.toLocaleString();
}

function renderizarHistorial() {
    objChatHistoryList.innerHTML = "";

    const arrOrdenadas = [...arrSesiones].sort((a, b) => {
        return new Date(b.updated_at) - new Date(a.updated_at);
    });

    arrOrdenadas.forEach((objSesion) => {
        const objItem = document.createElement("div");
        objItem.className = "history-item" + (objSesion.id === strSesionActualId ? " active" : "");

        const objTitulo = document.createElement("div");
        objTitulo.className = "history-title";
        objTitulo.textContent = objSesion.titulo || "Conversación sin título";

        const objFecha = document.createElement("div");
        objFecha.className = "history-date";
        objFecha.textContent = formatearFecha(objSesion.updated_at);

        objItem.appendChild(objTitulo);
        objItem.appendChild(objFecha);

        objItem.addEventListener("click", function () {
            strSesionActualId = objSesion.id;
            localStorage.setItem(strCurrentSessionKey, strSesionActualId);
            renderizarHistorial();
            renderizarSesionActual();
        });

        objChatHistoryList.appendChild(objItem);
    });
}

function renderizarSesionActual() {
    objChatMessages.innerHTML = "";

    const objSesion = obtenerSesionActual();

    if (!objSesion) {
        return;
    }

    objSesion.messages.forEach((objMensaje) => {
        appendMessageToUI(objMensaje.text, objMensaje.type);
    });
}

function appendMessageToUI(strTexto, strTipo) {
    const objDiv = document.createElement("div");
    objDiv.className = `message ${strTipo}`;
    objDiv.textContent = strTexto;
    objChatMessages.appendChild(objDiv);
    objChatMessages.scrollTop = objChatMessages.scrollHeight;
}

function actualizarTituloSesion(objSesion) {
    if (!objSesion) {
        return;
    }

    const objPrimerUsuario = objSesion.messages.find(objMsg => objMsg.type === "user");

    if (objPrimerUsuario) {
        objSesion.titulo = objPrimerUsuario.text.length > 45
            ? objPrimerUsuario.text.substring(0, 45) + "..."
            : objPrimerUsuario.text;
    }
}

function agregarMensajeASesion(strTexto, strTipo, boolRenderizar = true) {
    const objSesion = obtenerSesionActual();

    if (!objSesion) {
        return;
    }

    objSesion.messages.push({
        type: strTipo,
        text: strTexto,
        ts: new Date().toISOString()
    });

    objSesion.updated_at = new Date().toISOString();
    actualizarTituloSesion(objSesion);
    guardarSesiones();

    if (boolRenderizar) {
        appendMessageToUI(strTexto, strTipo);
        renderizarHistorial();
    }
}

function getSenderId() {
    const objSesion = obtenerSesionActual();
    return objSesion ? objSesion.id : generarIdSesion();
}

async function enviarMensaje(strMensaje) {
    agregarMensajeASesion(strMensaje, "user", true);

    try {
        const objResponse = await fetch("/api/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                sender: getSenderId(),
                message: strMensaje
            })
        });

        const objData = await objResponse.json();

        if (!objData.ok) {
            const strError = "Ocurrió un error al consultar el asistente.";
            agregarMensajeASesion(strError, "bot", true);
            hablarTexto(strError);
            return;
        }

        if (!objData.messages || objData.messages.length === 0) {
            const strSinRespuesta = "No recibí respuesta del asistente.";
            agregarMensajeASesion(strSinRespuesta, "bot", true);
            hablarTexto(strSinRespuesta);
            return;
        }

        let strTextoCompletoBot = "";

        objData.messages.forEach((objMensaje) => {
            if (objMensaje.text) {
                agregarMensajeASesion(objMensaje.text, "bot", true);
                strTextoCompletoBot += objMensaje.text + " ";
            } else {
                agregarMensajeASesion("[Respuesta no textual recibida]", "bot", true);
            }
        });
        if (
            strTextoCompletoBot.toLowerCase().includes("puedes enseñarme la respuesta correcta")
            || strTextoCompletoBot.toLowerCase().includes("la guardaré para la próxima vez")
            || strTextoCompletoBot.toLowerCase().includes("la guardare para la proxima vez")
        ) {
            const strPreguntaBase = obtenerPreguntaOriginalParaEnsenanza(strMensaje);
            activarModoEnsenanza(strPreguntaBase);
        }

        if (strTextoCompletoBot.trim() !== "") {
            hablarTexto(strTextoCompletoBot.trim());
        }

    } catch (objError) {
        const strFallo = "No fue posible conectarse con el asistente local.";
        agregarMensajeASesion(strFallo, "bot", true);
        hablarTexto(strFallo);
    }
}

function inicializarReconocimiento() {
    const SpeechRecognitionAPI = window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognitionAPI) {
        objBtnMic.disabled = true;
        actualizarEstadoVoz("Tu navegador no soporta reconocimiento de voz");
        return;
    }

    objRecognition = new SpeechRecognitionAPI();
    objRecognition.lang = "es-ES";
    objRecognition.interimResults = false;
    objRecognition.maxAlternatives = 1;
    objRecognition.continuous = true;

    objRecognition.onstart = function () {
        boolGrabando = true;
        objBtnMic.classList.add("recording");
        objBtnMic.textContent = "⏺️ Escuchando...";
        actualizarEstadoVoz("Escuchando por micrófono...");
    };

    objRecognition.onend = function () {
        boolGrabando = false;
        objBtnMic.classList.remove("recording");
        objBtnMic.textContent = "🎤 Hablar";
        actualizarEstadoVoz("Listo");
    };

    objRecognition.onerror = function (event) {
        boolGrabando = false;
        objBtnMic.classList.remove("recording");
        objBtnMic.textContent = "🎤 Hablar";

        if (event.error === "not-allowed") {
            actualizarEstadoVoz("Permiso de micrófono denegado");
        } else if (event.error === "no-speech") {
            actualizarEstadoVoz("No detecté voz");
        } else {
            actualizarEstadoVoz("Error de reconocimiento: " + event.error);
        }
    };

    objRecognition.onresult = async function (event) {
        const strTranscript = event.results[0][0].transcript.trim();

        if (strTranscript !== "") {
            objTxtMensaje.value = strTranscript;
            await enviarMensaje(strTranscript);
            objTxtMensaje.value = "";
        }
    };
}
function activarModoEnsenanza(strPreguntaOriginal) {
    objModoEnsenanza.activo = true;
    objModoEnsenanza.preguntaOriginal = strPreguntaOriginal;
    objTeachBanner.style.display = "flex";
    objTeachBannerText.textContent =
        "Escribe la respuesta que quieres enseñarle al asistente para: \"" + strPreguntaOriginal + "\"";
}

function desactivarModoEnsenanza() {
    objModoEnsenanza.activo = false;
    objModoEnsenanza.preguntaOriginal = "";
    objTeachBanner.style.display = "none";
    objTeachBannerText.textContent = "";
}
async function enviarEnsenanza(strRespuesta) {
    agregarMensajeASesion(strRespuesta, "user", true);

    try {
        const objResponse = await fetch("/api/ensenar", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                pregunta_original: objModoEnsenanza.preguntaOriginal,
                respuesta: strRespuesta
            })
        });

        const objData = await objResponse.json();

        if (!objData.ok) {
            const strError = "No pude guardar esa enseñanza.";
            agregarMensajeASesion(strError, "bot", true);
            hablarTexto(strError);
            return;
        }

        const strConfirmacion = "Gracias. Ya aprendí una respuesta para esa consulta y la usaré la próxima vez.";
        agregarMensajeASesion(strConfirmacion, "bot", true);
        hablarTexto(strConfirmacion);

        desactivarModoEnsenanza();

    } catch (objError) {
        const strError = "Ocurrió un error al guardar la respuesta enseñada.";
        agregarMensajeASesion(strError, "bot", true);
        hablarTexto(strError);
    }
}
function esMensajeMetaAprendizaje(strTexto) {
    const strTmp = (strTexto || "").toLowerCase().trim();

    if (!strTmp) {
        return true;
    }

    const arrExactos = [
        "ninguna",
        "ninguna es correcta",
        "ninguna respuesta es correcta",
        "ninguna opcion",
        "ninguna opción",
        "opcion 1",
        "opcion 2",
        "opcion 3",
        "opción 1",
        "opción 2",
        "opción 3",
        "paso 1",
        "paso 2",
        "paso 3",
        "paso 4",
        "paso 5",
        "gracias",
        "si",
        "sí",
        "no"
    ];

    if (arrExactos.includes(strTmp)) {
        return true;
    }

    if (strTmp.startsWith("opcion ")) return true;
    if (strTmp.startsWith("opción ")) return true;
    if (strTmp.startsWith("paso ")) return true;
    if (strTmp.startsWith("explicame el paso ")) return true;
    if (strTmp.startsWith("explícame el paso ")) return true;

    return false;
}


function obtenerPreguntaOriginalParaEnsenanza(strMensajeActual) {
    const objSesion = obtenerSesionActual();

    if (!objSesion || !objSesion.messages || !objSesion.messages.length) {
        return strMensajeActual;
    }

    const strActual = (strMensajeActual || "").trim();

    if (!esMensajeMetaAprendizaje(strActual)) {
        return strActual;
    }

    for (let intI = objSesion.messages.length - 2; intI >= 0; intI--) {
        const objMsg = objSesion.messages[intI];

        if (objMsg.type !== "user") {
            continue;
        }

        if (!esMensajeMetaAprendizaje(objMsg.text)) {
            return objMsg.text;
        }
    }

    return strMensajeActual;
}

objChatForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    const strMensaje = objTxtMensaje.value.trim();

    if (!strMensaje) {
        return;
    }

    objTxtMensaje.value = "";

    if (objModoEnsenanza.activo) {
        await enviarEnsenanza(strMensaje);
    } else {
        await enviarMensaje(strMensaje);
    }
});

objBtnCancelarEnsenanza.addEventListener("click", function () {
    desactivarModoEnsenanza();
});
objBtnMic.addEventListener("click", function () {
    if (!objRecognition) {
        actualizarEstadoVoz("Reconocimiento no disponible");
        return;
    }

    if (boolGrabando) {
        objRecognition.stop();
        return;
    }

    try {
        objRecognition.start();
    } catch (objError) {
        actualizarEstadoVoz("No pude iniciar el micrófono");
    }
});

objBtnVoice.addEventListener("click", function () {
    boolVoiceEnabled = !boolVoiceEnabled;
    localStorage.setItem(strVoiceEnabledKey, String(boolVoiceEnabled));
    actualizarBotonVoz();

    if (!boolVoiceEnabled && "speechSynthesis" in window) {
        window.speechSynthesis.cancel();
    }
});

objBtnNuevaConversacion.addEventListener("click", function () {
    crearNuevaSesion(true);
    hablarTexto("Hola, soy tu asistente local de soporte técnico. ¿Qué problema tienes con tu equipo?");
});

actualizarBotonVoz();
inicializarReconocimiento();
inicializarSesiones();