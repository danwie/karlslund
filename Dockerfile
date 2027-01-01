FROM python:3.13-alpine
RUN apk add --no-cache tzdata && adduser -D -u 1000 app && install -d -o app /data
WORKDIR /srv
COPY app app
USER app
ENV DATA_DIR=/data PORT=8097 PYTHONUNBUFFERED=1
HEALTHCHECK --interval=1m --timeout=5s CMD wget -q --spider http://127.0.0.1:8097/ || exit 1
CMD ["python", "-m", "app.server"]
