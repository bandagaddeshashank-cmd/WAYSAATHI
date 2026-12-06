/**
 * Web Speech API (SpeechSynthesis) voice navigation controller for WAYSAATHI.
 */
window.WaysaathiVoice = (function () {
  const slot = document.getElementById('voice-controls-slot');
  const root = document.getElementById('navigator-root');
  if (!slot || !root) return {};

  const supported =
    typeof window !== 'undefined' &&
    'speechSynthesis' in window &&
    typeof window.SpeechSynthesisUtterance === 'function';

  let enabled = root.getAttribute('data-initial-voice') === 'true';
  let rate = 0.95;
  let speakingAll = false;

  // Build accessible voice toolbar UI
  const bar = document.createElement('div');
  bar.className = 'voice-bar';
  bar.setAttribute('role', 'region');
  bar.setAttribute('aria-label', 'Voice navigation controls');

  const toggleBtn = document.createElement('button');
  toggleBtn.type = 'button';
  toggleBtn.className = 'btn btn-secondary';
  toggleBtn.id = 'voice-toggle-btn';

  const replayBtn = document.createElement('button');
  replayBtn.type = 'button';
  replayBtn.className = 'btn btn-secondary';
  replayBtn.textContent = 'Speak Current Step';

  const playAllBtn = document.createElement('button');
  playAllBtn.type = 'button';
  playAllBtn.className = 'btn btn-primary';
  playAllBtn.textContent = 'Play Full Route';

  const stopBtn = document.createElement('button');
  stopBtn.type = 'button';
  stopBtn.className = 'btn btn-secondary';
  stopBtn.textContent = 'Stop';

  const rateSelect = document.createElement('select');
  rateSelect.className = 'select-control';
  rateSelect.style.width = 'auto';
  rateSelect.style.minHeight = '44px';
  rateSelect.setAttribute('aria-label', 'Voice reading speed');
  [
    { value: '0.85', label: 'Speed: Slow (0.85x)' },
    { value: '0.95', label: 'Speed: Normal (1.0x)' },
    { value: '1.15', label: 'Speed: Fast (1.15x)' },
  ].forEach(function (opt) {
    const o = document.createElement('option');
    o.value = opt.value;
    o.textContent = opt.label;
    if (opt.value === '0.95') o.selected = true;
    rateSelect.appendChild(o);
  });

  const statusText = document.createElement('span');
  statusText.style.fontSize = '0.9rem';
  statusText.style.fontWeight = '600';
  statusText.setAttribute('aria-live', 'polite');

  function syncUI() {
    if (!supported) {
      toggleBtn.disabled = true;
      replayBtn.disabled = true;
      playAllBtn.disabled = true;
      stopBtn.disabled = true;
      rateSelect.disabled = true;
      toggleBtn.textContent = 'Voice Unsupported';
      statusText.textContent = 'Browser Web Speech API is unavailable; visual instructions remain active.';
      return;
    }
    toggleBtn.textContent = enabled ? 'Auto-Voice: ON' : 'Auto-Voice: OFF';
    toggleBtn.setAttribute('aria-pressed', enabled ? 'true' : 'false');
    toggleBtn.className = enabled ? 'btn btn-accessible' : 'btn btn-secondary';
  }

  function stopSpeech() {
    speakingAll = false;
    if (supported) {
      window.speechSynthesis.cancel();
    }
    statusText.textContent = 'Voice paused.';
  }

  function speakText(text, onEndCallback = null) {
    if (!supported || !text) return;
    window.speechSynthesis.cancel();
    const utterance = new window.SpeechSynthesisUtterance(text);
    utterance.lang = 'en-US';
    utterance.rate = rate;
    utterance.pitch = 1.0;
    utterance.onstart = function () {
      statusText.textContent = 'Speaking instruction...';
    };
    utterance.onend = function () {
      if (!speakingAll) {
        statusText.textContent = '';
      }
      if (onEndCallback) onEndCallback();
    };
    utterance.onerror = function () {
      speakingAll = false;
      statusText.textContent = 'Voice playback interrupted.';
    };
    window.speechSynthesis.speak(utterance);
  }

  function speakStep(text) {
    if (!enabled || !supported) return;
    speakingAll = false;
    speakText(text);
  }

  function playAllFrom(index) {
    const nav = window.WaysaathiNavigator;
    const route = nav ? nav.getCurrentRoute() : null;
    if (!route || !route.instructions.length || !supported) return;

    if (index >= route.instructions.length) {
      speakingAll = false;
      statusText.textContent = 'Finished reading route.';
      return;
    }

    speakingAll = true;
    nav.selectStep(index, false);
    const step = route.instructions[index];
    speakText(`Step ${step.step_number}. ${step.voice_text}`, function () {
      if (speakingAll) {
        playAllFrom(index + 1);
      }
    });
  }

  toggleBtn.addEventListener('click', function () {
    enabled = !enabled;
    if (!enabled) {
      stopSpeech();
    } else {
      statusText.textContent = 'Auto-voice guidance enabled.';
    }
    syncUI();
  });

  replayBtn.addEventListener('click', function () {
    const nav = window.WaysaathiNavigator;
    const route = nav ? nav.getCurrentRoute() : null;
    if (!route || !route.instructions.length) return;
    const step = route.instructions[nav.getActiveStepIndex()];
    if (step) {
      speakingAll = false;
      speakText(`Step ${step.step_number}. ${step.voice_text}`);
    }
  });

  playAllBtn.addEventListener('click', function () {
    playAllFrom(0);
  });

  stopBtn.addEventListener('click', stopSpeech);

  rateSelect.addEventListener('change', function () {
    rate = parseFloat(rateSelect.value) || 0.95;
  });

  bar.appendChild(toggleBtn);
  bar.appendChild(replayBtn);
  bar.appendChild(playAllBtn);
  bar.appendChild(stopBtn);
  bar.appendChild(rateSelect);
  bar.appendChild(statusText);
  slot.appendChild(bar);
  syncUI();

  return {
    speakStep,
    stopSpeech,
    onRouteUpdated: function (route) {
      if (enabled && route && route.instructions.length) {
        const first = route.instructions[0];
        speakText(
          `Route ready. Total distance ${route.total_distance_meters} meters. Step 1. ${first.voice_text}`
        );
      }
    },
  };
})();
