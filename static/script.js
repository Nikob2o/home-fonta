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

// === LIGHTBOX POUR LA GALERIE ===
document.addEventListener("DOMContentLoaded", () => {
  const boutons = document.querySelectorAll(".tirage-ouvrir");
  const lightbox = document.getElementById("lightbox");
  const image = document.getElementById("lightbox-img");
  const legende = document.getElementById("lightbox-legende");
  if (!boutons.length || !lightbox || !image) return;

  const photos = Array.from(boutons, (b) => b.querySelector("img"));
  let courant = 0;
  let declencheur = null;

  function afficher() {
    image.src = photos[courant].src;
    image.alt = photos[courant].alt;
    if (legende) legende.textContent = photos[courant].alt;
  }

  function ouvrir(index) {
    courant = index;
    declencheur = boutons[index];
    afficher();
    lightbox.hidden = false;
    lightbox.querySelector(".lightbox-fermer").focus();
  }

  function fermer() {
    lightbox.hidden = true;
    // Rend le focus à la photo ouverte, pour qu'on reprenne la navigation au même endroit.
    if (declencheur) declencheur.focus();
  }

  function changer(pas) {
    courant = (courant + pas + photos.length) % photos.length;
    afficher();
  }

  boutons.forEach((b, i) => b.addEventListener("click", () => ouvrir(i)));
  lightbox.querySelector(".lightbox-fermer").addEventListener("click", fermer);
  lightbox.querySelector(".lightbox-prec").addEventListener("click", () => changer(-1));
  lightbox.querySelector(".lightbox-suiv").addEventListener("click", () => changer(1));

  // Un clic sur le fond (hors photo et boutons) ferme, comme avant.
  lightbox.addEventListener("click", (e) => {
    if (e.target === lightbox) fermer();
  });

  // Clavier, seulement quand la lightbox est ouverte : Échap ferme, flèches pour naviguer.
  document.addEventListener("keydown", (e) => {
    if (lightbox.hidden) return;
    if (e.key === "Escape") fermer();
    else if (e.key === "ArrowLeft") changer(-1);
    else if (e.key === "ArrowRight") changer(1);
  });
});
