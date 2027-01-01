(() => {
  const banner = document.querySelector("[data-offline-banner]");
  const message = document.querySelector("[data-offline-message]");
  const action = document.querySelector("[data-offline-action]");
  if (!banner || !message || !action) return;

  let reloadAfterUpdate = false;
  let updateAvailable = false;

  const showBanner = (text, label, onClick) => {
    message.textContent = text;
    action.textContent = label;
    action.onclick = onClick;
    banner.hidden = false;
  };

  const updateConnectionMessage = () => {
    if (updateAvailable) return;
    if (!navigator.onLine) {
      showBanner(
        "أنت غير متصل. الصفحات التي زرتها قد تكون متاحة بنسخة محفوظة.",
        "إعادة المحاولة",
        () => location.reload(),
      );
      return;
    }
    banner.hidden = true;
  };

  window.addEventListener("online", updateConnectionMessage);
  window.addEventListener("offline", updateConnectionMessage);
  updateConnectionMessage();

  if (!("serviceWorker" in navigator) || !window.isSecureContext) return;

  navigator.serviceWorker.addEventListener("controllerchange", () => {
    if (reloadAfterUpdate) location.reload();
  });

  navigator.serviceWorker
    .register("/sw.js", { scope: "/" })
    .then((registration) => {
      const announceUpdate = () => {
        if (updateAvailable) return;
        updateAvailable = true;
        showBanner(
          "تحديث جديد لسودانز جاهز.",
          "تحديث الصفحة",
          () => {
            if (!registration.waiting) {
              location.reload();
              return;
            }
            reloadAfterUpdate = true;
            registration.waiting.postMessage({ type: "SKIP_WAITING" });
          },
        );
      };

      if (registration.waiting) announceUpdate();
      registration.addEventListener("updatefound", () => {
        const worker = registration.installing;
        if (!worker) return;
        worker.addEventListener("statechange", () => {
          if (worker.state === "installed" && navigator.serviceWorker.controller) {
            announceUpdate();
          }
        });
      });
    })
    .catch((error) => {
      console.error("تعذّر تفعيل القراءة دون اتصال:", error);
      if (navigator.onLine) {
        showBanner(
          "تعذّر تفعيل القراءة دون اتصال على هذا المتصفح.",
          "إخفاء",
          () => {
            banner.hidden = true;
          },
        );
      }
    });
})();
