#!/usr/bin/env python3
"""Gets GSAP's release from npm again and says whether assets/vendor/ holds the same bytes (the rework's A3).
Standard library only. Reads; writes nothing unless --write is given.

  python3 -I tools/vendor_fetch.py            compare assets/vendor/ with npm's gsap 3.15.1
  python3 -I tools/vendor_fetch.py --write    write the release's two files into assets/vendor/ (then update
                                              VENDOR_PINS in tools/csp_check.py in the same reviewed commit)

The tarball's npm integrity (sha512) must match INTEGRITY before anything inside it is read.
"""
import base64, hashlib, io, os, sys, tarfile, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION = "3.15.1"
TARBALL = f"https://registry.npmjs.org/gsap/-/gsap-{VERSION}.tgz"
INTEGRITY = "sha512-63yjWRFWj3QRP1UOuD8kcidCcy3nxb1mMRpwHr/xJRvPfm9GtWOXFAYUiL0ro1fgPq2nY53LR+98pAgy9BumBg=="
FILES = {"package/dist/gsap.min.js": "assets/vendor/gsap.min.js",
         "package/dist/ScrollTrigger.min.js": "assets/vendor/ScrollTrigger.min.js"}

data = urllib.request.urlopen(TARBALL, timeout=60).read()
got = "sha512-" + base64.b64encode(hashlib.sha512(data).digest()).decode()
if got != INTEGRITY:
    sys.exit(f"FAIL  {TARBALL}: integrity {got} isn't npm's {INTEGRITY}")
print(f"ok    {TARBALL}: {len(data)} bytes, npm integrity matches")
bad = 0
with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
    for member, rel in FILES.items():
        body = tar.extractfile(member).read()
        want = hashlib.sha256(body).hexdigest()
        path = os.path.join(ROOT, rel)
        if "--write" in sys.argv:
            open(path, "wb").write(body)
            print(f"wrote {rel}: {len(body)} bytes, SHA-256 {want}")
            continue
        have = hashlib.sha256(open(path, "rb").read()).hexdigest() if os.path.isfile(path) else "missing"
        same = have == want
        bad += not same
        print(f"{'ok  ' if same else 'DIFF'}  {rel}: release {want}, ours {have}")
sys.exit(1 if bad else 0)
