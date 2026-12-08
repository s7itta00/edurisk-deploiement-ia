// Page Diagnostic : formulaire -> Django (/api/diagnostic) -> API FastAPI -> resultat + simulateur
const form = document.getElementById("formulaire");
const csrf = form.querySelector("[name=csrfmiddlewaretoken]").value;
const communes = JSON.parse(document.getElementById("donnees-communes").textContent);
const $ = (id) => document.getElementById(id);
const pct = (p) => `${Math.round(p * 100)} %`;
let base = null, probaBase = 0;                    // commune de reference pour le simulateur

// --- Recherche d'une commune existante ---------------------------------------------------
const cle = (c) => `${c.commune} — ${c.province}`;
$("liste-communes").innerHTML = communes.map((c) => `<option value="${cle(c)}">`).join("");
$("recherche").addEventListener("change", (e) => {
  const c = communes.find((x) => cle(x) === e.target.value);
  if (!c) return;
  for (const k of ["region", "type_commune", "nb_primaire", "nb_college", "nb_secteurs_scolaires"]) form.elements[k].value = c[k];
  $("commune-choisie").textContent = c.nb_lycee > 0
    ? `Réalité (2011) : ${c.nb_lycee} lycée(s) dans cette commune.`
    : "Réalité (2011) : aucun lycée dans cette commune.";
  form.requestSubmit();
});

// --- Appel du serveur Django (qui, lui, appelle l'API avec la cle) ----------------------
async function diagnostiquer(commune) {
  const r = await fetch("/api/diagnostic", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
    body: JSON.stringify(commune),
  });
  const donnees = await r.json();
  if (!r.ok) throw new Error(donnees.erreur || "Erreur inattendue.");
  return donnees;
}

const lireFormulaire = () => ({
  region: form.elements.region.value, type_commune: form.elements.type_commune.value,
  nb_primaire: +form.elements.nb_primaire.value, nb_college: +form.elements.nb_college.value,
  nb_secteurs_scolaires: +form.elements.nb_secteurs_scolaires.value,
});

const couleur = (p) => (p >= 0.8 ? "var(--rouge)" : p >= 0.5 ? "var(--orange)" : "var(--vert)");

function afficher(res) {
  $("vide").hidden = true; $("plein").hidden = false;
  const j = $("jauge");
  j.style.setProperty("--p", (res.probabilite * 100).toFixed(1));
  j.style.setProperty("--c", couleur(res.probabilite));
  $("proba").textContent = pct(res.probabilite);
  $("verdict").textContent = res.sans_lycee_probable
    ? `Risque ${{ eleve: "élevé", moyen: "moyen" }[res.niveau]} : le parcours risque de s'arrêter avant le lycée.`
    : "Risque faible : profil d'une commune disposant d'un lycée.";
  $("verdict").style.color = couleur(res.probabilite);
  const max = Math.max(...res.raisons.map((r) => Math.abs(r.contribution)), 0.01);
  $("raisons").innerHTML = res.raisons.map((r) => {
    const largeur = (Math.abs(r.contribution) / max) * 50;          // demi-axe = 50 %
    const sens = r.contribution > 0 ? "plus" : "moins";
    return `<li class="${sens}" title="${r.effet}"><span>${r.libelle}</span>
      <span class="axe"><i style="width:${largeur}%"></i></span>
      <b>${r.contribution > 0 ? "+" : ""}${r.contribution.toFixed(2)}</b></li>`;
  }).join("");
  $("meta").textContent = `${res.version_modele} · requête ${res.id_requete}`;
}

function erreur(msg) { $("erreur").textContent = msg; $("erreur").hidden = !msg; }

form.addEventListener("submit", async (e) => {
  e.preventDefault(); erreur("");
  try {
    base = lireFormulaire();
    const res = await diagnostiquer(base);
    afficher(res);
    probaBase = res.probabilite;
    $("avant").textContent = pct(res.probabilite);
    $("simulateur").hidden = false;
    for (const id of ["s-col", "s-pri"]) $(id).value = 0;
    $("s-urb").checked = false;
    simuler();
  } catch (err) { erreur(err.message); }
});

// --- Simulateur : meme commune, offre modifiee -------------------------------------------
let minuterie;
async function simuler() {
  $("o-col").textContent = `+${$("s-col").value}`;
  $("o-pri").textContent = `+${$("s-pri").value}`;
  clearTimeout(minuterie);
  minuterie = setTimeout(async () => {
    const scenario = { ...base,
      nb_college: base.nb_college + +$("s-col").value,
      nb_primaire: base.nb_primaire + +$("s-pri").value,
      type_commune: $("s-urb").checked ? "Municipalite" : base.type_commune };
    try {
      const apres = await diagnostiquer(scenario);        // un seul appel : la base est deja connue
      $("apres").textContent = pct(apres.probabilite);
      $("apres").style.color = couleur(apres.probabilite);
      const d = Math.round((apres.probabilite - probaBase) * 100);
      $("delta").textContent = `${d > 0 ? "+" : ""}${d} pts`;
      $("delta").style.color = d < 0 ? "var(--vert)" : d > 0 ? "var(--rouge)" : "inherit";
    } catch (err) { erreur(err.message); }
  }, 250);
}
for (const id of ["s-col", "s-pri", "s-urb"]) $(id).addEventListener("input", simuler);
