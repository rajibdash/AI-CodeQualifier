#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"
VENV_DIR="${VENV_DIR:-${ROOT_DIR}/.venv}"

mkdir -p \
  "${ROOT_DIR}/tools" \
  "${ROOT_DIR}/mlops" \
  "${ROOT_DIR}/tests/unit_tests" \
  "${ROOT_DIR}/tests/integration_tests" \
  "${ROOT_DIR}/tests/cpp_test_fixtures"

"${PYTHON_BIN}" -m venv "${VENV_DIR}"
# shellcheck disable=SC1091
source "${VENV_DIR}/bin/activate"
python -m pip install --upgrade pip
pip install -r "${ROOT_DIR}/requirements.txt"

echo "CodeQualifier MVP environment initialized in ${VENV_DIR}"
echo "Run validation with: python -m unittest discover -s tests -v"
