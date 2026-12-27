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

async function actualizar(env) {
    const hoy = new Date().toISOString().slice(0, 10);
    const anterior = await env.DATOS.get(CLAVE, "json");
    if (anterior?.dia === hoy) return;
    async function consultar(codigo) {
        const respuesta = await fetch(FUENTE + (codigo ? "/" + codigo : ""), {
            headers: {"Accept": "application/json", "User-Agent": "IndicadoresChile/1.0"},
            signal: AbortSignal.timeout(15000)
        });
        if (!respuesta.ok) throw new Error("Fuente HTTP " + respuesta.status);
        return respuesta.json();
    }
    const resumen = await consultar("");
    const series = {};
    for (let i = 0; i < CODIGOS.length; i += 4) {
        const grupo = CODIGOS.slice(i, i + 4);
        const resultados = await Promise.allSettled(grupo.map(c => consultar(c)));
        grupo.forEach((c, j) => {
            const resultado = resultados[j];
            series[c] = resultado.status === "fulfilled" && Array.isArray(resultado.value.serie) && resultado.value.serie.length
                ? resultado.value.serie : anterior?.series?.[c] || (resumen[c] ? [resumen[c]] : []);
        });
    }
    await env.DATOS.put(CLAVE, JSON.stringify({dia: hoy, resumen, series}));
}

function htmlDetalle(html, serie) {
    const puntos = (serie || []).filter(p => typeof p.valor === "number" && Number.isFinite(p.valor))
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

export default {
    async scheduled(controller, env, ctx) {
        ctx.waitUntil(actualizar(env));
    },
    async fetch(request, env) {
        const ruta = new URL(request.url).pathname;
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
        const datos = await env.DATOS.get(CLAVE, "json");
        let html = PAGINAS[ruta];
        const hoy = new Date().toISOString().slice(0, 10);
        const aviso = !datos ? "No hay datos disponibles todavía." :
            datos.dia !== hoy ? "Se muestra la última actualización guardada (" + fecha(datos.dia) + ")." : "";
        html = html.replace("__ESTADO__", aviso ? '<p class="notice">' + aviso + "</p>" : "");
        const detalle = ruta.match(/^\/indicador\/([^/]+)\/$/);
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
};

