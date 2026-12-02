# Validation only. NOT an approved oracle deployment image.
# Official python:3.12-slim-bookworm linux/amd64 digest recorded 2026-10-06.
FROM python@sha256:2ed6491b93cd49272ee6de2b5a38440c3448360322c089fc23e370722d74179d
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt /app/requirements.txt
COPY deploy/requirements-linux.lock /app/deploy/requirements-linux.lock
RUN python -m pip install --no-cache-dir --require-hashes -r deploy/requirements-linux.lock
RUN groupadd --gid 10001 chromapath && useradd --uid 10001 --gid 10001 --create-home chromapath
COPY src /app/src
COPY api /app/api
COPY deploy /app/deploy
COPY tests/test_async_jobs.py /app/tests/test_async_jobs.py
COPY tools/async_job_audit.py /app/tools/async_job_audit.py
COPY tools/linux_pilot_preflight.py /app/tools/linux_pilot_preflight.py
COPY tools/pilot_serial_dispatch.py /app/tools/pilot_serial_dispatch.py
COPY tests/test_linux_pilot.py /app/tests/test_linux_pilot.py
RUN mkdir -p /validation /app/outputs/backend-investigation/async-jobs && chown -R 10001:10001 /validation /app/outputs
USER 10001:10001
# Linux result MUST be produced by a real container, not inferred from this file.
CMD ["python", "-m", "tools.linux_pilot_preflight", "--output", "/validation"]
