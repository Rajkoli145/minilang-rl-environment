# The single container image — built for BOTH the agent run and the verifier.
# Install every system dependency plus verifier deps (pytest) here.
# Never COPY solution/ or tests/ — tests are mounted at verify time only.
FROM public.ecr.aws/docker/library/python:3.13-slim-bookworm@sha256:01f42367a0a94ad4bc17111776fd66e3500c1d87c15bbd6055b7371d39c124fb

# Pin all Python deps — includes the verifier's test dependencies (pytest,
# pytest-json-ctrf), baked into the single image so the verifier installs
# nothing at verify time.
RUN pip install --no-cache-dir \
    pytest==8.4.1 \
    pytest-json-ctrf==0.3.5

# Input data (interpreter source, language specification) — NOT ground truth.
COPY data /app/data

# Pre-create the parent dir of every output path named in instruction.md.
RUN mkdir -p /app
WORKDIR /app
