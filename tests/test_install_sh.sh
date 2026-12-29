#!/bin/sh
# Regression test for install.sh destination checks.
# Stubs curl with a fake release asset; no network.
# Run: sh tests/test_install_sh.sh
set -u
repo="$(cd "$(dirname "$0")/.." && pwd)"
root="$(mktemp -d)"
trap 'rm -rf "$root"' EXIT INT TERM
mkdir -p "$root/bin"
cat > "$root/fake-bloodwall" <<'EOF'
#!/bin/sh
echo "bloodwall 0.3.3 (ruleset 1)"
EOF
chmod +x "$root/fake-bloodwall"
if command -v sha256sum >/dev/null 2>&1; then
  sum="$(sha256sum "$root/fake-bloodwall" | awk '{print $1}')"
else
  sum="$(shasum -a 256 "$root/fake-bloodwall" | awk '{print $1}')"
fi
# Asset label depends on platform; accept any bloodwall-* name.
printf '%s  %s\n' "$sum" "bloodwall-v0.3.3-linux-x86_64" > "$root/SHA256SUMS.txt"
printf '%s  %s\n' "$sum" "bloodwall-v0.3.3-linux-arm64" >> "$root/SHA256SUMS.txt"
printf '%s  %s\n' "$sum" "bloodwall-v0.3.3-macos-arm64" >> "$root/SHA256SUMS.txt"
cat > "$root/bin/curl" <<EOF
#!/bin/sh
out=""; url=""
while [ \$# -gt 0 ]; do
  case "\$1" in
    -o) out="\$2"; shift 2 ;;
    http*) url="\$1"; shift ;;
    *) shift ;;
  esac
done
case "\$url" in
  *SHA256SUMS.txt) cp "$root/SHA256SUMS.txt" "\$out" ;;
  *) cp "$root/fake-bloodwall" "\$out" ;;
esac
EOF
chmod +x "$root/bin/curl"
fail=0

# 1. Destination is a directory: refuse clearly, install nothing.
mkdir -p "$root/install/bloodwall"
out="$(PATH="$root/bin:$PATH" BLOODWALL_INSTALL_DIR="$root/install" \
  sh "$repo/install.sh" v0.3.3 2>&1)"
code=$?
if [ "$code" -eq 0 ]; then echo "FAIL: directory destination accepted"; fail=1; fi
case "$out" in
  *"is a directory"*) ;;
  *) echo "FAIL: unclear error for directory destination: $out"; fail=1 ;;
esac
if [ -e "$root/install/bloodwall/bloodwall" ]; then
  echo "FAIL: binary installed inside destination directory"; fail=1
fi

# 2. Install dir exists as a regular file: refuse clearly.
printf 'x\n' > "$root/not-a-dir"
out="$(PATH="$root/bin:$PATH" BLOODWALL_INSTALL_DIR="$root/not-a-dir" \
  sh "$repo/install.sh" v0.3.3 2>&1)"
code=$?
if [ "$code" -eq 0 ]; then echo "FAIL: file install dir accepted"; fail=1; fi
case "$out" in
  *"not a directory"*) ;;
  *) echo "FAIL: unclear error for file install dir: $out"; fail=1 ;;
esac

# 3. Normal install still works.
mkdir -p "$root/ok"
out="$(PATH="$root/bin:$PATH" BLOODWALL_INSTALL_DIR="$root/ok" \
  sh "$repo/install.sh" v0.3.3 2>&1)"
code=$?
if [ "$code" -ne 0 ] || [ ! -x "$root/ok/bloodwall" ]; then
  echo "FAIL: normal install broke (exit $code): $out"; fail=1
fi

if [ "$fail" -eq 0 ]; then echo "test_install_sh: PASS"; fi
exit "$fail"
