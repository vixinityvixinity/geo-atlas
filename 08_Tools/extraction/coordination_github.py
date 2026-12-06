"""Transport for an explicitly approved, scratch-only GitHub App installation."""
import base64
import ctypes
from ctypes import wintypes
from datetime import datetime
import json
import os
from pathlib import Path
import re
import ssl
import time
from urllib.error import HTTPError
from urllib.request import HTTPSHandler, HTTPRedirectHandler, ProxyHandler, Request, build_opener

import coordination as worker

SLUG = "tgeo-atlas-extraction-worker"
COMMENT_PATH = f"/repos/{worker.REPO}/issues/1/comments"
API = "https://api.github.com"
COMMENT_PERMISSION = {"pull_requests": "write"}
LIMIT = r"(?:below|approaching|reached|exceeded)"
COUNT = r"(?:0|[1-9][0-9]{0,15})"
BLOCKED = (r"state=(?:synthetic_check_failed|batch_not_fresh|batch_not_complete|controller_failed"
           r"|execution_interrupted|authorization_expired)")
NOTES = {
    "PONG": r"synthetic controller status passed",
    "DONE": (rf"batch=batch-[0-9]{{4}} state=pending_editorial_review pages=6 tokens=[0-9]+"
             rf"(?: attempts=[0-6] unknown_usage=0 token_limit={LIMIT})?"),
    "BLOCKED": (rf"{BLOCKED}(?: tokens={COUNT} attempts=(?P<attempts>[0-6]) "
                rf"unknown_usage=(?P<unknown>[0-6]) token_limit={LIMIT}"
                r"| tokens=0 attempts=unknown unknown_usage=unknown token_limit=unknown)?"),
}


def approved_message(body):
    message = worker.routing.parse(body)
    if (not message or not worker.REQUEST_ID.fullmatch(message["id"])
            or (message["from"], message["to"]) != ("extraction", "controller")):
        return False
    kind = message["type"]
    fields = message["fields"]
    if not re.fullmatch(re.escape(worker.INBOX) + r"[1-9][0-9]*", fields.get("parent", "")):
        return False
    if kind == "CLAIM":
        valid = fields.keys() == {"parent"}
    else:
        valid = (kind in NOTES and fields.keys() == {"parent", "note"}
                 and re.fullmatch(NOTES[kind], fields["note"]))
        if valid and kind == "BLOCKED":
            if fields["note"].startswith("state=synthetic_check_failed "):
                valid = False
            elif valid["attempts"] is not None:
                valid = int(valid["unknown"]) <= int(valid["attempts"])
    return bool(valid and body == worker.routing.compose(
        message["id"], kind, "extraction", "controller", **fields
    ))


class TransportError(RuntimeError):
    """Network, authorization or response verification failure."""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def github_opener():
    handlers = [ProxyHandler({}), NoRedirect()]
    if os.name == "nt":
        # Let Windows build the chain using the same trust policy as Schannel.
        import truststore

        handlers.append(HTTPSHandler(context=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)))
    return build_opener(*handlers)


def load_installation(state):
    settings = json.loads((state / "approved-publisher.json").read_bytes())
    keys = {"app_id", "installation_id", "repository_id", "approved_scratch_publisher"}
    version = settings.get("terminal_usage_version", 0)
    if (set(settings) - {"terminal_usage_version"} != keys or settings["approved_scratch_publisher"] is not True
            or ("terminal_usage_version" in settings and (type(version) is not int or version != 1))
            or any(type(settings[key]) is not int or settings[key] <= 0
                   for key in keys - {"approved_scratch_publisher"})
            or settings["app_id"] in (worker.APP[1], 1236702)):
        raise ValueError("No approved dedicated extraction publisher")
    return settings


