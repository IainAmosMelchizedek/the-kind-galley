(() => {
  const optOutKey = "kg-analytics-optout";
  const noticeSeenKey = "kg-notice-seen";
  const gpcEnabled = window.navigator.globalPrivacyControl === true;

  function readOptOut() {
    try {
      return window.localStorage.getItem(optOutKey) === "1";
    } catch (error) {
      window.console.warn("Could not read the analytics preference; treating this visitor as opted in.", error);
      return false;
    }
  }

  const optedOut = readOptOut();
  const analyticsAllowed = !gpcEnabled && !optedOut;
  const notice = document.getElementById("analytics-notice");
  if (notice && !analyticsAllowed) notice.hidden = true;
  if (notice && analyticsAllowed) {
    let noticeSeen = false;
    try {
      noticeSeen = window.localStorage.getItem(noticeSeenKey) === "1";
    } catch (error) {
      window.console.warn("Could not read whether the analytics notice was dismissed.", error);
    }
    if (!noticeSeen) {
      notice.hidden = false;
      document.getElementById("analytics-notice-dismiss").addEventListener("click", () => {
        notice.hidden = true;
        try {
          window.localStorage.setItem(noticeSeenKey, "1");
        } catch (error) {
          window.console.warn("Could not save that the analytics notice was dismissed.", error);
        }
      });
    }
  }

  const toggle = document.getElementById("analytics-toggle");
  if (toggle) {
    const status = document.getElementById("analytics-status");
    toggle.checked = analyticsAllowed;
    toggle.disabled = gpcEnabled;
    status.textContent = gpcEnabled
      ? "Off: your browser's Global Privacy Control signal is on."
      : optedOut
        ? "Analytics are off for this browser."
        : "";

    toggle.addEventListener("change", () => {
      try {
        if (toggle.checked) {
          window.localStorage.removeItem(optOutKey);
          status.textContent = "";
        } else {
          window.localStorage.setItem(optOutKey, "1");
          status.textContent = "Analytics are off for this browser.";
          if (notice) notice.hidden = true;
        }
      } catch (error) {
        toggle.checked = analyticsAllowed;
        status.textContent = "Your choice could not be saved in this browser.";
        window.console.warn("Could not save the analytics preference.", error);
      }
    });
  }

  if (!analyticsAllowed) return;

  window.dataLayer = window.dataLayer || [];
  window.gtag = function gtag() {
    window.dataLayer.push(arguments);
  };
  window.gtag("js", new Date());
  window.gtag("config", "G-LJ627SY7E5");
  const googleTag = document.createElement("script");
  googleTag.async = true;
  googleTag.src = "https://www.googletagmanager.com/gtag/js?id=G-LJ627SY7E5";
  document.head.appendChild(googleTag);

  window.clarity = window.clarity || function clarity() {
    (window.clarity.q = window.clarity.q || []).push(arguments);
  };
  const clarityTag = document.createElement("script");
  clarityTag.async = true;
  clarityTag.src = "https://www.clarity.ms/tag/zo2zwu01iw";
  document.head.appendChild(clarityTag);
})();
