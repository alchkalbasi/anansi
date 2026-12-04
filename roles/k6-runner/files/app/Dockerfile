ARG K6_IMAGE
ARG PYTHON_IMAGE
FROM ${K6_IMAGE} AS k6
FROM ${PYTHON_IMAGE}
COPY --from=k6 /usr/bin/k6 /usr/local/bin/k6
WORKDIR /app
COPY app.py index.html ./
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1
USER 10001:10001
CMD ["python", "-u", "app.py"]
