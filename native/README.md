# Native packaging checkpoint — 2 December 2026

Prepared by Mosin Liyakat Shaikh. Contributor: Nikita Santram Singh — Software Developer Contributor.

| Platform | Included | Scope and verification |
| --- | --- | --- |
| Windows x64 | Root `TTRL_Pair_Ladder.exe` | Real cross-compiled PE console launcher; starts the existing local Python backend. Binary headers inspected. Not executed on Windows, Authenticode-signed, bundled Python, installer, or a native terminal UI. |
| Android | `releases/TTRL_Demo_Client.apk` | Real compiled HTTPS WebView client, APK v2 signature verified. Android 8/API 26 minimum, legacy target API 28. Development sideload build only; not Play-ready or phone/emulator tested. |
| iOS | `native/ios/TTRLClient.xcodeproj` and Swift source | Draft HTTPS WKWebView client project, not compiled/typechecked. No IPA. Requires a Mac/Xcode, team/provisioning, device testing and archive/export. |

## Windows

Extract the **whole ZIP**, keeping the EXE beside `backend/`, `dist/`, and `config/`. Requires Windows x64 with Python 3.11+ and its Windows `py.exe` launcher, and dependencies from `requirements.txt`. It locates the launcher in the Windows or standard per-user installation locations and starts the backend in the extracted directory. It never downloads an interpreter or installs dependencies automatically.

Provision the separately held owner authority, signed DEMO deployment license, installation key and operator account using the existing owner/operator documentation. Launch the EXE from the environment containing that configuration. After successful server startup, open `http://127.0.0.1:8787`. Missing credentials fail closed; no test activation is shipped. Keep the console open; closing it stops the local service. The launcher does not deploy an HTTPS service for phones.

Local cross-build, from repository root with Zig 0.13.0 on PATH:

```sh
bash native/windows/build.sh
```

## Android

The APK is a **remote client shell**, not an offline backend. It does not include Python, strategies, balances, wallet keys, automatic order workers or an activated account. Install only through your device's explicitly approved sideload flow. Device compatibility has not been certified. The APK uses a temporary development signing identity, not an owner production/release identity; its private signing key is not included and has been removed after this build. Future owner-signed builds may require uninstall/reinstall and will have a different certificate fingerprint.

Enter only your owner-operated **HTTPS origin**, such as `https://terminal.example.com`, without a path/query/user/password. No endpoint is deployed or preconfigured by this package. The client does not connect to the Windows launcher's loopback HTTP URL. Owner license/operator/session/approval controls remain on the backend. Do not enter exchange API secrets into the URL field. A public HTTPS host is not proof it is a TTRL-authorized server: use only an address independently confirmed by the owner.

Android blocks off-origin WebView requests/navigation, file/content access, automatic popups and TLS certificate exceptions. JavaScript and DOM storage are enabled to run the existing terminal. Connection changes clear WebView history/cache/cookies/storage. System certificate trust is used, without TLS pinning or mTLS client-certificate provisioning. Backend deployments requiring a client certificate are **not supported by this client yet**. Server-side owner approval remains necessary; client packaging does not create new permission.

No update service, push notifications, biometrics, native secure credential vault, production release signing, offline trading, app-store publication or mobile accessibility/usability certification is included. The legacy target SDK must be upgraded against a current SDK and device-tested before a public store release.

### Local rebuild

`native/android/build.py` is Linux-only and checks exact recorded tool hashes before compiling. It uses a full Java 21 JDK, Python 3, and these separately obtained tools. It performs no downloads, accepts no SDK licenses, creates no signing identity and never invokes CI.

| Filename in tool directory | Source |
| --- | --- |
| `android.jar` | Maven Central `com.google.android:android:4.1.1.4` (compile stubs for APIs used) |
| `aapt2.jar` | Google Maven `com.android.tools.build:aapt2:8.7.3-12006047:linux` |
| `r8.jar` | Google Maven `com.android.tools:r8:8.7.18` |
| `apksig.jar` | Google Maven `com.android.tools.build:apksig:8.7.3` |

Expected SHA-256 values are in `build.py`; recorded hashes establish exact inputs used here, not an independently signed upstream attestation. Tool jars are not bundled. Supply an external PKCS12 keystore with alias `ttrl-demo`, and set `TTRL_APK_STORE_PASSWORD` securely in the process environment (not in source or command-line arguments). Rebuild to a **new** output path:

```sh
python3 native/android/build.py --tools /outside/tool-directory --keystore /outside/owner-demo.p12 --output /outside/new-demo.apk
```

Production owner signing custody/rotation and current-SDK migration remain separate release tasks. Do not publish keystores or passwords.

## iOS

Open `native/ios/TTRLClient.xcodeproj` on a Mac with Xcode, select your own signing team and a unique bundle ID if required, then build/test on your registered device. The source targets iOS 16+, uses a nonpersistent WebKit data store, HTTPS origin validation and same-origin top-level navigation, without a JavaScript/native signing bridge or TLS bypass. WebKit subresource networking is governed by the page and Apple's transport security; a custom subresource allowlist and mTLS client-certificate provisioning are not implemented.

The project has **not** been built or typechecked here. A developer must resolve any platform build findings, test real navigation/authentication, provide production app icons/privacy information and archive/export with the appropriate signing/provisioning. A source ZIP, `.app` directory or simulator file is not an installable IPA. No placeholder IPA has been created.

Official references:
- https://developer.android.com/build/building-cmdline
- https://developer.android.com/tools/apksigner
- https://developer.apple.com/documentation/xcode/distributing-apps-to-your-development-devices
- https://help.apple.com/xcode/mac/current/en.lproj/dev23ea8b877.html

All clients remain paper research software. Actual-money order submission/cancellation/settlement is incomplete and locked. No app-store approval, device-runtime proof, commercial valuation premium or screenshot/video proof is implied by a successful cross-build.

## Offline setup diagnostics — 3 December 2026

Use root `CHECK_SETUP_WINDOWS.bat` or `python3 scripts/setup_check.py` for all current setup blockers together. `--json` prints a redacted support report. Root `START_WINDOWS.bat` now checks configuration before startup; the existing EXE still relies on the backend's original authorization gates. See [docs/SETUP_CHECK.md](../docs/SETUP_CHECK.md). This check does not deploy or test the HTTPS endpoint required by the mobile client.
