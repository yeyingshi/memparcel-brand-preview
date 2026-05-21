
const MEMPARCEL_PALETTES = [
  { id: 'mp-final-azure', label: '01 · Final Azure' },
  { id: 'mp-cyan-vault', label: '02 · Cyan Vault' },
  { id: 'mp-polar-signal', label: '03 · Polar Signal' },
  { id: 'mp-frosted-steel', label: '04 · Frosted Steel' },
  { id: 'mp-ion-indigo', label: '05 · Ion Indigo' },
  { id: 'mp-final-azure-light', label: '01L · Final Azure Light' },
  { id: 'mp-polar-signal-light', label: '03L · Polar Signal Light' },
  { id: 'mp-ion-indigo-light', label: '05L · Ion Indigo Light' }
];
function setPalette(id) {
  const found = MEMPARCEL_PALETTES.find(p => p.id === id) || MEMPARCEL_PALETTES[0];
  document.documentElement.setAttribute('data-theme', found.id);
  document.querySelectorAll('.palette-btn').forEach(btn => {
    btn.classList.toggle('is-active', btn.dataset.palette === found.id);
  });
  const chip = document.getElementById('theme-chip');
  if (chip) chip.textContent = found.label;
}
function toggleTheme() {
  const current = document.documentElement.getAttribute('data-theme') || MEMPARCEL_PALETTES[0].id;
  const idx = MEMPARCEL_PALETTES.findIndex(p => p.id === current);
  const next = MEMPARCEL_PALETTES[(idx + 1) % MEMPARCEL_PALETTES.length];
  setPalette(next.id);
}
document.addEventListener('DOMContentLoaded', () => {
  setPalette(document.documentElement.getAttribute('data-theme') || MEMPARCEL_PALETTES[0].id);
});
