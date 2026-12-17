# *Quality-time* database

See the [software documentation](https://quality-time.readthedocs.io/en/latest/software.html#database).

## Container hardening

The `Dockerfile` starts from the official `mongo` image and hardens it in one `RUN` instruction: it purges tooling
*Quality-time* does not use, upgrades packages with security fixes the base image does not ship yet, and makes the data
directories group-writable so the container can run as a non-root user. This section is the maintenance guide for that
instruction.

### Removals

Removals are deliberately unguarded: `apt-get purge` succeeds on a package that is not installed and `rm -rf` on a path
that is already gone, so a removal silently becomes a no-op once the base image stops shipping its target. Removing a
package deletes the vulnerable code outright, so it is preferred over upgrading whenever nothing needs the package.

- **`mongodb-database-tools` and `mongodb-org-database-tools-extra`** (`mongodump`, `mongorestore`, `mongoexport`,
  `mongostat`, and so on). The components connect via PyMongo and backups use a separate `mongo` container (see the
  deployment documentation), so only `mongod` and `mongosh` — needed by the entrypoint to create the root user — are
  kept. Purging these also removes the `mongodb-org-database` and `mongodb-org-tools` metapackages that depend on them.
- **`ncurses-bin`**, for [CVE-2025-69720](https://www.cve.org/CVERecord?id=CVE-2025-69720), which is in the `infocmp`
  binary itself. It ships terminal tools only (`tic`, `infocmp`, `tput`, `clear`, `reset`), nothing installed depends
  on it, and `mongod` and `mongosh` do not need it.
- **`gzip`**, for [CVE-2026-41991](https://www.cve.org/CVERecord?id=CVE-2026-41991) and
  [CVE-2026-41992](https://www.cve.org/CVERecord?id=CVE-2026-41992), both in the `gzip` binaries themselves. `mongod`
  links its own compression libraries, and nothing installed depends on the package.
- **`krb5-locales`**, for Kerberos CVEs. It ships only translations of Kerberos messages, and `libkrb5-3` merely
  recommends it.
- **`/usr/bin/pebble` and `/var/lib/pebble`**, for [CVE-2026-97054](https://www.cve.org/CVERecord?id=CVE-2026-97054)
  in the Go standard library it is built with. The `ubuntu` base image is built with Rockcraft, which adds Canonical's
  Pebble service manager outside of `dpkg`; the `mongo` entrypoint starts `mongod` directly and never uses it.
- **`/usr/local/bin/gosu`**, made redundant by running as a non-root user with data directories owned by the root
  group (GID 0) and group-writable, which also lets the container run as the arbitrary high UID that platforms such as
  OpenShift assign.
- **`/opt/js-yaml` and the `/js-yaml.js` symlink**, for
  [GHSA-5p4m-2wfm-xmqj](https://github.com/advisories/GHSA-5p4m-2wfm-xmqj), which was never backported to the vendored
  js-yaml 3.13.1 browser bundle. The entrypoint uses the bundle only for `mongod --config <file>`, a path neither the
  compose file nor the Helm chart (neither sets a `command` or `args`) takes.

`ncurses-bin` and `gzip` are marked essential, hence `--allow-remove-essential`; that is safe because the container
never installs packages at runtime.

**Trade-off:** the image no longer accepts `mongod --config <file>`. The entrypoint reports
`error: unexpected "js-yaml.js" output while parsing config` and exits non-zero, so configure `mongod` with
command-line flags instead.

### Library upgrades

The `Dockerfile` upgrades packages that the base image ships without the latest Ubuntu security fixes and that cannot be
removed because something installed needs them. The `Dockerfile` lists each package with the version that fixes it.
Packages that look removable but are not:

- `perl-base`: `debconf` and `adduser`, which the maintainer scripts of the purges above run, are Perl scripts.
- `jq`: the entrypoint uses it to escape the root username and password when creating the root user.
- `diffutils`, even though it is only needed at build time: `dpkg` requires `/usr/bin/diff`, so the very next
  `dpkg --configure` fails with "expected program not found in PATH" and the purges above cannot complete. Verified —
  do not retry.

Trivy matches on the *source* version, so one Ubuntu notice yields a finding per binary package, and it reports a
package whose source is vulnerable even when the vulnerable binary is not installed. For example, `gpgv` ships only
`/usr/bin/gpgv`, not the `gpgsm` its CVE was in. Such findings still need the package upgraded, because a package
upgrade is the only fix on offer.

The upgrade step uses `apt-get --option Acquire::Retries=3` because the base image configures no retries, and CI builds
this image in four workflows in parallel, so a single `archive.ubuntu.com` hiccup — a 503, a reset connection, a hash
sum mismatch — would abort the build with apt's exit code 100 and not reproduce. It needs `hadolint ignore=DL3008`
because `--only-upgrade` pulls the latest patch rather than a pinned version.

**When a scan reports a new vulnerability.** Prefer bumping the base image; the `mongo` image usually picks up Ubuntu
security fixes within days. Purge the package if nothing installed depends on it (see *Removals*). Only if neither
works, add the package and its fixed version to the upgrade step.

**When the guard fails the build.** Each upgrade is guarded by its fixed version, so the build fails once the base image
ships that version. Remove the package from the upgrade step. If no packages are left, remove the guard, the
`apt-get install --only-upgrade` step, and the `apt-get update` that feeds it; reintroduce them as described above when
needed.

### Logging

The `CMD` starts `mongod` with two flags that reduce its logging, because the official image starts `mongod` without
flags:

- **`--quiet`** suppresses connection events and replication activity.
- **`--wiredTigerEngineConfigString=verbose=[]`** suppresses the WiredTiger progress messages. `mongod` configures
  WiredTiger with `verbose=[recovery_progress:1,checkpoint_progress:1,...]`, so WiredTiger logs several lines for every
  checkpoint, which it makes every minute while data is being written, and many lines on every start-up. Info is the
  lowest severity `mongod` has, so `logComponentVerbosity` can't silence these. `mongod` appends the configured string
  to its own WiredTiger configuration, and the empty list replaces the generated one. WiredTiger then uses its default
  level, notice, for every category, and still logs warnings and errors. Setting a category to a lower level doesn't
  work, because WiredTiger rejects levels below info. Verified with `mongo:9.0.4`.

### Runtime user

The container runs as the non-root MongoDB user (UID 999) by default. Platforms that require a UID >= 1000 can override
this with a `securityContext` (see the deployment documentation); the data directories are group-writable for GID 0.
