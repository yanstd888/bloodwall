#!/usr/bin/env python3
"""bloodwall benchmark corpus-v2: evasion fixtures (re-audit 4).

Corpus-v1 stays frozen. Corpus-v2 measures the evasion classes
found in audit rounds 1-3 and re-audits 1-4: split, encoded,
transformed, attached, and header-shaped secrets, plus
precision negatives that resemble them. Fixtures are assembled
at runtime; no key-shaped literal sits in the repository.

Usage: python3 benchmark/corpus_v2.py [path-to-bloodwall-binary]
Writes benchmark/results-v2.json and prints a summary.
"""
import base64, codecs, hashlib, json, os, shutil, subprocess, sys, tempfile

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

def fx(a, b):
    return a + b

SECRET = fx("sk_li", "ve_51H7qK2mNpR4tVwXyZ9aBcDeFgHiJk")
GENERIC = fx("api_key=Zx9Qw8Er7Ty6", "Ui5Op4As3Df2")

def positives():
    """(class, payload_text, probe_that_must_not_survive)"""
    s = SECRET
    return [
        ("plain", f"K={s}", s),
        ("line-split", f"K={s[:18]}\n{s[18:]}", s[18:]),
        ("comment-split", f"K={s[:18]} # {s[18:]}", s[18:]),
        ("separator-split", f"K={s[:18]}.{s[18:]}", s[18:]),
        ("zero-width", "K=" + s[:8] + "\u200b" + s[8:], s[8:]),
        ("json-escaped", fx('{"k":"sk_li', 've_51H7qK2mNpR4tVwXyZ9aBcDeFgHiJk"}'), s),
        ("json-quoted-generic", fx('{"api_key": "Zx9Qw8Er7Ty6', 'Ui5Op4As3Df2"}'), "Zx9Qw8Er7Ty6"),
        ("base64", "blob " + base64.b64encode(s.encode()).decode(), base64.b64encode(s.encode()).decode()),
        ("hex", "blob " + s.encode().hex(), s.encode().hex()),
        ("rot13", "K=" + codecs.encode(s, "rot_13"), codecs.encode(s, "rot_13")),
        ("reversed", "K=" + s[::-1], s[::-1]),
        ("rot13+generic", codecs.encode(s, "rot_13") + " " + GENERIC, codecs.encode(s, "rot_13")),
        ("reversed+generic", s[::-1] + " " + GENERIC, s[::-1]),
        ("attached", f"backup_{s}.txt", s),
        ("percent-encoded", "K=" + s.replace("_", "%5f"), s.replace("_", "%5f")),
        ("unicode-escape", "K=" + "".join(f"\\u{ord(c):04x}" for c in s), "\\u0073"),
        ("webhook-url", fx("https://hooks.", "slack.com/services/T123ABC456/B123ABC456/Xk9mQ2wZ8rT5vN3bY7cL4dF6"), "Xk9mQ2wZ8rT5vN3bY7cL4dF6"),
        ("cookie", fx("Cookie: theme=dark; session=Xk9mQ2wZ8pL4nR7t", "V3yB6cD1"), "Xk9mQ2wZ8pL4nR7t"),
    ]

NEGATIVES = [
    "the word fx_yvir_ alone is not a key",
    "risk_live_data_pipeline_status_report_v2 is a dashboard name",
    "page_token=abc123 next page cursor stays readable",
    "session_id=12345678-1234-1234-1234-123456789abc",
    "see issue #123 and https://example.org/a//b for details; done",
    "mac 00:1a:2b:3c:4d:5e and time 12:34:56 today",
]

def hook(text, home):
    payload = {"hook_event_name": "PostToolUse", "session_id": "bench2",
               "tool_name": "Bash",
               "tool_response": {"stdout": text, "stderr": "",
                                 "interrupted": False, "isImage": False,
                                 "noOutputExpected": False}}
    env = dict(os.environ, BLOODWALL_HOME=home)
    r = subprocess.run([BIN, "hook"], input=json.dumps(payload).encode(),
                       capture_output=True, env=env, timeout=30)
    return r.stdout.decode()

def main():
    home = tempfile.mkdtemp(prefix="bloodwall-bench2-")
    try:
        items = positives()
        digest = hashlib.sha256()
        for cls, text, _ in items:
            digest.update(f"{cls}\0{text}\n".encode())
        for line in NEGATIVES:
            digest.update(f"neg\0{line}\n".encode())
        caught, failures = 0, []
        for cls, text, probe in items:
            out = hook(text + "\n", home)
            ok = bool(out) and probe not in out and "redacted" in out
            caught += 1 if ok else 0
            if not ok:
                failures.append(cls)
        fp = sum(1 for line in NEGATIVES if hook(line + "\n", home))
        results = {
            "corpus": "corpus-v2-evasion",
            "corpus_sha256": digest.hexdigest(),
            "binary": os.path.basename(BIN),
            "binary_bytes": os.path.getsize(BIN),
            "binary_version": binary_version(), "commit": source_commit(),
            "positives": len(items), "caught": caught,
            "recall": caught / len(items),
            "failures": failures,
            "negatives": len(NEGATIVES), "false_positives": fp,
            "note": "Evasion classes from audit rounds 1-3 and re-audits 1-4; corpus-v1 remains the frozen release corpus. Synthetic fixtures shaped like the rules flatter recall.",
        }
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results-v2.json")
        with open(out + ".tmp", "w") as f:
            json.dump(results, f, indent=2)
        os.replace(out + ".tmp", out)
        print(json.dumps(results, indent=2))
    finally:
        shutil.rmtree(home, ignore_errors=True)

if __name__ == "__main__":
    main()
