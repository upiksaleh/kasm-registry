"""Check the requests to Docker Hub without sending them."""

import hashlib
import json
import os
from unittest import TestCase
from unittest.mock import patch

import hub_images as hub


check = TestCase()
login = {"DOCKERHUB_USERNAME": "user", "DOCKERHUB_TOKEN": "secret"}


def digest(content):
    return "sha256:" + hashlib.sha256(content).hexdigest()


class Registry:
    """Answer like Docker Hub. Requests without the account fail with the status in refuse."""

    def __init__(self, files, refuse=None):
        self.files, self.refuse, self.requests = files, refuse, []

    def __call__(self, url, authorization="", method="GET", data=None, **headers):
        if url.startswith("https://auth.docker.io/"):
            return 200, {}, json.dumps({"token": "account" if authorization else "public"}).encode()
        path = url.removeprefix(hub.REGISTRY + "/v2/")
        self.requests.append((method, path, authorization.removeprefix("Bearer ")))
        if self.refuse and authorization == "Bearer public":
            return self.refuse, {}, b""
        if method == "PUT":
            self.files[path] = data
            return 201, {"Docker-Content-Digest": digest(data)}, b""
        if path not in self.files:
            return 404, {}, b""
        return 200, {"Docker-Content-Digest": digest(self.files[path])}, b"" if method == "HEAD" else self.files[path]


def using(registry, account=True):
    hub.contents.clear()
    hub.tokens.clear()
    values = login if account else dict.fromkeys(login, "")
    return patch.multiple(hub, send=registry), patch.dict(os.environ, values)


settings = json.dumps({"os": "linux"}).encode()
image = json.dumps({"config": {"digest": digest(settings)}}).encode()
index = json.dumps({"mediaType": hub.INDEX}).encode()
files = {"codeupid/a/manifests/daily": index, f"codeupid/a/manifests/{digest(index)}": index,
         f"codeupid/a/manifests/{digest(image)}": image, f"codeupid/a/blobs/{digest(settings)}": settings}

assert hub.split("codeupid/a:tag") == ("codeupid/a", "tag")
assert hub.split("ubuntu:24.04") == ("library/ubuntu", "24.04")
assert hub.split(f"docker.io/codeupid/a@{digest(index)}") == ("codeupid/a", digest(index))
for other in ("ghcr.io/a/b:tag", "localhost:5000/a:tag"):
    with check.assertRaisesRegex(ValueError, "Not on Docker Hub"):
        hub.split(other)

# The content of a digest is downloaded once, without the account.
registry = Registry(dict(files))
send, account = using(registry)
with send, account:
    for _ in range(2):
        assert hub.manifest("codeupid/a:daily") == (digest(index), index)
        assert hub.config("codeupid/a", digest(image)) == {"os": "linux"}
    assert [request[0] for request in registry.requests].count("GET") == 3
    assert {request[2] for request in registry.requests} == {"public"}
    assert hub.manifest("codeupid/a:none", optional=True) == (None, None)
    with check.assertRaisesRegex(RuntimeError, "Cannot read codeupid/a:none: Docker Hub answered 404"):
        hub.manifest("codeupid/a:none")
    # A new tag needs no other download. Only the account can set it.
    registry.requests.clear()
    assert hub.tag("codeupid/a", "weekly", index) == digest(index)
    assert hub.manifest("codeupid/a:weekly") == (digest(index), index)
    assert registry.requests == [("PUT", "codeupid/a/manifests/weekly", "account"), ("HEAD", "codeupid/a/manifests/weekly", "public")]
    registry.files["codeupid/a/manifests/" + digest(b"other")] = index
    with check.assertRaisesRegex(RuntimeError, "Unexpected content"):
        hub.manifest("codeupid/a@" + digest(b"other"))

# A private repository or a reached limit needs the account. Without one, the reason is in the error.
for refuse, reason in ((401, "answered 401"), (429, "pull limit")):
    send, account = using(Registry(files, refuse))
    with send, account:
        assert hub.manifest("codeupid/a:daily") == (digest(index), index)
    send, account = using(Registry(files, refuse), account=False)
    with send, account, patch.object(hub, "repository_exists", return_value=True):
        with check.assertRaisesRegex(RuntimeError, reason):
            hub.manifest("codeupid/a:daily", optional=True)

# The first push creates a repository. Until then Docker Hub can refuse to read it.
send, account = using(Registry(files, 401), account=False)
with send, account, patch.object(hub, "repository_exists", return_value=False) as exists:
    assert hub.tag_digest("codeupid/new:develop", optional=True) is None
    exists.assert_called_once_with("new")
    with check.assertRaisesRegex(RuntimeError, "answered 401"):
        hub.tag_digest("codeupid/new:develop")

send, account = using(lambda url, *_, **__: (200, {}, b'{"token": ""}') if "auth" in url else (429, {}, b"limited"))
with send, account, check.assertRaisesRegex(RuntimeError, "Cannot publish codeupid/a:weekly: the pull limit"):
    hub.tag("codeupid/a", "weekly", index)
