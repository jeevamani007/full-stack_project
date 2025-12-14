document.addEventListener("DOMContentLoaded", () => {
  const form = document.querySelector("#application-form");
  if (!form) {
    return;
  }

  const submitBtn = document.querySelector("#submit-btn");
  const countdownBox = document.querySelector(".countdown");
  const timerDisplay = document.querySelector("#countdown-timer");
  const fileInput = form.querySelector('input[type="file"]');
  const delaySeconds = parseInt(form.dataset.submitDelay || "180", 10);
  let timerId;
  let expiresAt;

  const resetTimer = () => {
    clearInterval(timerId);
    timerId = undefined;
    expiresAt = undefined;
    submitBtn.disabled = true;
    if (countdownBox) {
      countdownBox.hidden = false;
      timerDisplay.textContent = delaySeconds.toString();
    }
  };

  const enableSubmit = () => {
    clearInterval(timerId);
    timerId = undefined;
    expiresAt = undefined;
    submitBtn.disabled = false;
    if (countdownBox) {
      countdownBox.hidden = true;
    }
  };

  const startCountdown = () => {
    if (!countdownBox || !timerDisplay) {
      submitBtn.disabled = false;
      return;
    }
    expiresAt = Date.now() + delaySeconds * 1000;
    countdownBox.hidden = false;
    submitBtn.disabled = true;
    timerDisplay.textContent = delaySeconds.toString();

    timerId = setInterval(() => {
      const remaining = Math.max(0, Math.ceil((expiresAt - Date.now()) / 1000));
      timerDisplay.textContent = remaining.toString();
      if (remaining <= 0) {
        enableSubmit();
      }
    }, 1000);
  };

  if (fileInput) {
    fileInput.addEventListener("change", (event) => {
      const hasFiles = event.target.files && event.target.files.length > 0;
      if (hasFiles) {
        startCountdown();
      } else {
        resetTimer();
      }
    });
  }

  // Fallback to enable submit if the user already waited more than delay.
  form.addEventListener("submit", (event) => {
    if (submitBtn.disabled) {
      event.preventDefault();
    }
  });

  resetTimer();
});






