#!/usr/bin/env python3
"""bloodwall benchmark, corpus-v1 (frozen for v0.1.0).

Answers spec section 24 questions 1 (latency) and 2 (redaction
recall/precision) on a seeded synthetic corpus, plus scan latency
and binary size. Questions 3 (cost delta) and 4 (task success) are
NOT measured here: they need consented real sessions and repeated
model runs, which this corpus does not have. No rule was tuned
against this corpus after freezing; failures are reported as-is.

Fixture secrets are assembled at runtime from split prefixes so no
key-shaped literal sits in the repository. The corpus is therefore
the generator plus seed, not a file of secrets.

Usage: python3 benchmark/run_benchmark.py [path-to-bloodwall-binary]
Writes benchmark/results.json and prints a summary.
"""
import hashlib, json, math, os, random, shutil, statistics, subprocess, sys, tempfile, time

SEED = 20261228
CORPUS = "corpus-v1"
BIN = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "./bloodwall")

def binary_version():
    """Version the binary itself reports (provenance, re-audit 5)."""
    try:
        out = subprocess.run([BIN, "version", "--json"], capture_output=True,
                             text=True, timeout=10).stdout
        return json.loads(out).get("version", "unknown")
    except Exception:
        return "unknown"


def source_commit():
    """Git commit of the tree being measured, or None outside a checkout."""
    env = os.environ.get("GITHUB_SHA")
    if env:
        return env
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                             text=True, timeout=10)
        return out.stdout.strip() or None
    except Exception:
        return None
rng = random.Random(SEED)
ALNUM = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
TOKEN = ALNUM + "_-"
HEX = "0123456789abcdef"
UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"

def tail(chars, n):
    return "".join(rng.choice(chars) for _ in range(n))

def fx(a, b):
    return a + b

# (tier, kind, synthetic value) -- prefixes split so the source tree
# holds no key-shaped literal.
def positives():
    P = []
    A = [
        ("anthropic-api-key", fx("sk-ant-api", "03-") + tail(TOKEN, 40)),
        ("anthropic-admin-key", fx("sk-ant-admin", "01-") + tail(TOKEN, 40)),
        ("openai-api-key", fx("sk-pro", "j-") + tail(TOKEN, 40)),
        ("openai-api-key", fx("sk-svc", "acct-") + tail(TOKEN, 40)),
        ("openrouter-api-key", fx("sk-or-", "v1-") + tail(ALNUM, 48)),
        ("groq-api-key", fx("gs", "k_") + tail(ALNUM, 40)),
        ("google-api-key", fx("AI", "za") + tail(TOKEN, 35)),
        ("huggingface-token", fx("h", "f_") + tail(ALNUM, 34)),
        ("xai-api-key", fx("xa", "i-") + tail(TOKEN, 40)),
        ("replicate-token", fx("r", "8_") + tail(ALNUM, 34)),
        ("fireworks-api-key", fx("f", "w-") + tail(TOKEN, 34)),
        ("fireworks-api-key", fx("f", "w_") + tail(TOKEN, 34)),
    ]
    B = [
        ("github-token", fx("gh", "p_") + tail(ALNUM, 36)),
        ("github-token", fx("gh", "o_") + tail(ALNUM, 36)),
        ("github-fine-grained-pat", fx("github_", "pat_") + tail(ALNUM + "_", 40)),
        ("gitlab-token", fx("gl", "pat-") + tail(TOKEN, 24)),
        ("npm-token", fx("np", "m_") + tail(ALNUM, 36)),
        ("pypi-token", fx("py", "pi-") + tail(TOKEN + ".", 40)),
        ("aws-access-key-id", fx("AK", "IA") + tail(UPPER, 16)),
        ("aws-access-key-id", fx("AS", "IA") + tail(UPPER, 16)),
        ("stripe-secret-key", fx("sk_li", "ve_") + tail(ALNUM, 24)),
        ("stripe-restricted-key", fx("rk_li", "ve_") + tail(ALNUM, 24)),
        ("stripe-test-key", fx("sk_te", "st_") + tail(ALNUM, 24)),
        ("slack-token", fx("xo", "xb-") + "1234567890-" + tail(ALNUM, 12)),
        ("sendgrid-api-key", fx("S", "G.") + tail(TOKEN, 22) + "." + tail(TOKEN, 43)),
        ("twilio-api-key", fx("S", "K") + tail(HEX, 32)),
        ("telegram-bot-token", "123456789:" + tail(TOKEN, 35)),
        ("shopify-token", fx("shp", "at_") + tail(HEX, 32)),
        ("digitalocean-token", fx("dop_", "v1_") + tail(ALNUM, 40)),
        ("webhook-secret", fx("whs", "ec_") + tail(TOKEN, 32)),
    ]
    C = [
        ("private-key", "-----BEGIN RSA PRIVATE KEY-----\n" + tail(ALNUM + "+/", 64) + "\n-----END RSA PRIVATE KEY-----"),
        ("jwt", fx("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9", ".") + tail(TOKEN, 30) + "." + tail(TOKEN, 43)),
        ("connection-string", "postgres://app:" + tail(ALNUM, 16) + "@db.internal:5432/app"),
        ("bearer-token", "Authorization: Bearer " + tail(TOKEN, 40)),
        ("env-assignment", "API_SECRET=" + tail(ALNUM, 32)),
    ]
    for kind, v in A: P.append(("A", kind, v))
    for kind, v in B: P.append(("B", kind, v))
    for kind, v in C: P.append(("C", kind, v))
    return P

