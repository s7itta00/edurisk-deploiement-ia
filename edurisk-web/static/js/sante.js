// Indicateur d'etat de l'API dans l'en-tete (vert = modele charge)
(async () => {
  const el = document.getElementById("sante");
  try {
    const r = await fetch("/api/sante");
    const ok = (await r.json()).ok;
    el.classList.add(ok ? "ok" : "ko");
    el.querySelector("span").textContent = ok ? "API en ligne" : "API indisponible";
  } catch {
    el.classList.add("ko");
    el.querySelector("span").textContent = "API indisponible";
  }
})();
