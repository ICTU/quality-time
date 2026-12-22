# update-time: allow[hash-drift]
FROM mongo:9.0.9@sha256:798193aa1672bb8afd04afd2d1cca5db88e9f2f4a269215e984fbb9ecebcdee5

LABEL maintainer="Quality-time team <quality-time@ictu.nl>"
LABEL description="Quality-time database"

# Harden the base MongoDB image: remove unused tooling that ships known vulnerabilities, upgrade libraries to the
# latest Ubuntu security fixes ahead of the base image, and make the data directories group-writable so the container
# can run as a non-root/arbitrary UID. The upgrades are guarded to fail the build once the base image makes them
# redundant. See README.md ("Container hardening") for the full rationale, CVE references, and when each workaround
# can be removed. The DL3008 ignore is explained there too.
# hadolint ignore=DL3008
RUN fix="remove the manual upgrade from this Dockerfile." && \
    redundant=0 && \
    set -- && \
    for spec in \
        bsdutils=1:2.41.3-3ubuntu2.4 \
        dpkg=1.23.7ubuntu1.1 \
        gcc-16-base=16-20260322-1ubuntu1.1 \
        jq=1.8.1-4ubuntu2.2 \
        libblkid1=2.41.3-3ubuntu2.4 \
        libc-bin=2.43-2ubuntu2.8 \
        libc-gconv-modules-extra=2.43-2ubuntu2.8 \
        libc6=2.43-2ubuntu2.8 \
        libcurl4t64=8.18.0-1ubuntu2.9 \
        libgcc-s1=16-20260322-1ubuntu1.1 \
        libgssapi-krb5-2=1.22.1-2ubuntu4.4 \
        libjq1=1.8.1-4ubuntu2.2 \
        libk5crypto3=1.22.1-2ubuntu4.4 \
        libkrb5-3=1.22.1-2ubuntu4.4 \
        libkrb5support0=1.22.1-2ubuntu4.4 \
        libmount1=2.41.3-3ubuntu2.4 \
        libsmartcols1=2.41.3-3ubuntu2.4 \
        libstdc++6=16-20260322-1ubuntu1.1 \
        libuuid1=2.41.3-3ubuntu2.4 \
        libzstd1=1.5.7+dfsg-3ubuntu0.1 \
        login=1:4.16.0-2+really2.41.3-3ubuntu2.4 \
        login.defs=1:4.17.4-2ubuntu3.1 \
        mount=2.41.3-3ubuntu2.4 \
        passwd=1:4.17.4-2ubuntu3.1 \
        perl-base=5.40.1-7ubuntu0.6 \
        rust-coreutils=0.10.0-1ubuntu2~26.04.2 \
        tar=1.35+dfsg-4ubuntu0.5 \
        util-linux=2.41.3-3ubuntu2.4; \
    do \
        package="${spec%%=*}"; \
        if ! installed="$(dpkg-query --showformat='${Version}' --show "$package" 2>/dev/null)"; then \
            echo "ERROR: base image no longer ships $package; $fix" >&2; \
            redundant=1; \
        elif dpkg --compare-versions "$installed" ge "${spec#*=}"; then \
            echo "ERROR: base image already ships $package $installed; $fix" >&2; \
            redundant=1; \
        else \
            set -- "$@" "$package"; \
        fi; \
    done && \
    [ "$redundant" -eq 0 ] && \
    apt-get --option Acquire::Retries=3 update && \
    apt-get purge --yes mongodb-database-tools mongodb-org-database-tools-extra krb5-locales && \
    apt-get purge --yes --allow-remove-essential ncurses-bin gzip && \
    apt-get --option Acquire::Retries=3 install --only-upgrade --yes --no-install-recommends "$@" && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/* && \
    rm -rf /usr/bin/pebble /var/lib/pebble && \
    rm -rf /usr/local/bin/gosu && \
    rm -rf /opt/js-yaml /js-yaml.js && \
    chgrp -R 0 /data/db /data/configdb && \
    chmod -R g=u /data/db /data/configdb

# Run as the non-root MongoDB user by default; see README.md ("Runtime user") for overriding the UID.
USER 999

# Log less than mongod does by default; see README.md ("Logging").
CMD ["mongod", "--quiet", "--wiredTigerEngineConfigString=verbose=[]"]
