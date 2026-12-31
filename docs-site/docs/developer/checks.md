---
icon: lucide/shield-check
---

# Tests and Checks

GitHub runs these on every pull request. They are in `.github/workflows/`.

| Workflow | Checks |
| -------- | ------ |
| `tests.yml` | The tests, and the code with ruff |
| `docs.yml` | That this site and the help in the app build without a warning, and that its pages, pictures and settings are complete |
| `image-scan.yml` | That the Docker image builds, starts, has its help and opens its pages with a small collection, on amd64 and arm64, and has no serious vulnerability |
| `security.yml` | The Python packages, the libraries that the pages load from a CDN, the workflows, and the whole history for secrets |
| `codeql.yml` | The Python code, the JavaScript and the workflows, for unsafe code |

A serious vulnerability fails a check only when it has a fix. When a pull request changes nothing but documentation, the image and the tests are skipped, except those of the pages.

How to run the tests and ruff yourself is in [Running from Source](setup.md#tests).

## 📚 Libraries from a CDN {#cdn}

Each one needs its version and an `integrity` hash in the template. To check them for vulnerabilities, with npm installed:

```bash
python3 .github/scripts/audit_cdn_libraries.py
```

## 📅 By themselves {#weekly}

Every Monday the packages and the published image are checked again, as new vulnerabilities are found in what did not change. Dependabot then also opens pull requests with new versions.
