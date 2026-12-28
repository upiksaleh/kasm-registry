"""Read and tag images on Docker Hub with few requests, because it limits how many manifests an account or address downloads.

Asking for the digest of a tag is free. The content of a digest never changes, so each one is downloaded once.
"""

import base64
import hashlib
import json
import os
import re
import time
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from changed_images import repository_exists


REGISTRY = "https://registry-1.docker.io"
INDEX = "application/vnd.oci.image.index.v1+json"
TYPES = ", ".join((INDEX, "application/vnd.docker.distribution.manifest.list.v2+json",
                   "application/vnd.oci.image.manifest.v1+json", "application/vnd.docker.distribution.manifest.v2+json"))
contents = {}
tokens = {}


def digest(value):
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", value or ""):
        raise ValueError(f"Invalid registry digest: {value!r}")
    return value


def split(ref):
    """Return the full repository name of a reference, and its digest or tag."""
    repository, mark, reference = ref.partition("@")
    if not mark:
        repository, _, reference = ref.rpartition(":")
    repository = repository.removeprefix("docker.io/")
    if re.search(r"[.:]", repository.split("/")[0]):
        raise ValueError(f"Not on Docker Hub: {ref}")
    return repository if "/" in repository else "library/" + repository, reference


def send(url, authorization="", method="GET", data=None, **headers):
    request = Request(url, data=data, method=method, headers={name.replace("_", "-"): value for name, value in headers.items()})
    if authorization:
        # Docker Hub sends downloads to another server, which must not get this.
        request.add_unredirected_header("Authorization", authorization)
    for wait in (2, 10, None):
        try:
            with urlopen(request, timeout=60) as response:
                return response.status, response.headers, response.read()
        except HTTPError as error:
            if wait is None or error.code < 500:
                return error.code, error.headers, error.read()
        except (OSError, HTTPException) as error:
            if wait is None:
                raise RuntimeError(f"Cannot reach {url.split('?')[0]}: {error}") from error
        time.sleep(wait)


def token(repository, account):
    value, end = tokens.get((repository, account), ("", 0))
    if time.monotonic() > end:
        login = ""
        if account:
            login = "Basic " + base64.b64encode(f"{os.environ['DOCKERHUB_USERNAME']}:{os.environ['DOCKERHUB_TOKEN']}".encode()).decode()
        access = "pull,push" if account else "pull"
        status, _, body = send(f"https://auth.docker.io/token?service=registry.docker.io&scope=repository:{repository}:{access}", login)
        if status != 200:
            raise RuntimeError(f"Docker Hub refused a token for {repository}: {status}")
        value = json.loads(body)["token"]
        # They last 5 minutes.
        tokens[repository, account] = value, time.monotonic() + 200
    return "Bearer " + value


def read(repository, path, method="GET"):
    """Read without the account. It has a limit of its own, for when this address has none left or the repository is private."""
    for account in (False, True) if os.environ.get("DOCKERHUB_TOKEN") else (False,):
        status, headers, body = send(f"{REGISTRY}/v2/{repository}/{path}", token(repository, account), method, Accept=TYPES)
        if status not in (401, 403, 429):
            break
    return status, headers, body


def tag_digest(ref, optional=False):
    """Return the digest of a tag, or None if it is optional and absent."""
    repository, name = split(ref)
    status, headers, _ = read(repository, "manifests/" + name, "HEAD")
    if status == 200:
        return digest(headers["Docker-Content-Digest"])
    # Only an absent tag is a cache miss. Do not hide auth or network failures.
    # Docker Hub can also refuse access to a repository that does not exist. Its website tells the two apart.
    if optional and (status == 404 or (status in (401, 403) and not repository_exists(repository.split("/")[-1]))):
        return None
    raise RuntimeError(f"Cannot read {ref}: {explain(status)}")


def explain(status):
    return "the pull limit of Docker Hub is reached" if status == 429 else f"Docker Hub answered {status}"


def manifest(ref, optional=False):
    """Return the digest and content of a manifest or index."""
    repository, value = split(ref)
    if not value.startswith("sha256:"):
        value = tag_digest(ref, optional)
        if value is None:
            return None, None
    return value, download(repository, "manifests", digest(value))


def config(repository, value):
    """Return the configuration of the platform image with this digest."""
    repository, _ = split(f"{repository}@")
    item = json.loads(download(repository, "manifests", value))
    return json.loads(download(repository, "blobs", digest(item["config"]["digest"])))


def download(repository, kind, value):
    if value not in contents:
        status, _, body = read(repository, f"{kind}/{value}")
        if status != 200:
            raise RuntimeError(f"Cannot read {repository}@{value}: {explain(status)}")
        if "sha256:" + hashlib.sha256(body).hexdigest() != value:
            raise RuntimeError(f"Unexpected content for {repository}@{value}")
        contents[value] = body
    return contents[value]


def tag(repository, name, content):
    """Give a tag to an index whose platforms are already in the repository."""
    value = "sha256:" + hashlib.sha256(content).hexdigest()
    status, headers, body = send(f"{REGISTRY}/v2/{repository}/manifests/{name}", token(repository, True), "PUT", content,
                                 Content_Type=json.loads(content)["mediaType"])
    if status != 201 or headers["Docker-Content-Digest"] != value:
        raise RuntimeError(f"Cannot publish {repository}:{name}: {explain(status)} {body.decode(errors='replace')}")
    contents[value] = content
    return value
