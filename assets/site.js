// The traced agent step: tabs with arrow-key support.
const tabs = [...document.querySelectorAll('.stages [role=tab]')];
function show(i, focus) {
  tabs.forEach((tab, n) => {
    const on = n === i;
    tab.setAttribute('aria-selected', on);
    tab.tabIndex = on ? 0 : -1;
    document.getElementById(tab.getAttribute('aria-controls')).classList.toggle('on', on);
  });
  if (focus) tabs[i].focus();
}
tabs.forEach((tab, i) => {
  tab.addEventListener('click', () => show(i));
  tab.addEventListener('keydown', e => {
    const step = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key];
    if (!step) return;
    e.preventDefault();
    show((i + step + tabs.length) % tabs.length, true);
  });
});
