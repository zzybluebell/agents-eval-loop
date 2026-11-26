# Dafny verifier sandbox. Dafny ships no linux/arm64 build, so this image is amd64;
# on Apple silicon it runs under emulation (slower, same results).
# The release zip is self-contained (.NET runtime + Z3 4.12.1 / 4.14.1 bundled) and is
# checked against the SHA-256 GitHub publishes for the asset.
FROM --platform=linux/amd64 ubuntu:22.04@sha256:b000e69a50ff940390233025e7a337fb8469b509e2334fa4d018ac30f3e18cdb

ARG DAFNY_VERSION=4.11.0
ARG DAFNY_SHA256=a46a9ff7cdd720f7955854c78e95df13f4cfe6b80691b05f8654fe19e8267179

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl unzip libicu70 \
    && curl -fsSL -o /tmp/dafny.zip \
       "https://github.com/dafny-lang/dafny/releases/download/v${DAFNY_VERSION}/dafny-${DAFNY_VERSION}-x64-ubuntu-22.04.zip" \
    && echo "${DAFNY_SHA256}  /tmp/dafny.zip" | sha256sum -c - \
    && unzip -q /tmp/dafny.zip -d /opt && rm /tmp/dafny.zip \
    && apt-get purge -y curl unzip && apt-get autoremove -y && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 1000 runner

# The sandbox mounts the root filesystem read-only, so .NET gets /tmp as its home.
ENV PATH=/opt/dafny:$PATH \
    HOME=/tmp \
    DOTNET_CLI_TELEMETRY_OPTOUT=1 \
    DOTNET_NOLOGO=1

USER runner
WORKDIR /work
