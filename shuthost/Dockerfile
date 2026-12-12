FROM alpine:3.22
ARG BUILD_ARCH=amd64
ARG SHUTHOST_VERSION=1.9.6
RUN apk add --no-cache curl jq \
 && case "$BUILD_ARCH" in amd64) a=x86_64 ;; aarch64) a=aarch64 ;; *) echo "unsupported $BUILD_ARCH" && exit 1 ;; esac \
 && curl -fsSL "https://github.com/9SMTM6/shuthost/releases/download/${SHUTHOST_VERSION}/shuthost_coordinator-${a}-unknown-linux-musl.tar.gz" \
    | tar xz -C /usr/sbin shuthost_coordinator
COPY run.sh /run.sh
CMD ["/bin/sh", "/run.sh"]
