# Lambda container image (TASK-0006), following movie-ranking-v2's pattern:
# base images pinned by digest, dependencies installed with --require-hashes,
# identity-client installed separately by 40-char SHA (git sources carry no hashes).
FROM public.ecr.aws/lambda/python:3.13@sha256:52dd585ea7dcaf2f13d7fc3c8413472c9afac1747dd56177e37bdaa94852c23a AS builder

COPY --from=ghcr.io/astral-sh/uv:0.9.26@sha256:9a23023be68b2ed09750ae636228e903a54a05ea56ed03a934d00fe9fbeded4b /uv /bin/uv

RUN (dnf install -y git || microdnf install -y git) && (dnf clean all || true)

WORKDIR /build

COPY pyproject.toml uv.lock ./

RUN uv export --frozen --no-dev --no-editable --no-emit-project --no-emit-package identity-client -o requirements.txt \
    && uv pip install --python /var/lang/bin/python3 --target /opt/deps --compile-bytecode --require-hashes -r requirements.txt \
    && uv pip install --python /var/lang/bin/python3 --target /opt/deps --compile-bytecode --no-deps \
       "identity-client @ git+https://github.com/srmccray/identity-service.git@685e496aee3289c39d8f931754b92a0469fcd167#subdirectory=packages/identity-client"

FROM public.ecr.aws/lambda/python:3.13@sha256:52dd585ea7dcaf2f13d7fc3c8413472c9afac1747dd56177e37bdaa94852c23a

COPY --from=builder /opt/deps ${LAMBDA_TASK_ROOT}
COPY src ${LAMBDA_TASK_ROOT}/src
COPY lambda_handler.py ${LAMBDA_TASK_ROOT}/lambda_handler.py

# Lambda's filesystem is read-only, so without shipped bytecode every cold start
# recompiles every module (TASK-0045). Dependencies are compiled by uv above.
RUN /var/lang/bin/python3 -m compileall -q -j 0 ${LAMBDA_TASK_ROOT}/src ${LAMBDA_TASK_ROOT}/lambda_handler.py

ENV PYTHONPATH=${LAMBDA_TASK_ROOT}/src:${LAMBDA_TASK_ROOT}

CMD ["lambda_handler.handler"]
