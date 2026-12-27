const FUENTE = "https://mindicador.cl/api";
const CLAVE = "snapshot";

function fecha(valor) {
    if (!valor || !/^\d{4}-\d{2}-\d{2}/.test(valor)) return "Sin fecha";
    return valor.slice(8, 10) + "-" + valor.slice(5, 7) + "-" + valor.slice(0, 4);
}

function numero(valor) {
    if (typeof valor !== "number" || !Number.isFinite(valor)) return "—";
    return new Intl.NumberFormat("es-CL", {minimumFractionDigits: 2, maximumFractionDigits: 2}).format(valor);
}

// El ciclo comienza a las 12:17 UTC y dura hasta el siguiente inicio.
function cicloActual(ahora = Date.now()) {
    return new Date(ahora - (12 * 60 + 17) * 60000).toISOString().slice(0, 10);
}

function valorValido(p) {
    return p && Number.isFinite(p.valor) && /^\d{4}-\d{2}-\d{2}/.test(p.fecha || "");
}

function serieValida(serie) {
    return Array.isArray(serie) && serie.filter(valorValido).length > 1;
}

async function consultar(codigo) {
    const respuesta = await fetch(FUENTE + (codigo ? "/" + codigo : ""), {
        headers: {"Accept": "application/json", "User-Agent": "EconomiaAlDia/1.0"},
        signal: AbortSignal.timeout(20000)
    });
    if (!respuesta.ok) throw new Error("Fuente HTTP " + respuesta.status);
    return respuesta.json();
}

async function actualizar(env) {
    const ciclo = cicloActual();
    const anterior = await env.DATOS.get(CLAVE, "json") || {};
    const seriesDia = {...(anterior.seriesDia || {})};
    const series = {...(anterior.series || {})};
    let resumen = anterior.resumen || {};
    let dia = anterior.dia || null;
    const fallos = [];
    if (dia !== ciclo) {
        try {
            const nuevo = await consultar("");
            if (!CODIGOS.every(c => valorValido(nuevo[c]))) throw new Error("Resumen incompleto");
            resumen = nuevo;
            dia = ciclo;
        } catch (error) {
            console.error("Fallo del resumen", String(error));
            fallos.push("resumen");
        }
    }
    if (dia === ciclo) {
        const pendientes = CODIGOS.filter(c => seriesDia[c] !== ciclo);
        for (let i = 0; i < pendientes.length; i += 4) {
            const grupo = pendientes.slice(i, i + 4);
            const resultados = await Promise.allSettled(grupo.map(c => consultar(c)));
            grupo.forEach((c, j) => {
                const r = resultados[j];
                if (r.status === "fulfilled" && serieValida(r.value?.serie)) {
                    series[c] = r.value.serie.filter(valorValido);
                    seriesDia[c] = ciclo;
                } else {
                    fallos.push(c);
                    console.error("Fallo de serie", c);
                }
            });
        }
    }
    // Una ejecución sin pendientes evita escrituras y consultas adicionales.
    const completo = dia === ciclo && CODIGOS.every(c => seriesDia[c] === ciclo);
    if (completo && anterior.cicloCompleto === ciclo) return;
    await env.DATOS.put(CLAVE, JSON.stringify({
        dia, resumen, series, seriesDia, cicloCompleto: completo ? ciclo : null,
        ultimoIntento: new Date().toISOString(), fallos
    }));
}

function estadoActual(datos) {
    const ciclo = cicloActual();
    const pendientes = CODIGOS.filter(c => datos?.seriesDia?.[c] !== ciclo);
    return {
        ciclo, resumenPendiente: datos?.dia !== ciclo, pendientes,
        ultimoIntento: datos?.ultimoIntento || null
    };
}

function htmlDetalle(html, serie) {
    const puntos = (serie || []).filter(valorValido)
        .sort((a, b) => String(a.fecha).localeCompare(String(b.fecha)));
    if (!puntos.length) return html.replace("__VALOR__", "—").replace("__FECHA__", "Sin fecha")
        .replace("__PUNTOS__", "").replace('"__GRAFICO__"', "[]")
        .replace("<tr><td>__FILA_FECHA__</td><td>__FILA_VALOR__</td></tr>", "");
    const valores = puntos.map(p => p.valor);
    const min = Math.min(...valores), rango = Math.max(...valores) - min || 1;
    const grafico = puntos.map((p, i) => ({
        x: Math.round((20 + i * 760 / Math.max(1, puntos.length - 1)) * 100) / 100,
        y: Math.round((180 - (p.valor - min) * 150 / rango) * 100) / 100,
        fecha: fecha(p.fecha), valor: numero(p.valor)
    }));
    const ultimo = puntos[puntos.length - 1];
    const filas = [...puntos].reverse().map(p =>
        "<tr><td>" + fecha(p.fecha) + "</td><td>" + numero(p.valor) + "</td></tr>").join("");
    return html.replace("__VALOR__", numero(ultimo.valor)).replace("__FECHA__", fecha(ultimo.fecha))
        .replace("__PUNTOS__", grafico.map(p => p.x + "," + p.y).join(" "))
        .replace('"__GRAFICO__"', JSON.stringify(grafico).replace(/</g, "\\u003c"))
        .replace("<tr><td>__FILA_FECHA__</td><td>__FILA_VALOR__</td></tr>", filas);
}

