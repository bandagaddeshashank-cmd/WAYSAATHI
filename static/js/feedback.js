(function () {
  const form = document.getElementById('feedback-form');
  if (!form) return;

  const hospitalId = Number(form.getAttribute('data-hospital-id'));
  const alertBox = document.getElementById('feedback-alert');

  form.addEventListener('submit', async function (ev) {
    ev.preventDefault();
    const category = document.getElementById('fb-category').value;
    const rating = Number(document.getElementById('fb-rating').value);
    const locationVal = document.getElementById('fb-location').value;
    const message = document.getElementById('fb-message').value.trim();

    try {
      await window.WaysaathiAPI.request('/api/v1/feedback/', {
        method: 'POST',
        body: {
          hospital: hospitalId,
          category,
          rating,
          related_location: locationVal ? Number(locationVal) : null,
          message,
        },
      });
      alertBox.className = 'alert alert-accessible';
      alertBox.textContent = 'Thank you! Your feedback has been submitted for hospital review.';
      alertBox.hidden = false;
      form.reset();
    } catch (err) {
      alertBox.className = 'alert alert-emergency';
      alertBox.textContent = err.message;
      alertBox.hidden = false;
    }
  });
})();
