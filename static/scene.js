// Galerie : une photo à la fois. Le glissement est celui du navigateur ; ce script suit la photo
// au centre (vignette, compteur, profondeur) et fait défiler la bande. Sans lui, tout reste utilisable.
(() => {
  const piste = document.querySelector('.piste');
  if (!piste) return;
  const vues = [...piste.querySelectorAll('.vue-photo')], vignettes = [...document.querySelectorAll('.bande a')];
  const bande = document.querySelector('.bande'), rang = document.getElementById('rang');
  const anime = document.documentElement.classList.contains('anime');
  const doux = anime ? 'smooth' : 'instant';
  let ici = -1, attente = 0;
  const suis = () => {
    attente = 0;
    const milieu = piste.scrollLeft + piste.clientWidth / 2;
    let proche = 0, ecart = Infinity;
    vues.forEach((v, i) => {
      const d = Math.abs(v.offsetLeft - piste.offsetLeft + v.offsetWidth / 2 - milieu);
      if (d < ecart) { ecart = d; proche = i; }
      // les voisines reculent ; la photo elle-même n'est ni assombrie ni teintée
      if (anime) v.firstElementChild.style.setProperty('--e', (1 - Math.min(d / v.offsetWidth, 1) * .16).toFixed(3));
    });
    if (proche === ici) return;
    ici = proche; rang.textContent = ici + 1;
    vignettes.forEach((a, i) => a.classList.toggle('ici', i === ici));
    vues.forEach((v, i) => v.classList.toggle('au-centre', i === ici));
    const a = vignettes[ici];
    bande.scrollTo({left: a.offsetLeft - bande.offsetLeft - bande.clientWidth / 2 + a.offsetWidth / 2, behavior: doux});
  };
  const va = i => {
    const v = vues[(i + vues.length) % vues.length];
    piste.scrollTo({left: v.offsetLeft - piste.offsetLeft - (piste.clientWidth - v.offsetWidth) / 2, behavior: doux});
  };
  piste.addEventListener('scroll', () => { if (!attente) attente = requestAnimationFrame(suis); }, {passive: true});
  vignettes.forEach((a, i) => a.addEventListener('click', e => { e.preventDefault(); va(i); }));
  document.querySelectorAll('.pas').forEach(b => b.addEventListener('click', () => va(ici + Number(b.dataset.pas))));
  addEventListener('keydown', e => {
    if (!document.getElementById('lightbox').hidden) return;
    if (e.key === 'ArrowRight') { e.preventDefault(); va(ici + 1); } else if (e.key === 'ArrowLeft') { e.preventDefault(); va(ici - 1); }
  });
  // molette verticale : avance d'une photo
  let dernier = 0;
  piste.addEventListener('wheel', e => {
    if (Math.abs(e.deltaY) <= Math.abs(e.deltaX)) return;
    e.preventDefault();
    if (e.timeStamp - dernier > 320) { dernier = e.timeStamp; va(ici + Math.sign(e.deltaY)); }
  }, {passive: false});
  addEventListener('resize', suis);
  suis();
})();