async function responder(request, env) {
        const ruta = new URL(request.url).pathname;
        // Archivo publico de verificacion de Google Search Console.
        if (ruta === "/google60668a425c741f2f.html") {
            return new Response("google-site-verification: google60668a425c741f2f.html", {
                headers: {"Content-Type": "text/html; charset=utf-8"}
            });
        }
        if (ASSETS[ruta] !== undefined) {
            return new Response(ASSETS[ruta], {headers: {
                "Content-Type": ruta.endsWith(".css") ? "text/css; charset=utf-8" : "text/javascript; charset=utf-8",
                "Cache-Control": "public, max-age=3600"
            }});
        }
        if (PAGINAS[ruta] === undefined) {
            if (PAGINAS[ruta + "/"] !== undefined) return Response.redirect(new URL(ruta + "/", request.url), 308);
            return new Response("Página no encontrada", {status: 404});
        }
        if (ruta === "/robots.txt" || ruta === "/sitemap.xml") {
            return new Response(PAGINAS[ruta], {headers: {
                "Content-Type": ruta.endsWith(".xml") ? "application/xml; charset=utf-8" : "text/plain; charset=utf-8"
            }});
        }
        let datos = null;
        try {
            datos = await env.DATOS.get(CLAVE, "json");
        } catch (error) {
            console.error("Lectura de KV no disponible", String(error));
        }
        const estado = estadoActual(datos);
        if (ruta === "/estado.json") {
            return Response.json({
                ciclo: estado.ciclo, ultimoIntento: estado.ultimoIntento,
                ultimaActualizacion: datos?.dia || null,
                resumenPendiente: estado.resumenPendiente, seriesPendientes: estado.pendientes,
                reintento: "Cada 3 horas hasta completar el ciclo"
            }, {headers: {"Cache-Control": "no-store"}});
        }
        if (ruta === "/estado/") {
            const fechaIntento = estado.ultimoIntento && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(estado.ultimoIntento)
                ? fecha(estado.ultimoIntento) + " " + estado.ultimoIntento.slice(11, 16) + " UTC" : "Sin registro";
            const completo = !estado.resumenPendiente && estado.pendientes.length === 0;
            const contenido = "<p><strong>" + (completo ? "Ciclo completo" : "Actualización pendiente") + "</strong></p>"
                + "<p>Ciclo: " + fecha(estado.ciclo) + "</p>"
                + "<p>Último intento: " + fechaIntento + "</p>"
                + "<p>Último resumen guardado: " + fecha(datos?.dia) + "</p>"
                + "<p>Series pendientes: " + estado.pendientes.length + " de " + CODIGOS.length + "</p>"
                + (completo ? "<p>La siguiente consulta comienza a las 12:17 UTC.</p>" :
                    "<p>Cloudflare volverá a intentar las consultas pendientes cada 3 horas.</p>");
            return new Response(PAGINAS[ruta].replace("__ESTADO_SERVICIO__", contenido)
                .replace(/(<span data-year>).*?(<\/span>)/, "$1" + new Date().getUTCFullYear() + "$2"), {
                headers: {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store"}
            });
        }
        let html = PAGINAS[ruta].replace(/(<span data-year>).*?(<\/span>)/, "$1" + new Date().getUTCFullYear() + "$2");
        const detalle = ruta.match(/^\/indicador\/([^/]+)\/$/);
        const pendiente = estado.resumenPendiente || (detalle ? estado.pendientes.includes(detalle[1]) : estado.pendientes.length > 0);
        const aviso = !datos ? "Los datos no están disponibles temporalmente. Se reintentará la consulta." :
            pendiente ? "Actualización pendiente de algunas series. Se muestran los últimos datos guardados y se reintentará cada 3 horas." : "";
        html = html.replace("__ESTADO__", aviso ? '<p class="notice" role="status">' + aviso + "</p>" : "");
        if (detalle) {
            html = htmlDetalle(html, datos?.series?.[detalle[1]]);
        } else {
            for (const codigo of CODIGOS) {
                const punto = datos?.resumen?.[codigo];
                html = html.replaceAll("__VALOR_" + codigo + "__", numero(punto?.valor))
                    .replaceAll("__FECHA_" + codigo + "__", fecha(punto?.fecha));
            }
        }
        return new Response(html, {headers: {
            "Content-Type": "text/html; charset=utf-8",
            "Cache-Control": "public, max-age=300",
            "X-Content-Type-Options": "nosniff"
        }});
}

export default {
    async scheduled(controller, env, ctx) {
        ctx.waitUntil(actualizar(env));
    },
    async fetch(request, env) {
        const url = new URL(request.url);
        if (url.protocol === "http:") {
            url.protocol = "https:";
            return Response.redirect(url.toString(), 308);
        }
        const response = await responder(request, env);
        const headers = new Headers(response.headers);
        headers.set("Strict-Transport-Security", "max-age=31536000");
        headers.set("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self' mailto:");
        headers.set("Referrer-Policy", "strict-origin-when-cross-origin");
        headers.set("X-Frame-Options", "DENY");
        headers.set("X-Content-Type-Options", "nosniff");
        return new Response(response.body, {status: response.status, statusText: response.statusText, headers});
    }
};
