# Container security | 2026-12-13 hardening

**Release blocked.** The [deduplicated inventory](phase18-vulnerabilities.csv) records all 255 IDs, images, affected component versions, scanner fixes, exposure, conditions and remaining risk. [Image evidence](phase18-image-evidence.json) records hashes of the ten reports and inventories. Local CycloneDX files are under artifacts/phase18 and artifacts/phase18/hardening.

| Image | Before critical / high | After critical / high | Unique critical or high before / after | Docker MB before / after | SBOM components before / after |
|---|---|---|---|---|---|
| PostgreSQL | 1 / 58 | 0 / 0 | 55 / 0 | 420 / 435 | 51 / 46 |
| nginx | 0 / 3 | 0 / 0 | 1 / 0 | 102 / 103 | 72 / 72 |
| API | 0 / 56 | 0 / 47 | 15 / 11 | 402 / 443 | 127 / 127 |
| ASR | 0 / 56 | 0 / 47 | 15 / 11 | 834 / 875 | 143 / 143 |
| Web | 0 / 22 | 0 / 0 | 22 / 0 | 323 / 323 | 186 / 40 |

Trivy 0.77.0 scanned exported Linux images with the same 2026-12-13 07:11 UTC database, no severity exclusions or unfixed filter. The comparison uses vulnerability JSON. SBOM counts can vary with generation method. Total matches changed from 673 to 392. Deduplicating by advisory ID gives 1 critical, 89 high, 96 medium, 50 low and 19 unknown before, then 0 critical, 11 high, 37 medium, 36 low and 13 unknown. Trivy warned Alpine 3.25 lacked lifecycle metadata but detected the distribution and performed package analysis. Refresh feeds before release.

## Remediation

