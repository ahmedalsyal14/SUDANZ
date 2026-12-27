# SudanZ Android preview

This is a standalone Android WebView preview of the live SudanZ website. It uses
the separate application ID `site.sudanz.preview`, so it can be installed beside
the earlier trial app. It loads the current site at `https://sudanz.site/`.

The app adds a SudanZ-branded toolbar, page-load progress, retry-on-network-error
screen, safe HTTPS-only site navigation, external-link handoff, and Android back
navigation. JavaScript and DOM storage are enabled for the site's interactive
features; local file access and mixed content are disabled.

Build the debug-signed APK with Android SDK platform 35 and Gradle 8.9:

```sh
gradle --no-daemon :app:assembleDebug
```

The APK is written to `app/build/outputs/apk/debug/app-debug.apk`. GitHub Actions
also builds and uploads it as a downloadable workflow artifact.
