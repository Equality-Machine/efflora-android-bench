#!/bin/sh
# intentgen build kit, step 1 of the fixed Dockerfile prefix: Ubuntu packages from $BENCH_APT_MIRROR (a build
# argument; default the Aliyun mirror, which the platform's image builders reach), with retries and time limits, so
# a slow or dead mirror fails the build instead of hanging it. The base packages, then the ones given.
#   sh /opt/bench-build/apt.sh PACKAGE...
set -eu
default=http://mirrors.aliyun.com/ubuntu/
mirror="${BENCH_APT_MIRROR:-$default}"
mirror="${mirror%/}/"
point() {
  sed -i -E "s#https?://(archive|security)\.ubuntu\.com/ubuntu/?#$1#g; s#$mirror#$1#g" /etc/apt/sources.list
}
cat > /etc/apt/apt.conf.d/80bench-build <<'EOF'
Acquire::Retries "5";
Acquire::http::Timeout "60";
Acquire::https::Timeout "60";
APT::Install-Recommends "false";
EOF
point "$mirror"
if ! apt-get update; then
  [ "$mirror" != "$default" ] || exit 1
  echo "bench-build: apt-get update through $mirror failed; using $default" >&2
  point "$default"
  apt-get update
fi
apt-get install -y --no-install-recommends ca-certificates curl wget git unzip zip xz-utils python3 python3-pip \
  procps file patch less "$@"
rm -rf /var/lib/apt/lists/*
