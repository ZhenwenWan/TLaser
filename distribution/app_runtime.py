"""Runtime provenance for compiled application distributions."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent


@lru_cache(maxsize=1)
def manifest():
    value=json.loads((ROOT/'application_manifest.json').read_text(encoding='utf-8'))
    for relative,expected in value['compiled_sha256'].items():
        path=(ROOT/relative).resolve()
        if not path.is_relative_to(ROOT) or hashlib.sha256(path.read_bytes()).hexdigest()!=expected:
            raise RuntimeError('Application files differ from this release. Extract a fresh application package.')
    return value


def fingerprint(application):
    return manifest()['solver_fingerprints'][application]


def source_sha256(relative):
    return manifest()['original_source_sha256'][relative.replace('\\','/')]
