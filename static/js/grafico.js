(() => {
    const svg = document.getElementById("grafico");
    const datos = document.getElementById("datos-grafico");
    if (!svg || !datos) return;
    const puntos = JSON.parse(datos.textContent);
    if (!puntos.length) return;
    const cursor = document.getElementById("cursor-grafico");
    const guia = document.getElementById("guia-grafico");
    const punto = document.getElementById("punto-grafico");
    const lectura = document.getElementById("lectura-grafico");
    let indice = puntos.length - 1;
    function mostrar(i) {
        indice = Math.max(0, Math.min(puntos.length - 1, i));
        const p = puntos[indice];
        cursor.setAttribute("visibility", "visible");
        guia.setAttribute("x1", p.x);
        guia.setAttribute("x2", p.x);
        punto.setAttribute("cx", p.x);
        punto.setAttribute("cy", p.y);
        const texto = p.fecha + " · " + p.valor;
        if (lectura.textContent !== texto) lectura.textContent = texto;
    }
    svg.addEventListener("pointermove", e => {
        const matriz = svg.getScreenCTM();
        if (!matriz) return;
        const pos = svg.createSVGPoint();
        pos.x = e.clientX;
        pos.y = e.clientY;
        const x = pos.matrixTransform(matriz.inverse()).x;
        mostrar(Math.round((x - 20) / 760 * (puntos.length - 1)));
    });
    svg.addEventListener("pointerdown", e => {
        if (e.pointerType === "touch") svg.setPointerCapture(e.pointerId);
    });
    svg.addEventListener("keydown", e => {
        if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
            e.preventDefault();
            mostrar(indice + (e.key === "ArrowRight" ? 1 : -1));
        } else if (e.key === "Home" || e.key === "End") {
            e.preventDefault();
            mostrar(e.key === "Home" ? 0 : puntos.length - 1);
        }
    });
    svg.addEventListener("focus", () => mostrar(indice));
    mostrar(indice);
})();

