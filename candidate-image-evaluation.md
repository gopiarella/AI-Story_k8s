# Python base image candidate evaluation

Run date: 2026-12-31. Architecture: linux/amd64. Grype: v0.122.1, `--fail-on high`. Application requirements were unchanged. All images used the existing Gunicorn command, port 8080, and UID 10001; all `/healthz` checks passed.

## Build and connectivity notes

- DNS resolved both `pypi.org` and `files.pythonhosted.org`; direct Windows TCP 443 tests failed, while HTTPS requests from Docker containers succeeded. `pypi.org` returned HTTP 200, wheel metadata returned HTTP 200, and a ranged wheel request returned HTTP 206.
- Full test downloads of urllib3 (137 KB), Pillow (7.1 MB), and lxml (5.1 MB) succeeded. During pip builds, transfers intermittently stalled and one response failed PyPI SHA-256 verification. No HTTP 429/package-size limit was observed.
- BuildKit `RUN` steps had no proxy environment variables. Docker daemon proxy settings were present, so the evidence points to intermittent Docker/BuildKit egress to the package CDN, not DNS or a confirmed proxy misconfiguration.
- Reliable evaluation path: resolve the unchanged requirements, download platform-compatible wheels with resumable transfers, verify each file against the SHA-256 published by PyPI, then install offline in BuildKit. BuildKit cache mounts were used; the verified wheelhouse prevented repeated network fetches during image builds.

## Results

| Candidate | Local image size (bytes) | `/healthz` | High match rows | Critical match rows | Unique High/Critical CVEs | Grype result |
|---|---:|---|---:|---:|---:|---|
| Python 3.12 Alpine 3.25 | 46,128,649 | PASS | 5 | 0 | 2 | FAIL (exit code 2) |
| Python 3.12 Bookworm slim | 69,899,408 | PASS | 94 | 5 | 44 | FAIL (exit code 2) |
| Python 3.12 Trixie slim | 67,930,374 | PASS | 68 | 2 | 25 | FAIL (exit code 2) |

All three images fail the unchanged High threshold. Grype reported no fixed versions for any listed High/Critical match at scan time. Debian findings are OS packages; Alpine findings are OS packages. No Python dependency was reported High/Critical.

## Python 3.12 Alpine 3.25 findings

- **High CVE-2026-120664** — libcrypto3@3.5.10-r0, libssl3@3.5.10-r0; fixed version: none reported
- **High CVE-2026-157324** — busybox@1.38.0-r13, busybox-binsh@1.38.0-r13, ssl_client@1.38.0-r13; fixed version: none reported

## Python 3.12 Bookworm slim findings