NEGATIVES = [
    "hf_model_name = load_model()",
    "gsk_api_key is read from the environment",
    "pk_live_example is a publishable key, safe in the browser",
    "the r8_ prefix names a replicate token",
    "commit 9f2c1ab4e5d60718293a4b5c6d7e8f90a1b2c3d4 fixes the parser",
    "sha256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "API_KEY=your-api-key-here",
    "password = changeme",
    "token = <your-token>",
    "see https://example.com/docs/getting-started for setup",
    "AKIA is only a prefix in this sentence",
    "npm_install runs the installer",
    "version 1.2.3 released on 2026-12-28",
    "the file sk_live_example in docs is a placeholder name",
]

def hook(payload, home):
    env = dict(os.environ, BLOODWALL_HOME=home)
    t0 = time.perf_counter()
    r = subprocess.run([BIN, "hook"], input=json.dumps(payload).encode(),
                       capture_output=True, env=env, timeout=30)
    return r, (time.perf_counter() - t0) * 1000

def post_payload(text):
    return {"hook_event_name": "PostToolUse", "session_id": "bench",
            "tool_name": "Bash",
            "tool_response": {"stdout": text, "stderr": "",
                              "interrupted": False, "isImage": False,
                              "noOutputExpected": False}}

def pct(xs, q):
    xs = sorted(xs)
    return xs[max(0, min(len(xs) - 1, math.ceil(q * len(xs)) - 1))]

TEMPS = []
def mktemp(prefix):
    d = tempfile.mkdtemp(prefix=prefix)
    TEMPS.append(d)
    return d

