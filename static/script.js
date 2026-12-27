// Scripts communs à toutes les pages : menu mobile et lightbox de la galerie.

// === MENU MOBILE ===
// Le menu est déjà dans la page (include Jinja). La classe « js » sur <html> permet au
// CSS de le replier sur mobile : sans JavaScript, il reste simplement déplié.
document.documentElement.classList.add("js");

document.addEventListener("DOMContentLoaded", () => {
  const bouton = document.querySelector(".nav-bouton");
  const entete = document.querySelector(".entete");
  if (!bouton || !entete) return;

  bouton.addEventListener("click", () => {
    const ouvert = entete.classList.toggle("ouvert");
    bouton.setAttribute("aria-expanded", String(ouvert));
    bouton.setAttribute("aria-label", ouvert ? "Fermer le menu" : "Ouvrir le menu");
  });
});

// === APPARITIONS ET LUMIÈRE ===
document.addEventListener("DOMContentLoaded", () => {
  // Les cartes de services s'éclairent sous le doigt ou le pointeur.
  document.querySelectorAll(".ligne").forEach((a) => {
    const eclaire = (e) => {
      const r = a.getBoundingClientRect();
      a.style.setProperty("--x", `${e.clientX - r.left}px`);
      a.style.setProperty("--y", `${e.clientY - r.top}px`);
    };
    a.addEventListener("pointermove", (e) => {
      eclaire(e);
      if (e.pointerType !== "mouse" || !document.documentElement.classList.contains("anime")) return;
      const r = a.getBoundingClientRect();
      a.style.setProperty("--ry", `${((e.clientX - r.left) / r.width - .5) * 8}deg`);
      a.style.setProperty("--rx", `${((e.clientY - r.top) / r.height - .5) * -8}deg`);
    });
    a.addEventListener("pointerleave", () => { a.style.removeProperty("--rx"); a.style.removeProperty("--ry"); });
    a.addEventListener("pointerdown", (e) => {
      eclaire(e);
      a.classList.add("touche");
      if (!document.documentElement.classList.contains("anime") || !a.closest(".cases")) return;
      const onde = document.createElement("i");
      onde.className = "onde";
      onde.style.left = a.style.getPropertyValue("--x");
      onde.style.top = a.style.getPropertyValue("--y");
      a.append(onde);
      setTimeout(() => onde.remove(), 700);
    });
    ["pointerup", "pointercancel", "pointerleave"].forEach((t) => a.addEventListener(t, () => a.classList.remove("touche")));
  });
  if (!document.documentElement.classList.contains("anime") || !("IntersectionObserver" in window)) return;
  const vus = new IntersectionObserver((entrees) => entrees.forEach((e) => {
    if (!e.isIntersecting) return;
    e.target.classList.add("apparait");
    e.target.classList.remove("avant");
    vus.unobserve(e.target);
  }), { rootMargin: "0px 0px 10% 0px" });
  document.querySelectorAll(".cases .ligne, .chapitre").forEach((el) => {
    if (el.getBoundingClientRect().top < window.innerHeight) return;   // le haut de page a sa propre entrée
    el.classList.add("avant");
    vus.observe(el);
  });
});

// === PHOTO EN PLEIN ÉCRAN (galerie) ===
// La vignette devient la grande photo ; le geste « retour » du téléphone la referme.
document.addEventListener("DOMContentLoaded", () => {
  const boutons = [...document.querySelectorAll(".tirage-ouvrir")];
  const lightbox = document.getElementById("lightbox");
  const image = document.getElementById("lightbox-img");
  const legende = document.getElementById("lightbox-legende");
  if (!boutons.length || !lightbox || !image) return;

  const racine = document.documentElement;
  const vignettes = boutons.map((b) => b.querySelector("img"));
  let courant = 0;

  // Transition native quand le navigateur la connaît, sinon affichage direct.
  function passe(depuis, vers, change) {
    if (!racine.classList.contains("anime") || !document.startViewTransition) return change();
    depuis.style.viewTransitionName = "photo";
    const t = document.startViewTransition(() => {
      depuis.style.viewTransitionName = "";
      change();
      vers.style.viewTransitionName = "photo";
    });
    t.finished.finally(() => { vers.style.viewTransitionName = ""; });
  }

  function afficher() {
    const petite = vignettes[courant];
    const url = boutons[courant].dataset.grande;
    image.src = petite.currentSrc || petite.src;        // déjà chargée : rien ne clignote
    image.alt = petite.alt;
    if (legende) legende.textContent = petite.alt;
    const grande = new Image();
    grande.onload = () => { if (boutons[courant].dataset.grande === url) image.src = url; };
    grande.src = url;
  }

  function ouvrir(index) {
    courant = index;
    passe(vignettes[index], image, () => { afficher(); lightbox.hidden = false; racine.classList.add("fige"); });
    history.pushState({ photo: true }, "");
    lightbox.querySelector(".lightbox-fermer").focus({ preventScroll: true });
  }

  function cacher() {
    if (lightbox.hidden) return;
    passe(image, vignettes[courant], () => { lightbox.hidden = true; racine.classList.remove("fige"); });
    // Rend le focus à la photo ouverte, pour qu'on reprenne la navigation au même endroit.
    boutons[courant].focus({ preventScroll: true });
  }

  const fermer = () => (history.state && history.state.photo ? history.back() : cacher());

  function changer(pas) {
    courant = (courant + pas + boutons.length) % boutons.length;
    afficher();
    if (racine.classList.contains("anime")) {
      image.animate([{ opacity: 0, transform: `translateX(${pas * 48}px)` }, { opacity: 1, transform: "none" }],
        { duration: 380, easing: "cubic-bezier(.22,1,.36,1)" });
    }
  }

  boutons.forEach((b, i) => b.addEventListener("click", () => ouvrir(i)));
  lightbox.querySelector(".lightbox-fermer").addEventListener("click", fermer);
  lightbox.querySelector(".lightbox-prec").addEventListener("click", () => changer(-1));
  lightbox.querySelector(".lightbox-suiv").addEventListener("click", () => changer(1));
  window.addEventListener("popstate", cacher);

  // Glisser à gauche ou à droite change de photo, vers le bas ferme ; un simple appui ferme.
  let debut = null;
  lightbox.addEventListener("pointerdown", (e) => { debut = e.target.closest("button") ? null : [e.clientX, e.clientY]; });
  lightbox.addEventListener("pointerup", (e) => {
    if (!debut) return;
    const dx = e.clientX - debut[0];
    const dy = e.clientY - debut[1];
    debut = null;
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) changer(dx < 0 ? 1 : -1);
    else if (dy > 80 || (Math.abs(dx) < 6 && Math.abs(dy) < 6)) fermer();
  });

  document.addEventListener("keydown", (e) => {
    if (lightbox.hidden) return;
    if (e.key === "Escape") fermer();
    else if (e.key === "ArrowLeft") changer(-1);
    else if (e.key === "ArrowRight") changer(1);
  });
});
