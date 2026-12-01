# Source ZIP handover

Prepared by Mosin Liyakat Shaikh · T TECHNOLOGY RESEARCH LAB · 1 December 2026.

This archive includes the current Python backend, React source, compiled web client, test suite, launchers, architecture/design documents and local verification evidence. RELEASE.json inside the ZIP records the exact source commit and SHA-256 of each packaged repository file. It deliberately excludes dependencies, private signing keys, deployment licenses, client credentials, databases and local activation files.

This is the research/paper-trading software source distribution. Real-money execution is not implemented. Native Android/iOS/Windows installers are not included. Shell/Windows launchers are scripts, not signed APK/EXE binaries. Trust Wallet support is permission-bound public-address observation, not custody or transaction signing.

Read README.md, deployment.md, docs/OWNER_SECURITY.md and docs/FOUNDER_APPROVAL_WORKSPACE.md. Official startup requires owner root provisioning, installation/license setup and operator authentication. The source is intentionally not shipped with an activated owner identity or reusable test credentials. The compiled web client still needs its Python backend; opening index.html alone is not the full terminal.

Local developer dependencies: Python with requirements.txt; Node/npm with package-lock.json. Install with `python3 -m pip install -r requirements.txt` and `npm ci`. Local verification commands: `python3 -m unittest discover -s tests -p 'test_*.py'`, `npm run test:wallet`, `npm run test:sites`, `npm run test:approvals`, `npm run build`. These do not dispatch CI. Runtime setup and owner approval remain described in deployment.md.

Most recent provider proofs use mocked data/simulated clocks. They do not certify sustained real-exchange operation or profitable performance. Historical screenshots are retained as evidence of earlier builds; a new rendered screenshot is pending because browser preview access is blocked.
