#!/usr/bin/env bash
# SBOM (CycloneDX) y escaneo de vulnerabilidades de los dos servicios Node de Online Boutique,
# en la versión que usa el laboratorio de la tesina (chart 0.10.7, imágenes v0.10.7).
#
# Se usó Trivy v0.69.3, la versión que Aqua indica como segura después del incidente de marzo
# de 2026 (GHSA-69fq-xp46-6x23). Antes de usarlo se verificó el binario:
#   sha256sum contra trivy_0.69.3_checksums.txt de la release, y
#   python3 -m sigstore verify identity --bundle trivy_0.69.3_Linux-64bit.tar.gz.sigstore.json \
#     --cert-identity "https://github.com/aquasecurity/trivy/.github/workflows/reusable-release.yaml@refs/tags/v0.69.3" \
#     --cert-oidc-issuer https://token.actions.githubusercontent.com trivy_0.69.3_Linux-64bit.tar.gz
# Escaneo hecho el 29/11/2026 (base de Trivy actualizada ese mismo día).
set -euo pipefail

REGISTRO=us-central1-docker.pkg.dev/online-boutique-ci/microservices-demo
for servicio in currencyservice paymentservice; do
    imagen=$REGISTRO/$servicio:v0.10.7
    trivy image --quiet --format cyclonedx --output sbom-$servicio.json $imagen
    trivy image --quiet --scanners vuln --format json --output vulns-$servicio.json $imagen
done