- **High CVE-2025-13151** — libtasn1-6@4.19.0-2+deb12u1; fixed version: none reported
- **High CVE-2025-69720** — libncursesw6@6.4-4, libtinfo6@6.4-4, ncurses-base@6.4-4, ncurses-bin@6.4-4; fixed version: none reported
- **Critical CVE-2025-7458** — libsqlite3-0@3.40.1-2+deb12u2; fixed version: none reported
- **High CVE-2026-102010** — gcc-12-base@12.2.0-14+deb12u1, libgcc-s1@12.2.0-14+deb12u1, libstdc++6@12.2.0-14+deb12u1; fixed version: none reported
- **High CVE-2026-107493** — libssl3@3.0.22-1~deb12u2, openssl@3.0.22-1~deb12u2; fixed version: none reported
- **High CVE-2026-107496** — libssl3@3.0.22-1~deb12u2, openssl@3.0.22-1~deb12u2; fixed version: none reported
- **High CVE-2026-107778** — libgssapi-krb5-2@1.20.1-2+deb12u5, libk5crypto3@1.20.1-2+deb12u5, libkrb5-3@1.20.1-2+deb12u5, libkrb5support0@1.20.1-2+deb12u5; fixed version: none reported
- **High CVE-2026-111423** — libgssapi-krb5-2@1.20.1-2+deb12u5, libk5crypto3@1.20.1-2+deb12u5, libkrb5-3@1.20.1-2+deb12u5, libkrb5support0@1.20.1-2+deb12u5; fixed version: none reported
- **High CVE-2026-112314** — libgssapi-krb5-2@1.20.1-2+deb12u5, libk5crypto3@1.20.1-2+deb12u5, libkrb5-3@1.20.1-2+deb12u5, libkrb5support0@1.20.1-2+deb12u5; fixed version: none reported
- **High CVE-2026-112320** — libgssapi-krb5-2@1.20.1-2+deb12u5, libk5crypto3@1.20.1-2+deb12u5, libkrb5-3@1.20.1-2+deb12u5, libkrb5support0@1.20.1-2+deb12u5; fixed version: none reported
- **High CVE-2026-112321** — libgssapi-krb5-2@1.20.1-2+deb12u5, libk5crypto3@1.20.1-2+deb12u5, libkrb5-3@1.20.1-2+deb12u5, libkrb5support0@1.20.1-2+deb12u5; fixed version: none reported
- **High CVE-2026-112322** — libgssapi-krb5-2@1.20.1-2+deb12u5, libk5crypto3@1.20.1-2+deb12u5, libkrb5-3@1.20.1-2+deb12u5, libkrb5support0@1.20.1-2+deb12u5; fixed version: none reported
- **High CVE-2026-112323** — libgssapi-krb5-2@1.20.1-2+deb12u5, libk5crypto3@1.20.1-2+deb12u5, libkrb5-3@1.20.1-2+deb12u5, libkrb5support0@1.20.1-2+deb12u5; fixed version: none reported
- **High CVE-2026-11824** — libsqlite3-0@3.40.1-2+deb12u2; fixed version: none reported
- **High CVE-2026-119079** — libgssapi-krb5-2@1.20.1-2+deb12u5, libk5crypto3@1.20.1-2+deb12u5, libkrb5-3@1.20.1-2+deb12u5, libkrb5support0@1.20.1-2+deb12u5; fixed version: none reported
- **High CVE-2026-119373** — libsqlite3-0@3.40.1-2+deb12u2; fixed version: none reported
- **High CVE-2026-119379** — libsqlite3-0@3.40.1-2+deb12u2; fixed version: none reported
- **High CVE-2026-119586** — libsqlite3-0@3.40.1-2+deb12u2; fixed version: none reported
- **High CVE-2026-120664** — libssl3@3.0.22-1~deb12u2, openssl@3.0.22-1~deb12u2; fixed version: none reported
- **High CVE-2026-137717** — libgssapi-krb5-2@1.20.1-2+deb12u5, libk5crypto3@1.20.1-2+deb12u5, libkrb5-3@1.20.1-2+deb12u5, libkrb5support0@1.20.1-2+deb12u5; fixed version: none reported
- **High CVE-2026-144713** — libgssapi-krb5-2@1.20.1-2+deb12u5, libk5crypto3@1.20.1-2+deb12u5, libkrb5-3@1.20.1-2+deb12u5, libkrb5support0@1.20.1-2+deb12u5; fixed version: none reported
- **High CVE-2026-144714** — libgssapi-krb5-2@1.20.1-2+deb12u5, libk5crypto3@1.20.1-2+deb12u5, libkrb5-3@1.20.1-2+deb12u5, libkrb5support0@1.20.1-2+deb12u5; fixed version: none reported
- **High CVE-2026-144715** — libgssapi-krb5-2@1.20.1-2+deb12u5, libk5crypto3@1.20.1-2+deb12u5, libkrb5-3@1.20.1-2+deb12u5, libkrb5support0@1.20.1-2+deb12u5; fixed version: none reported
- **High CVE-2026-146837** — libc6@2.36-9+deb12u15, libc-bin@2.36-9+deb12u15; fixed version: none reported
- **High CVE-2026-146838** — libc6@2.36-9+deb12u15, libc-bin@2.36-9+deb12u15; fixed version: none reported
- **High CVE-2026-148636** — perl-base@5.36.0-7+deb12u4; fixed version: none reported
- **Critical CVE-2026-151128** — perl-base@5.36.0-7+deb12u4; fixed version: none reported
- **Critical CVE-2026-151129** — perl-base@5.36.0-7+deb12u4; fixed version: none reported
- **High CVE-2026-154739** — libsqlite3-0@3.40.1-2+deb12u2; fixed version: none reported
- **High CVE-2026-154740** — libsqlite3-0@3.40.1-2+deb12u2; fixed version: none reported
- **High CVE-2026-159452** — libsqlite3-0@3.40.1-2+deb12u2; fixed version: none reported
- **High CVE-2026-19499** — libc6@2.36-9+deb12u15, libc-bin@2.36-9+deb12u15; fixed version: none reported
- **High CVE-2026-41992** — gzip@1.12-1; fixed version: none reported
- **High CVE-2026-5435** — libc6@2.36-9+deb12u15, libc-bin@2.36-9+deb12u15; fixed version: none reported
- **High CVE-2026-54369** — libacl1@2.3.1-3; fixed version: none reported
- **High CVE-2026-54370** — libacl1@2.3.1-3; fixed version: none reported
- **Critical CVE-2026-5450** — libc6@2.36-9+deb12u15, libc-bin@2.36-9+deb12u15; fixed version: none reported
- **High CVE-2026-5928** — libc6@2.36-9+deb12u15, libc-bin@2.36-9+deb12u15; fixed version: none reported
- **High CVE-2026-72896** — libssl3@3.0.22-1~deb12u2, openssl@3.0.22-1~deb12u2; fixed version: none reported
- **High CVE-2026-82560** — perl-base@5.36.0-7+deb12u4; fixed version: none reported
- **High CVE-2026-84243** — libc6@2.36-9+deb12u15, libc-bin@2.36-9+deb12u15; fixed version: none reported
- **High CVE-2026-84786** — libssl3@3.0.22-1~deb12u2, openssl@3.0.22-1~deb12u2; fixed version: none reported
- **High CVE-2026-9538** — perl-base@5.36.0-7+deb12u4; fixed version: none reported
- **High CVE-2026-95619** — gcc-12-base@12.2.0-14+deb12u1, libgcc-s1@12.2.0-14+deb12u1, libstdc++6@12.2.0-14+deb12u1; fixed version: none reported

