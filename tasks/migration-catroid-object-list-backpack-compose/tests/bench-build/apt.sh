#!/bin/sh
# intentgen build kit, step 1 of the fixed Dockerfile prefix: Ubuntu packages from $BENCH_APT_MIRROR (a build
# argument; default Huawei Cloud's public mirror), with retries and time limits, so a slow or dead mirror fails over
# instead of hanging the build: the argument's mirror, the default, Tsinghua's, then Aliyun's. Measured with apt on
# this base image from the platform's image builders (2026-11-17): Huawei Cloud 124 MiB in 15 s, Tsinghua in 8 s,
# Aliyun's 49 MiB in 120 s (Aliyun limits its public mirror for traffic from its own network). Tencent Cloud's mirror
# sends plain http on to https, which apt cannot follow before ca-certificates is installed. The base packages, then
# the ones given.
#   sh /opt/bench-build/apt.sh PACKAGE...
set -eu
default=http://repo.huaweicloud.com/ubuntu/
fallbacks="http://mirrors.tuna.tsinghua.edu.cn/ubuntu/ http://mirrors.aliyun.com/ubuntu/"
mirror="${BENCH_APT_MIRROR:-$default}"
mirror="${mirror%/}/"
current=""
point() {
  if [ -n "$current" ]; then
    sed -i -E "s#$current#$1#g" /etc/apt/sources.list
  else
    sed -i -E "s#https?://(archive|security)\.ubuntu\.com/ubuntu/?#$1#g" /etc/apt/sources.list
  fi
  current=$1
}
cat > /etc/apt/apt.conf.d/80bench-build <<'EOF'
Acquire::Retries "5";
Acquire::http::Timeout "60";
Acquire::https::Timeout "60";
APT::Install-Recommends "false";
EOF
tried=" "
updated=""
for next in "$mirror" "$default" $fallbacks; do
  case "$tried" in *" $next "*) continue ;; esac
  tried="$tried$next "
  [ -z "$current" ] || echo "bench-build: apt-get update through $current failed; using $next" >&2
  point "$next"
  # apt-get update exits 0 even when every index failed (a mirror redirecting to https, before ca-certificates):
  # a mirror counts only when the package lists it gave name the base packages
  if apt-get update && apt-cache show ca-certificates > /dev/null 2>&1; then
    updated=1
    break
  fi
done
[ -n "$updated" ] || exit 1
apt-get install -y --no-install-recommends ca-certificates curl wget git unzip zip xz-utils python3 python3-pip \
  procps file patch less "$@"
rm -rf /var/lib/apt/lists/*
