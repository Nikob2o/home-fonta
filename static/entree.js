// Profondeur de l'accueil : la lumière, la photo et les tuiles suivent le pointeur ou le doigt.
// Sans ce script, tout reste lisible et cliquable.
(() => {
  const anime = document.documentElement.classList.contains('anime');
  const portes = [...document.querySelectorAll('.portes a')];
  const eclaire = (a, e) => {
    const r = a.getBoundingClientRect();
    a.style.setProperty('--x', `${e.clientX - r.left}px`); a.style.setProperty('--y', `${e.clientY - r.top}px`);
    return r;
  };
  portes.forEach(a => {
    a.addEventListener('pointerdown', e => { eclaire(a, e); a.classList.add('touche'); });
    ['pointerup', 'pointercancel', 'pointerleave'].forEach(t => a.addEventListener(t, () => {
      a.classList.remove('touche'); a.style.removeProperty('--rx'); a.style.removeProperty('--ry');
    }));
    a.addEventListener('pointermove', e => {
      const r = eclaire(a, e);
      if (!anime || e.pointerType !== 'mouse') return;
      a.style.setProperty('--ry', `${((e.clientX - r.left) / r.width - .5) * 9}deg`);
      a.style.setProperty('--rx', `${((e.clientY - r.top) / r.height - .5) * -9}deg`);
    });
  });
  if (!anime || !matchMedia('(hover: hover)').matches) return;
  const racine = document.querySelector('.entree');
  addEventListener('pointermove', e => {
    const x = e.clientX / innerWidth - .5, y = e.clientY / innerHeight - .5;
    racine.style.setProperty('--lx', `${x * 120}px`); racine.style.setProperty('--ly', `${y * 90}px`);
    racine.style.setProperty('--px', `${x * -16}px`); racine.style.setProperty('--py', `${y * -12}px`);
  }, {passive: true});
})();