## Python 3.12 Trixie slim findings

- **High CVE-2025-69720** — libncursesw6@6.5+20250216-2, libtinfo6@6.5+20250216-2, ncurses-base@6.5+20250216-2, ncurses-bin@6.5+20250216-2; fixed version: none reported
- **High CVE-2026-102010** — gcc-14-base@14.2.0-19, libgcc-s1@14.2.0-19, libstdc++6@14.2.0-19; fixed version: none reported
- **High CVE-2026-119373** — libsqlite3-0@3.46.1-7+deb13u2; fixed version: none reported
- **High CVE-2026-119374** — libsqlite3-0@3.46.1-7+deb13u2; fixed version: none reported
- **High CVE-2026-119379** — libsqlite3-0@3.46.1-7+deb13u2; fixed version: none reported
- **High CVE-2026-119586** — libsqlite3-0@3.46.1-7+deb13u2; fixed version: none reported
- **High CVE-2026-120664** — libssl3t64@3.5.10-1~deb13u1, openssl@3.5.10-1~deb13u1, openssl-provider-legacy@3.5.10-1~deb13u1; fixed version: none reported
- **High CVE-2026-146837** — libc6@2.41-12+deb13u6, libc-bin@2.41-12+deb13u6; fixed version: none reported
- **High CVE-2026-146838** — libc6@2.41-12+deb13u6, libc-bin@2.41-12+deb13u6; fixed version: none reported
- **High CVE-2026-148636** — perl-base@5.40.1-6+deb13u1; fixed version: none reported
- **Critical CVE-2026-151128** — perl-base@5.40.1-6+deb13u1; fixed version: none reported
- **Critical CVE-2026-151129** — perl-base@5.40.1-6+deb13u1; fixed version: none reported
- **High CVE-2026-154739** — libsqlite3-0@3.46.1-7+deb13u2; fixed version: none reported
- **High CVE-2026-154740** — libsqlite3-0@3.46.1-7+deb13u2; fixed version: none reported
- **High CVE-2026-159452** — libsqlite3-0@3.46.1-7+deb13u2; fixed version: none reported
- **High CVE-2026-54369** — libacl1@2.3.2-2+b1; fixed version: none reported
- **High CVE-2026-54370** — libacl1@2.3.2-2+b1; fixed version: none reported
- **High CVE-2026-72896** — libssl3t64@3.5.10-1~deb13u1, openssl@3.5.10-1~deb13u1, openssl-provider-legacy@3.5.10-1~deb13u1; fixed version: none reported
- **High CVE-2026-76642** — bsdutils@1:2.41.5-0+deb13u1, libblkid1@2.41.5-0+deb13u1, liblastlog2-2@2.41.5-0+deb13u1, libmount1@2.41.5-0+deb13u1, libsmartcols1@2.41.5-0+deb13u1, libuuid1@2.41.5-0+deb13u1, login@1:4.16.0-2+really2.41.5-0+deb13u1, mount@2.41.5-0+deb13u1, util-linux@2.41.5-0+deb13u1; fixed version: none reported
- **High CVE-2026-78408** — bsdutils@1:2.41.5-0+deb13u1, libblkid1@2.41.5-0+deb13u1, liblastlog2-2@2.41.5-0+deb13u1, libmount1@2.41.5-0+deb13u1, libsmartcols1@2.41.5-0+deb13u1, libuuid1@2.41.5-0+deb13u1, login@1:4.16.0-2+really2.41.5-0+deb13u1, mount@2.41.5-0+deb13u1, util-linux@2.41.5-0+deb13u1; fixed version: none reported
- **High CVE-2026-78409** — bsdutils@1:2.41.5-0+deb13u1, libblkid1@2.41.5-0+deb13u1, liblastlog2-2@2.41.5-0+deb13u1, libmount1@2.41.5-0+deb13u1, libsmartcols1@2.41.5-0+deb13u1, libuuid1@2.41.5-0+deb13u1, login@1:4.16.0-2+really2.41.5-0+deb13u1, mount@2.41.5-0+deb13u1, util-linux@2.41.5-0+deb13u1; fixed version: none reported
- **High CVE-2026-78410** — bsdutils@1:2.41.5-0+deb13u1, libblkid1@2.41.5-0+deb13u1, liblastlog2-2@2.41.5-0+deb13u1, libmount1@2.41.5-0+deb13u1, libsmartcols1@2.41.5-0+deb13u1, libuuid1@2.41.5-0+deb13u1, login@1:4.16.0-2+really2.41.5-0+deb13u1, mount@2.41.5-0+deb13u1, util-linux@2.41.5-0+deb13u1; fixed version: none reported
- **High CVE-2026-82560** — perl-base@5.40.1-6+deb13u1; fixed version: none reported
- **High CVE-2026-9538** — perl-base@5.40.1-6+deb13u1; fixed version: none reported
- **High CVE-2026-95619** — gcc-14-base@14.2.0-19, libgcc-s1@14.2.0-19, libstdc++6@14.2.0-19; fixed version: none reported

## Recommendation

Alpine 3.25 is the least-flagged candidate in this measured set (2 unique High CVEs, 5 package match rows), but it still fails Grype because BusyBox and OpenSSL findings have no fix listed. Trixie has fewer findings than Bookworm, but both Debian candidates still have Critical Perl findings and substantially more High/Critical matches. No candidate currently satisfies the gate; retain the threshold and verify distro advisories/Grype matching for the reported Debian CVEs before adopting a Debian base.
