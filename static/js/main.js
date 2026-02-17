document.addEventListener('DOMContentLoaded', () => {
    

  // Animación botones principales
  document.querySelectorAll('.btn-main, .card .btn').forEach(button => {
    button.addEventListener('mouseenter', () => {
      button.animate(
        [{ transform: 'scale(1)' }, { transform: 'scale(1.05)' }, { transform: 'scale(1)' }],
        { duration: 200 }
      );
    });
  });

  // Toast simple al click en botones de card
  document.querySelectorAll('.card .btn').forEach(b => {
    b.addEventListener('click', e => {
      e.preventDefault();
      showToast('Acción: ' + (b.textContent.trim() || 'Abrir'));
    });
  });

  function showToast(msg) {
    const t = document.createElement('div');
    t.textContent = msg;
    Object.assign(t.style, {
      position: 'fixed',
      right: '16px',
      bottom: '20px',
      background: 'rgba(0,0,0,0.8)',
      color: '#fff',
      padding: '10px 12px',
      borderRadius: '8px',
      zIndex: 9999,
      fontSize: '0.95rem',
      opacity: 1,
      transition: 'opacity 0.3s'
    });
    document.body.appendChild(t);
    setTimeout(() => t.style.opacity = '0', 1200);
    setTimeout(() => t.remove(), 1800);
  }

});
