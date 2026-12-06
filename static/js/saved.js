(function () {
  const clearBtn = document.getElementById('clear-history-btn');
  const historyList = document.getElementById('history-list');

  document.querySelectorAll('.fav-remove-btn').forEach(function (btn) {
    btn.addEventListener('click', async function () {
      const favId = btn.getAttribute('data-fav-id');
      try {
        await window.WaysaathiAPI.request(`/api/v1/favourites/${favId}/`, {
          method: 'DELETE',
        });
        const card = btn.closest('[data-fav-id]');
        if (card) card.remove();
      } catch (err) {
        alert(err.message);
      }
    });
  });

  if (clearBtn && historyList) {
    clearBtn.addEventListener('click', async function () {
      try {
        await window.WaysaathiAPI.request('/api/v1/history/', { method: 'DELETE' });
        historyList.innerHTML = '<p>Search history cleared.</p>';
        clearBtn.hidden = true;
      } catch (err) {
        alert(err.message);
      }
    });
  }
})();
