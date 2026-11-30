"""Kustomize base parses, the API is probed, and secrets are not literal env values."""

from pathlib import Path

import yaml

BASE = Path(__file__).resolve().parents[3] / "infra" / "k8s" / "base"
_SECRET_SUFFIXES = ("SECRET", "KEY", "PASSWORD")


def _docs():
    found = []
    for path in sorted(BASE.glob("*.yaml")):
        for doc in yaml.safe_load_all(path.read_text(encoding="utf-8")):
            if isinstance(doc, dict) and doc.get("kind"):
                found.append(doc)
    return found


def _containers(doc: dict) -> list[dict]:
    spec = (doc.get("spec") or {}).get("template", {}).get("spec") or {}
    return list(spec.get("containers") or [])


def test_k8s_manifests_parse_and_have_probes():
    docs = _docs()
    kinds = {doc["kind"] for doc in docs}
    assert {"Deployment", "StatefulSet", "Job", "ConfigMap", "Secret"} <= kinds

    api = next(
        doc for doc in docs if doc["kind"] == "Deployment" and doc["metadata"]["name"] == "api"
    )
    containers = _containers(api)
    assert containers
    assert api["spec"]["template"]["spec"]["terminationGracePeriodSeconds"] == 30
    for container in containers:
        assert container["livenessProbe"]["httpGet"]["path"] == "/healthz"
        assert container["readinessProbe"]["httpGet"]["path"] == "/readyz"
        assert container["resources"]["requests"]
        assert container["resources"]["limits"]

    workers = [
        doc
        for doc in docs
        if doc["kind"] == "Deployment" and str(doc["metadata"]["name"]).startswith("worker-")
    ]
    assert {doc["metadata"]["name"] for doc in workers} == {
        "worker-feedback",
        "worker-authoring",
        "worker-healer",
        "worker-analytics",
    }
    for doc in workers:
        roles = [
            item.get("value")
            for container in _containers(doc)
            for item in container.get("env") or []
            if item.get("name") == "WORKER_ROLE"
        ]
        assert roles and all(roles)

    forbidden: list[str] = []
    for doc in docs:
        for container in _containers(doc):
            for item in container.get("env") or []:
                name = str(item.get("name") or "")
                if "value" in item and name.endswith(_SECRET_SUFFIXES):
                    forbidden.append(f"{doc['metadata']['name']} {name}")
    assert forbidden == []
