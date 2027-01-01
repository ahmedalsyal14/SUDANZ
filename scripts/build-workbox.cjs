const { generateSW } = require("workbox-build");

async function buildServiceWorker() {
  const result = await generateSW({
    globDirectory: "public",
    globPatterns: [
      "index.html",
      "offline.html",
      "offline.css",
      "favicon.svg",
      "interaction.css",
      "interaction.js",
      "offline-status.css",
      "offline.js",
    ],
    swDest: "public/sw.js",
    clientsClaim: true,
    skipWaiting: false,
    cleanupOutdatedCaches: true,
    sourcemap: false,
    runtimeCaching: [
      {
        urlPattern: ({ request, url }) =>
          request.mode === "navigate" &&
          url.origin === self.location.origin &&
          url.pathname === "/support.html",
        handler: "NetworkOnly",
        options: {
          precacheFallback: {
            fallbackURL: "/offline.html",
          },
        },
      },
      {
        urlPattern: ({ request, url }) =>
          request.mode === "navigate" &&
          url.origin === self.location.origin &&
          url.pathname !== "/offline.html" &&
          !url.pathname.endsWith(".apk"),
        handler: "NetworkFirst",
        options: {
          cacheName: "sudanz-pages-v1",
          networkTimeoutSeconds: 4,
          precacheFallback: {
            fallbackURL: "/offline.html",
          },
          expiration: {
            maxEntries: 60,
            maxAgeSeconds: 30 * 24 * 60 * 60,
            purgeOnQuotaError: true,
          },
        },
      },
      {
        urlPattern: ({ request, url }) =>
          request.destination === "image" &&
          url.origin === self.location.origin &&
          url.pathname.startsWith("/images/"),
        handler: "CacheFirst",
        options: {
          cacheName: "sudanz-images-v1",
          expiration: {
            maxEntries: 60,
            maxAgeSeconds: 30 * 24 * 60 * 60,
            purgeOnQuotaError: true,
          },
        },
      },
      {
        urlPattern: ({ request, url }) =>
          (request.destination === "script" ||
            request.destination === "style") &&
          url.origin === self.location.origin,
        handler: "StaleWhileRevalidate",
        options: {
          cacheName: "sudanz-assets-v1",
          expiration: {
            maxEntries: 20,
            maxAgeSeconds: 14 * 24 * 60 * 60,
            purgeOnQuotaError: true,
          },
        },
      },
    ],
  });

  console.log(
    `Generated ${result.count} precached files (${result.size} bytes) in public/sw.js`,
  );
}

buildServiceWorker().catch((error) => {
  console.error("Workbox service-worker generation failed:", error);
  process.exitCode = 1;
});
