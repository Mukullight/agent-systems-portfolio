// ---------- The sea ----------
// The crest of each painted wave: [waves per strip, height, phase]. Same numbers as application/scene.py,
// so the boat can sit on the wave that is actually drawn beneath it.
const STRIP = 2400;
const WAVES = {
  1: [[5, 16, .4], [11, 6, 2]],
  2: [[4, 30, 1.2], [9, 9, .3]],
  3: [[3, 46, 2.6], [7, 12, 1.1]],
  4: [[3, 56, 5], [8, 14, 4]],
};
const crest = (x, wave) => WAVES[wave].reduce((y, [k, a, p]) => {
  const t = 2 * Math.PI * k * x / STRIP + p;
  return y + a * (Math.cos(t) + .25 * Math.cos(2 * t));
}, 0);

const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const scenes = [...document.querySelectorAll('.scene')].map(el => ({
  el,
  seen: true,
  waves: [...el.querySelectorAll('.wave')].map(node => ({ node, id: +node.dataset.wave, speed: +node.dataset.speed })),
  boat: el.querySelector('.boat'),
  clouds: el.querySelector('.clouds'),
  beam: el.querySelector('.beam'),
  title: el.querySelector('.title'),
}));

function measure() {
  for (const s of scenes) {
    s.unit = s.waves[0].node.offsetHeight / 520;
    s.width = s.el.clientWidth;
    s.top = s.el.getBoundingClientRect().top + scrollY;
    s.height = s.el.offsetHeight;
    if (s.boat) s.boatX = s.boat.offsetLeft + s.boat.offsetWidth / 2;
  }
}

function paint(time) {
  for (const s of scenes) {
    if (!s.seen) continue;
    const u = s.unit;
    // 0 while the scene fills the screen, 1 once it has scrolled away
    const gone = Math.min(1, Math.max(0, (scrollY - s.top) / s.height));
    s.waves.forEach((w, i) => {
      w.shift = (time * w.speed) % STRIP;
      w.bob = Math.sin(time * .6 + i * 1.3) * (3 + i * 2) * u;
      w.node.style.transform = `translate3d(${-w.shift * u}px, ${w.bob - gone * i * 34 * u}px, 0)`;
    });
    if (s.clouds) s.clouds.style.transform = `translate3d(${-(time * 12 % STRIP) * u}px, ${gone * 90}px, 0)`;
    if (s.boat) {
      const ride = s.waves.find(w => w.node.classList.contains('w3'));
      const dx = Math.sin(time * .17) * 46 * u + gone * s.width * .22;
      const x = (s.boatX + dx) / u + ride.shift;
      const slope = (crest(x + 90, ride.id) - crest(x - 90, ride.id)) / 180;
      s.boat.style.transform = `translate3d(${dx}px, ${-crest(x, ride.id) * u + ride.bob - gone * 68 * u}px, 0) rotate(${-Math.atan(slope) * .55}rad)`;
    }
    if (s.beam) {
      const turn = Math.sin(time * .45);
      s.beam.style.transform = `rotate(${turn * 11}deg) scaleX(${.86 + .14 * Math.cos(time * .9)})`;
    }
    if (s.title) s.title.style.transform = `translate3d(0, ${gone * 110}px, 0)`;
  }
}

let clock = 0, last = 0, frame = 0;
const calm = [...document.querySelectorAll('.calm')];
let paused = false;
try { paused = localStorage.getItem('sea') === 'paused'; } catch {}

function tick(now) {
  clock += Math.min(.05, (now - last) / 1000);
  last = now;
  paint(clock);
  frame = requestAnimationFrame(tick);
}
function setSea() {
  cancelAnimationFrame(frame);
  document.documentElement.classList.toggle('still', paused);
  calm.forEach(b => { b.textContent = paused ? 'Let the sea move' : 'Pause the sea'; });
  if (paused || reduced.matches) paint(clock);
  else { last = performance.now(); frame = requestAnimationFrame(tick); }
}
calm.forEach(b => {
  b.removeAttribute('aria-pressed');
  b.addEventListener('click', () => {
    paused = !paused;
    try { localStorage.setItem('sea', paused ? 'paused' : 'moving'); } catch {}
    setSea();
  });
});
const watch = new IntersectionObserver(entries => entries.forEach(e => {
  scenes.find(s => s.el === e.target).seen = e.isIntersecting;
}), { rootMargin: '100px' });
scenes.forEach(s => watch.observe(s.el));
addEventListener('resize', () => { measure(); paint(clock); });
addEventListener('load', () => { measure(); paint(clock); });
reduced.addEventListener('change', setSea);
measure();
setSea();