def main():
    home = mktemp("bloodwall-bench-")
    results = {"corpus": CORPUS, "seed": SEED, "binary": os.path.basename(BIN), "platform": sys.platform,
               "binary_bytes": os.path.getsize(BIN),
               "binary_version": binary_version(), "commit": source_commit()}

    # Q2 recall per tier: one secret per payload, embedded in log text.
    per_tier = {}
    failures = []
    corpus_items = positives()
    digest = hashlib.sha256()
    for tier, kind, value in corpus_items:
        digest.update(f"{tier}\0{kind}\0{value}\n".encode())
    for line in NEGATIVES:
        digest.update(f"neg\0{line}\n".encode())
    results["corpus_sha256"] = digest.hexdigest()
    for tier, kind, value in corpus_items:
        text = f"2026-12-28 INFO worker started\nconfig loaded value={value} done\n"
        r, _ = hook(post_payload(text), home)
        out = r.stdout.decode()
        # the secret itself (or its password part) must not survive
        probe = value.split("://",1)[1].split(":",1)[1].split("@")[0] if "://" in value else value
        try:
            parsed = json.loads(out)
            shape_ok = parsed["hookSpecificOutput"]["updatedToolOutput"]["stdout"] != text
        except Exception:
            shape_ok = False
        ok = r.returncode == 0 and shape_ok and probe not in out and "redacted" in out
        d = per_tier.setdefault(tier, {"total": 0, "caught": 0})
        d["total"] += 1
        d["caught"] += 1 if ok else 0
        if not ok:
            failures.append({"tier": tier, "kind": kind})
    results["recall"] = {t: {**d, "recall": d["caught"] / d["total"]}
                         for t, d in sorted(per_tier.items())}
    results["recall_failures"] = failures

    # Q2 precision: negative fixtures + 10k clean log lines.
    fp = 0
    for line in NEGATIVES:
        r, _ = hook(post_payload(line + "\n"), home)
        if r.stdout:
            fp += 1
            failures.append({"negative_false_positive": line[:40]})
    clean_lines = []
    words = "build test passed module worker request response cache hit miss queue depth latency region shard".split()
    for i in range(10000):
        clean_lines.append(f"2026-12-28T00:{i % 60:02d}:00 INFO " +
                           " ".join(rng.choice(words) for _ in range(8)) +
                           f" id={i} ms={rng.randint(1, 900)}")
    clean_fp = 0
    for i in range(0, 10000, 500):
        r, _ = hook(post_payload("\n".join(clean_lines[i:i + 500]) + "\n"), home)
        if r.stdout:
            clean_fp += 1
    results["precision"] = {
        "negative_fixtures": len(NEGATIVES), "negative_false_positives": fp,
        "clean_lines": 10000, "clean_chunks_flagged": clean_fp,
        "clean_chunks_flagged_per_10k_lines": clean_fp,
    }

    # Q1 latency: Pre/Post, buckets, 200 warm calls each.
    lat = {}
    for kib in (1, 16, 256):
        filler = ("x" * 63 + "\n") * (kib * 16)
        secret = fx("sk_li", "ve_") + tail(ALNUM, 24)
        for name, payload in (
            ("post", post_payload(filler + "k=" + secret + "\n")),
            ("pre", {"hook_event_name": "PreToolUse", "session_id": "bench",
                     "tool_name": "Bash",
                     "tool_input": {"command": "echo " + filler.replace("\n", " ")}}),
        ):
            times = []
            for rep in range(200):
                p = json.loads(json.dumps(payload))
                # Unique session/command: identical reps measure
                # the loop-deny path, not classification (re-audit 4).
                p["session_id"] = f"bench-{name}-{kib}-{rep}"
                if name == "pre":
                    p["tool_input"]["command"] += f" #{rep}"
                _, ms = hook(p, home)
                times.append(ms)
            lat[f"{name}_{kib}kib"] = {
                "n": len(times), "p50_ms": round(pct(times, .50), 2),
                "p95_ms": round(pct(times, .95), 2),
                "p99_ms": round(pct(times, .99), 2),
                "min_ms": round(min(times), 2), "max_ms": round(max(times), 2)}
    # cold-ish: first call with a fresh state dir, n=20, 16 KiB post.
    cold = []
    filler = ("x" * 63 + "\n") * 256
    for _ in range(20):
        h = mktemp("bloodwall-cold-")
        _, ms = hook(post_payload(filler), h)
        cold.append(ms)
    lat["post_16kib_cold_fresh_state"] = {
        "n": len(cold), "p50_ms": round(pct(cold, .50), 2),
        "p95_ms": round(pct(cold, .95), 2)}
    results["latency"] = lat

    # Scan latency: fixture dir with 50 files.
    scan_dir = mktemp("bloodwall-scan-")
    for i in range(50):
        with open(os.path.join(scan_dir, f"SKILL-{i}.md"), "w") as f:
            f.write("# Skill\nSummarize the file the user gives you.\n" * 20)
    env = dict(os.environ, BLOODWALL_HOME=home)
    times = []
    for _ in range(50):
        t0 = time.perf_counter()
        subprocess.run([BIN, "scan", scan_dir], capture_output=True, env=env, timeout=30)
        times.append((time.perf_counter() - t0) * 1000)
    results["scan_50_files"] = {"n": len(times),
                                "p50_ms": round(pct(times, .50), 2),
                                "p95_ms": round(pct(times, .95), 2)}

    results["not_measured"] = {
        "cost_delta": "see benchmark/cost_delta_replay.py + results-cost-delta.json (synthetic estimate); consented real sessions still unmeasured",
        "task_success": "see benchmark/task_success_mock.py + results-task-success.json (mock model); real-model runs still unmeasured",
        "injection_recall": "see benchmark/injection_corpus.py + results-injection.json (synthetic); real-session FP unmeasured",
        "competitors": "RTK/Headroom/agent-warden not run on this corpus",
    }
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    tmp_out = out + ".tmp"
    with open(tmp_out, "w") as f:
        json.dump(results, f, indent=2)
    os.replace(tmp_out, out)
    for d in TEMPS:
        shutil.rmtree(d, ignore_errors=True)
    print(json.dumps(results, indent=2))

if __name__ == "__main__":
    main()
