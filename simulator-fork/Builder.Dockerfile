# Same Debian and Rust base used by the upstream portable release build.
FROM rust@sha256:e90e846de4124376164ddfbaab4b0774c7bdeef5e738866295e5a90a34a307a2
RUN apt-get update && apt-get install -y --no-install-recommends clang mold git pkg-config cmake libicu-dev libudev-dev fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
WORKDIR /build