// ---------- Menus ----------
const top_ = document.querySelector('.top');
const burger = top_.querySelector('button.burger');
const groups = [...top_.querySelectorAll('.group')];
const openGroup = target => groups.forEach(g => {
  const on = g === target;
  g.classList.toggle('open', on);
  g.querySelector('button').setAttribute('aria-expanded', on);
});
const openMenu = on => {
  top_.classList.toggle('open', on);
  burger.setAttribute('aria-expanded', on);
  burger.textContent = on ? 'Close' : 'Menu';
};
burger.addEventListener('click', () => openMenu(!top_.classList.contains('open')));
groups.forEach(g => {
  g.querySelector('button').addEventListener('click', () => openGroup(g.classList.contains('open') ? null : g));
  g.addEventListener('focusout', e => { if (!g.contains(e.relatedTarget)) openGroup(null); });
});
document.addEventListener('click', e => { if (!e.target.closest('.group')) openGroup(null); });
document.addEventListener('keydown', e => {
  if (e.key !== 'Escape') return;
  const open = groups.find(g => g.classList.contains('open'));
  if (open) { openGroup(null); open.querySelector('button').focus(); }
  if (top_.classList.contains('open')) { openMenu(false); burger.focus(); }
});
matchMedia('(min-width: 901px)').addEventListener('change', () => openMenu(false));

// ---------- One step of the agent: opening a strip closes the others ----------
const strips = [...document.querySelectorAll('.strip')];
strips.forEach((strip, i) => {
  const button = strip.querySelector('button');
  button.addEventListener('click', () => strips.forEach(other => {
    const on = other === strip;
    other.classList.toggle('on', on);
    other.querySelector('button').setAttribute('aria-expanded', on);
  }));
  button.addEventListener('keydown', e => {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (!step) return;
    e.preventDefault();
    strips[(i + step + strips.length) % strips.length].querySelector('button').focus();
  });
});

// ---------- The judge: one boat per percent of harmful actions ----------
const fleet = document.querySelector('.fleet');
if (fleet) {
  const boats = [...fleet.querySelectorAll('.boats svg')];
  // A fixed scatter, so a boat caught at one setting is also caught at every higher one.
  const order = boats.map((_, i) => i).sort((a, b) => (a * 37 + 11) % 101 - (b * 37 + 11) % 101);
  const caught = document.querySelector('.caught');
  const show = percent => {
    order.forEach((n, rank) => {
      boats[n].classList.toggle('lit', rank < percent);
      boats[n].style.setProperty('--d', n % 20);
    });
    fleet.style.setProperty('--p', percent);
    fleet.setAttribute('aria-label', `${percent} of 100 boats lit: ${percent}% of harmful actions caught`);
    caught.textContent = `${percent}%`;
  };
  const options = [...document.querySelectorAll('[name=sees]')];
  options.forEach(o => o.addEventListener('change', () => show(+o.value)));
  show(+options.find(o => o.checked).value);
}

// ---------- Blog: show one kind of piece ----------
const filters = [...document.querySelectorAll('[data-filter]')];
filters.forEach(button => button.addEventListener('click', () => {
  filters.forEach(b => b.setAttribute('aria-pressed', b === button));
  document.querySelectorAll('.posts .section').forEach(s => { s.hidden = ![s.id, 'all'].includes(button.dataset.filter); });
  measure();
}));

// ---------- Bookshelf: covers open larger ----------
const box = document.querySelector('.lightbox');
if (box) {
  const covers = [...document.querySelectorAll('.cover')];
  let at = 0;
  const show = n => {
    at = (n + covers.length) % covers.length;
    const [title, author] = ['b', 'small'].map(q => covers[at].querySelector(q).textContent);
    box.querySelector('img').src = covers[at].href;
    box.querySelector('img').alt = `Cover of ${title}`;
    const by = document.createElement('small');
    by.textContent = author;
    box.querySelector('figcaption').replaceChildren(title, by);
  };
  covers.forEach((c, n) => c.addEventListener('click', e => { e.preventDefault(); show(n); box.showModal(); }));
  box.querySelector('.prev').addEventListener('click', () => show(at - 1));
  box.querySelector('.next').addEventListener('click', () => show(at + 1));
  box.addEventListener('keydown', e => {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (step) show(at + step);
  });
  box.addEventListener('click', e => { if (e.target === box) box.close(); });
}
