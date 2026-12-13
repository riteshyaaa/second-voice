FROM nginx:stable-alpine@sha256:f0727776f9401cbf050049551a438f4a5343b007220b14c9432af54a0bb9a849 AS nginx
RUN apk upgrade --no-cache busybox busybox-binsh ssl_client zlib
USER 101:101

FROM postgres:16-alpine@sha256:38fc304aa5b136f221507ef048367b45c83eb46f171b72bb944de128966a79d6 AS postgres
# Only the UID 0 branch of the official entrypoint uses gosu.
RUN test "$(id -u postgres)" = 70 && rm /usr/local/bin/gosu
USER postgres
