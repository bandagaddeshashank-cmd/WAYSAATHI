/**
 * Accessible show/hide password toggle for password inputs with [data-password-toggle].
 */
(function () {
  const EYE_OPEN_SVG =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" ' +
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7-11-7-11-7z"></path>' +
    '<circle cx="12" cy="12" r="3"></circle>' +
    '</svg>';

  const EYE_OFF_SVG =
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" ' +
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<path d="M17.94 17.94A10.94 10.94 0 0 1 12 19c-7 0-11-7-11-7a21.77 21.77 0 0 1 5.06-5.94"></path>' +
    '<path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 7 11 7a21.8 21.8 0 0 1-3.17 4.27"></path>' +
    '<path d="M14.12 14.12a3 3 0 1 1-4.24-4.24"></path>' +
    '<line x1="1" y1="1" x2="23" y2="23"></line>' +
    '</svg>';

  document.querySelectorAll('[data-password-toggle]').forEach(function (btn) {
    const targetId = btn.getAttribute('data-password-toggle');
    const input = targetId ? document.getElementById(targetId) : null;
    if (!input) return;

    function syncIcon() {
      const isVisible = input.type === 'text';
      btn.innerHTML = isVisible ? EYE_OFF_SVG : EYE_OPEN_SVG;
      btn.setAttribute('aria-label', isVisible ? 'Hide password' : 'Show password');
      btn.setAttribute('title', isVisible ? 'Hide password' : 'Show password');
      btn.setAttribute('aria-pressed', isVisible ? 'true' : 'false');
    }

    syncIcon();

    btn.addEventListener('click', function () {
      input.type = input.type === 'password' ? 'text' : 'password';
      syncIcon();
    });
  });
})();
