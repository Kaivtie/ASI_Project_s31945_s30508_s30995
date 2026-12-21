FROM python:3.11-slim

WORKDIR /app
COPY constraints.txt requirements/preflight-s4.txt ./
COPY --chmod=u=rwX,go=rX src/asi_project/ ./asi_project/
RUN python -m pip install --no-cache-dir --no-compile -c constraints.txt -r preflight-s4.txt \
    pyyaml autogluon.tabular==1.6.3 catboost==1.2.10

ENV PORT=8000
USER 1000:1000
CMD ["sh", "-c", "exec uvicorn asi_project.api.app:app --host 0.0.0.0 --port \"$PORT\""]