- [GO-2026-4337](https://pkg.go.dev/vuln/GO-2026-4337) requires TLS session resumption after CA trust configuration changes. The vulnerable Go version was in gosu. No evidence established use of that TLS path by the helper. The [official entrypoint](https://github.com/docker-library/postgres/blob/master/docker-entrypoint.sh) uses gosu for the UID 0 transition. Upgraded from 16.15 to 16.16 within [major 16](https://www.postgresql.org/support/versioning/), removed gosu from the runtime filesystem, and start as UID 70 with dropped capabilities and new correctly owned storage. The Alpine refresh also addressed prior Kerberos, OpenSSL and XML matches.
- Updated BusyBox and related nginx packages from [Alpine](https://secdb.alpinelinux.org/). BusyBox httpd is separate from nginx. Removed npm, its node-tar and package manager launchers from the web runtime. The builder still uses npm ci with lifecycle scripts disabled. Monitor [node-tar advisories](https://github.com/isaacs/node-tar/security/advisories) in the build environment. Later layer deletions leave the upstream layers and their storage cost intact.
- Both Python images take signed Debian 13 updates including glibc, OpenSSL and zstd. The patch layers increase size. Smaller runtime bases require fresh native codec, wheel, database and inference qualification. No major runtime change or package database manipulation. Application dependency audits remain clear within tested scope.

## Eleven remaining high advisories

Each affects both Python images. No compatible fixed version appeared in the scanned release or the available stable security updates. Keep each release blocking until remediated or independently dispositioned. Package association alone does not establish reachability.

| Debian source | IDs | Matches | Exposure |
|---|---:|---:|---|
| [util-linux](https://security-tracker.debian.org/tracker/source-package/util-linux) | 4 | 72 | Mount and namespace operations require privileges absent in staging. Nine package entries per ID per image. |
| [SQLite](https://security-tracker.debian.org/tracker/source-package/sqlite3) | 3 | 6 | Crafted FTS5 input, corrupt indexes or session changesets. Serving uses PostgreSQL. |
| [ACL](https://security-tracker.debian.org/tracker/CVE-2026-54369) | 1 | 2 | Sensitive ACL operations on symlinks. Private mounts and non-root execution limit exposure. |
| [ncurses](https://security-tracker.debian.org/tracker/CVE-2025-69720) | 1 | 8 | Terminal processing outside normal API and socket paths. |
| [systemd](https://security-tracker.debian.org/tracker/CVE-2026-16742) | 1 | 4 | homed is not a running service. Review linked package scope. |
| [Perl](https://security-tracker.debian.org/tracker/CVE-2026-9538) | 1 | 2 | Crafted Perl archive processing outside current audio handling. |

## Historical baseline before hardening

Local Trivy 0.77 image archive scan. Counts are affected package/advisory pairs per image including repeated packages. CycloneDX component counts come from a separate offline pass. Scanner matches require reachability review. No exceptions applied.

| Image | Components | Critical | High | Medium | Low | Unknown |
|---|---:|---:|---:|---:|---:|---:|
| nginx | 72 | 0 | 3 | 1 | 0 | 0 |
| postgres | 51 | 1 | 58 | 52 | 16 | 6 |
| sv18-api | 127 | 0 | 56 | 92 | 90 | 16 |
| sv18-asr | 143 | 0 | 56 | 92 | 90 | 16 |
| sv18-web | 186 | 0 | 22 | 6 | 0 | 0 |

Local generated SBOMs are under artifacts/phase18/*.cdx.json (Git ignored). Regenerate with the [pipeline instructions](ci-cd.md).

## Release blockers

| Severity | Package | Installed | Scanner fix | Image | Advisory IDs |
|---|---|---|---|---|---|
| CRITICAL | stdlib | v1.24.6 | 1.24.13, 1.25.7, 1.26.0-rc.3 | postgres | CVE-2025-68121 |
| HIGH | bsdutils | 1:2.41.5-0+deb13u1 | No fix listed | sv18-api | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 |
| HIGH | bsdutils | 1:2.41.5-0+deb13u1 | No fix listed | sv18-asr | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 |
| HIGH | busybox | 1.37.0-r31 | 1.37.0-r32 | nginx | CVE-2026-140044 |
| HIGH | busybox | 1.37.0-r31 | 1.37.0-r32 | postgres | CVE-2026-140044 |
| HIGH | busybox-binsh | 1.37.0-r31 | 1.37.0-r32 | nginx | CVE-2026-140044 |
| HIGH | busybox-binsh | 1.37.0-r31 | 1.37.0-r32 | postgres | CVE-2026-140044 |
| HIGH | krb5-libs | 1.22.2-r1 | 1.22.3-r0 | postgres | CVE-2026-107364, CVE-2026-112315, CVE-2026-112316, CVE-2026-112317, CVE-2026-112318, CVE-2026-112319, CVE-2026-112320, CVE-2026-112321, CVE-2026-112322, CVE-2026-112323, CVE-2026-118380, CVE-2026-119079, CVE-2026-40355, CVE-2026-40356, CVE-2026-71199, CVE-2026-71200 |
| HIGH | libacl1 | 2.3.2-2+b1 | No fix listed | sv18-api | CVE-2026-54369 |
| HIGH | libacl1 | 2.3.2-2+b1 | No fix listed | sv18-asr | CVE-2026-54369 |
| HIGH | libblkid1 | 2.41.5-0+deb13u1 | No fix listed | sv18-api | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 |
| HIGH | libblkid1 | 2.41.5-0+deb13u1 | No fix listed | sv18-asr | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 |
| HIGH | libc-bin | 2.41-12+deb13u5 | 2.41-12+deb13u6 | sv18-api | CVE-2026-136270 |
| HIGH | libc-bin | 2.41-12+deb13u5 | 2.41-12+deb13u6 | sv18-asr | CVE-2026-136270 |
| HIGH | libc6 | 2.41-12+deb13u5 | 2.41-12+deb13u6 | sv18-api | CVE-2026-136270 |
| HIGH | libc6 | 2.41-12+deb13u5 | 2.41-12+deb13u6 | sv18-asr | CVE-2026-136270 |
| HIGH | libcrypto3 | 3.5.9-r0 | 3.5.10-r0 | postgres | CVE-2026-107494 |
| HIGH | libcrypto3 | 3.5.9-r0 | 3.5.9-r2 | postgres | CVE-2026-124709 |
| HIGH | liblastlog2-2 | 2.41.5-0+deb13u1 | No fix listed | sv18-api | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 |
| HIGH | liblastlog2-2 | 2.41.5-0+deb13u1 | No fix listed | sv18-asr | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 |
| HIGH | libmount1 | 2.41.5-0+deb13u1 | No fix listed | sv18-api | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 |
| HIGH | libmount1 | 2.41.5-0+deb13u1 | No fix listed | sv18-asr | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 |
| HIGH | libncursesw6 | 6.5+20250216-2 | No fix listed | sv18-api | CVE-2025-69720 |
| HIGH | libncursesw6 | 6.5+20250216-2 | No fix listed | sv18-asr | CVE-2025-69720 |
| HIGH | libsmartcols1 | 2.41.5-0+deb13u1 | No fix listed | sv18-api | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 |
| HIGH | libsmartcols1 | 2.41.5-0+deb13u1 | No fix listed | sv18-asr | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 |
| HIGH | libsqlite3-0 | 3.46.1-7+deb13u2 | No fix listed | sv18-api | CVE-2026-119373, CVE-2026-119374, CVE-2026-119379 |
| HIGH | libsqlite3-0 | 3.46.1-7+deb13u2 | No fix listed | sv18-asr | CVE-2026-119373, CVE-2026-119374, CVE-2026-119379 |
| HIGH | libssl3 | 3.5.9-r0 | 3.5.10-r0 | postgres | CVE-2026-107494 |
| HIGH | libssl3 | 3.5.9-r0 | 3.5.9-r2 | postgres | CVE-2026-124709 |
| HIGH | libssl3t64 | 3.5.9-1~deb13u1 | 3.5.10-1~deb13u1 | sv18-api | CVE-2026-107494, CVE-2026-124709 |
| HIGH | libssl3t64 | 3.5.9-1~deb13u1 | 3.5.10-1~deb13u1 | sv18-asr | CVE-2026-107494, CVE-2026-124709 |
| HIGH | libsystemd0 | 257.13-1~deb13u1 | No fix listed | sv18-api | CVE-2026-16742 |
| HIGH | libsystemd0 | 257.13-1~deb13u1 | No fix listed | sv18-asr | CVE-2026-16742 |
| HIGH | libtinfo6 | 6.5+20250216-2 | No fix listed | sv18-api | CVE-2025-69720 |
| HIGH | libtinfo6 | 6.5+20250216-2 | No fix listed | sv18-asr | CVE-2025-69720 |
| HIGH | libudev1 | 257.13-1~deb13u1 | No fix listed | sv18-api | CVE-2026-16742 |
| HIGH | libudev1 | 257.13-1~deb13u1 | No fix listed | sv18-asr | CVE-2026-16742 |
| HIGH | libuuid1 | 2.41.5-0+deb13u1 | No fix listed | sv18-api | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 |
| HIGH | libuuid1 | 2.41.5-0+deb13u1 | No fix listed | sv18-asr | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 |
| HIGH | libxml2 | 2.13.9-r2 | 2.13.9-r3 | postgres | CVE-2026-86144 |
| HIGH | libxml2 | 2.13.9-r2 | 2.13.9-r4 | postgres | CVE-2026-86138, CVE-2026-86139, CVE-2026-86140, CVE-2026-86142, CVE-2026-86143 |
| HIGH | libxml2 | 2.13.9-r2 | 2.13.9-r5 | postgres | CVE-2026-11979 |
| HIGH | libxslt | 1.1.43-r3 | 1.1.43-r4 | postgres | CVE-2026-125350, CVE-2026-87636, CVE-2026-9947 |
| HIGH | libzstd1 | 1.5.7+dfsg-1 | 1.5.7+dfsg-1+deb13u1 | sv18-api | CVE-2026-124851 |
| HIGH | libzstd1 | 1.5.7+dfsg-1 | 1.5.7+dfsg-1+deb13u1 | sv18-asr | CVE-2026-124851 |
| HIGH | login | 1:4.16.0-2+really2.41.5-0+deb13u1 | No fix listed | sv18-api | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 |
| HIGH | login | 1:4.16.0-2+really2.41.5-0+deb13u1 | No fix listed | sv18-asr | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 |
| HIGH | mount | 2.41.5-0+deb13u1 | No fix listed | sv18-api | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 |
| HIGH | mount | 2.41.5-0+deb13u1 | No fix listed | sv18-asr | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 |
| HIGH | ncurses-base | 6.5+20250216-2 | No fix listed | sv18-api | CVE-2025-69720 |
| HIGH | ncurses-base | 6.5+20250216-2 | No fix listed | sv18-asr | CVE-2025-69720 |
| HIGH | ncurses-bin | 6.5+20250216-2 | No fix listed | sv18-api | CVE-2025-69720 |
| HIGH | ncurses-bin | 6.5+20250216-2 | No fix listed | sv18-asr | CVE-2025-69720 |
| HIGH | openssl | 3.5.9-1~deb13u1 | 3.5.10-1~deb13u1 | sv18-api | CVE-2026-107494, CVE-2026-124709 |
| HIGH | openssl | 3.5.9-1~deb13u1 | 3.5.10-1~deb13u1 | sv18-asr | CVE-2026-107494, CVE-2026-124709 |
| HIGH | openssl-provider-legacy | 3.5.9-1~deb13u1 | 3.5.10-1~deb13u1 | sv18-api | CVE-2026-107494, CVE-2026-124709 |
| HIGH | openssl-provider-legacy | 3.5.9-1~deb13u1 | 3.5.10-1~deb13u1 | sv18-asr | CVE-2026-107494, CVE-2026-124709 |
| HIGH | perl-base | 5.40.1-6+deb13u1 | No fix listed | sv18-api | CVE-2026-9538 |
| HIGH | perl-base | 5.40.1-6+deb13u1 | No fix listed | sv18-asr | CVE-2026-9538 |
| HIGH | ssl_client | 1.37.0-r31 | 1.37.0-r32 | nginx | CVE-2026-140044 |
| HIGH | ssl_client | 1.37.0-r31 | 1.37.0-r32 | postgres | CVE-2026-140044 |
| HIGH | stdlib | v1.24.6 | 1.24.11, 1.25.5 | postgres | CVE-2025-61729 |
| HIGH | stdlib | v1.24.6 | 1.24.12, 1.25.6 | postgres | CVE-2025-61726 |
| HIGH | stdlib | v1.24.6 | 1.25.10, 1.26.3 | postgres | CVE-2026-33811, CVE-2026-33814, CVE-2026-39820, CVE-2026-39836, CVE-2026-42499 |
| HIGH | stdlib | v1.24.6 | 1.25.11, 1.26.4 | postgres | CVE-2026-27145, CVE-2026-42504 |
| HIGH | stdlib | v1.24.6 | 1.25.12, 1.26.5, 1.27.0-rc.2 | postgres | CVE-2026-39822 |
| HIGH | stdlib | v1.24.6 | 1.25.13, 1.26.6, 1.27.0-rc.3 | postgres | CVE-2026-33818, CVE-2026-39821, CVE-2026-56853, CVE-2026-56858, CVE-2026-56859, CVE-2026-56860, CVE-2026-56862 |
| HIGH | stdlib | v1.24.6 | 1.25.8, 1.26.1 | postgres | CVE-2026-25679 |
| HIGH | stdlib | v1.24.6 | 1.25.9, 1.26.2 | postgres | CVE-2026-32280, CVE-2026-32281, CVE-2026-32283 |
| HIGH | stdlib | v1.24.6 | 1.26.10, 1.27.3 | postgres | CVE-2026-111943 |
| HIGH | stdlib | v1.24.6 | 1.26.9, 1.27.2 | postgres | CVE-2026-78667, CVE-2026-78669, CVE-2026-97031 |
| HIGH | tar | 7.5.22 | 7.5.24 | sv18-web | CVE-2026-140242 |
| HIGH | tar | 7.5.22 | 8.0.0 | sv18-web | CVE-2026-140118, CVE-2026-140119, CVE-2026-140229, CVE-2026-140230, CVE-2026-140231, CVE-2026-140234, CVE-2026-140235, CVE-2026-140236, CVE-2026-140238, CVE-2026-140239, CVE-2026-140241, CVE-2026-140244, CVE-2026-140245, CVE-2026-140246, CVE-2026-140247, CVE-2026-140248, CVE-2026-140249, CVE-2026-140250, CVE-2026-140251, CVE-2026-140252 |
| HIGH | tar | 7.5.22 | 8.0.2 | sv18-web | CVE-2026-140240 |
| HIGH | util-linux | 2.41.5-0+deb13u1 | No fix listed | sv18-api | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 |
| HIGH | util-linux | 2.41.5-0+deb13u1 | No fix listed | sv18-asr | CVE-2026-76642, CVE-2026-78408, CVE-2026-78409, CVE-2026-78410 |

## Exposure and disposition

The PostgreSQL image includes gosu built with Go 1.24.6. [Go's advisory](https://pkg.go.dev/vuln/GO-2026-4337) concerns TLS resumption. A match in a privilege-switching helper does not prove that the server or helper uses the affected path. Require a refreshed image, package review and rescan. Debian libc and OpenSSL enter the API and worker runtime. The worker has no network, but processes untrusted inputs. Nginx receives traffic and its Alpine utilities require an updated base. Web tar matches occur in image tooling and require base cleanup or a patched packaging tool. Avoid changing the application dependency graph without compatibility testing. No waiver. Rebuild, rerun smoke and rescan before any release.

The 54-entry ASR lock includes the API pins. pip-audit 2.10.1 found no known advisories on these entries, and npm audit --omit=dev found zero for the web app. Coverage excludes arbitrary build scripts, unpublished advisories, historical layers and disabled research inference. Keep research isolated. Trivy secret scan returned zero on the reviewed source copy. No full-history certification. Docker daemon access exposes staging environment values. Require a private local daemon and throwaway secrets. Production still needs least-privilege DB roles, secret delivery, rotation exercises, SBOM review, hash-locked wheels and signed provenance.