def unprotect(path):
    """Read a Windows CurrentUser DPAPI blob without writing its plaintext."""
    class Blob(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("data", ctypes.c_void_p)]

    sealed = ctypes.create_string_buffer(Path(path).read_bytes())
    incoming, plain = Blob(len(sealed) - 1, ctypes.addressof(sealed)), Blob()
    if not ctypes.windll.crypt32.CryptUnprotectData(
        ctypes.byref(incoming), None, None, None, None, 1, ctypes.byref(plain)
    ):
        raise TransportError("GitHub App key unavailable to this Windows account")
    try:
        return ctypes.string_at(plain.data, plain.size)
    finally:
        ctypes.memset(plain.data, 0, plain.size)
        ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(plain.data))


def jwt(app_id, pem, now):
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding, rsa

    def encode(value):
        return base64.urlsafe_b64encode(value).rstrip(b"=")

    private = serialization.load_pem_private_key(pem, password=None)
    if not isinstance(private, rsa.RSAPrivateKey) or private.key_size < 2048:
        raise ValueError("Expected a GitHub App RSA signing key")
    claims = json.dumps({"iat": now - 60, "exp": now + 480, "iss": str(app_id)}).encode()
    signing = encode(b'{"alg":"RS256","typ":"JWT"}') + b"." + encode(claims)
    signature = private.sign(signing, padding.PKCS1v15(), hashes.SHA256())
    return (signing + b"." + encode(signature)).decode("ascii")


class AppTransport:
    def __init__(self, settings, key_path):
        self.settings = settings
        self.identity = (SLUG, settings["app_id"])
        self.usage_v1 = settings.get("terminal_usage_version") == 1
        self.key_path = key_path
        self.token = ""
        self.expires = 0
        self.opener = github_opener()

    def request(self, path, token, *, body=None):
        request = Request(API + path, data=json.dumps(body).encode() if body is not None else None,
                          headers={"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
                                   "Content-Type": "application/json", "X-GitHub-Api-Version": "2022-11-28"})
        try:
            with self.opener.open(request, timeout=15) as response:
                return json.load(response)
        except HTTPError as exc:
            if exc.code in (401, 403):
                self.token = ""
            raise TransportError(f"GitHub HTTP {exc.code}") from None
        except (OSError, ValueError) as exc:
            raise TransportError(type(exc).__name__) from None

    def authorized(self):
        if self.token and self.expires > time.time() + 60:
            return self.token
        assertion = jwt(self.identity[1], unprotect(self.key_path), int(time.time()))
        app = self.request("/app", assertion)
        if (app.get("slug"), app.get("id")) != self.identity:
            raise TransportError("GitHub App identity mismatch")
        response = self.request(
            f"/app/installations/{self.settings['installation_id']}/access_tokens", assertion,
            body={"repository_ids": [self.settings["repository_id"]], "permissions": COMMENT_PERMISSION},
        )
        token = response["token"]
        permissions = response["permissions"]
        if permissions != {**COMMENT_PERMISSION, "metadata": "read"}:
            raise TransportError("Unexpected GitHub installation permissions")
        access = self.request("/installation/repositories?per_page=2", token)
        if (access.get("total_count") != 1 or
                [(r["id"], r["full_name"]) for r in access["repositories"]]
                != [(self.settings["repository_id"], worker.REPO)]):
            raise TransportError("GitHub credentials are not scoped to the scratch repository")
        self.expires = datetime.fromisoformat(response["expires_at"]).timestamp()
        self.token = token
        return token

    def comments(self):
        token = self.authorized()
        comments = []
        for page in range(1, 21):
            rows = self.request(f"{COMMENT_PATH}?per_page=100&page={page}", token)
            comments.extend(row for row in rows if worker.in_scope(row))
            if len(rows) < 100:
                return comments
        raise TransportError("Scratch inbox exceeds bounded pagination")

    def publish(self, body):
        if not approved_message(body):
            raise ValueError("Outbox body is outside the extraction reporting protocol")
        row = self.request(COMMENT_PATH, self.authorized(), body={"body": body})
        if (not worker.in_scope(row) or not worker.from_app(row, self.identity)
                or row.get("body") != body or not row.get("created_at")
                or row["created_at"] != row.get("updated_at")):
            raise TransportError("GitHub did not confirm the expected posting identity and body")
