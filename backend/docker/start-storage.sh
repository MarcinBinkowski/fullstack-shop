#!/bin/sh
# Starts the S3-compatible file store. The shop's key only reaches its own bucket,
# which is created on the first upload. Only the S3 port listens to other containers.
set -eu

config=/tmp/s3.json
umask 077
cat >"$config" <<JSON
{
  "identities": [
    {
      "name": "shop",
      "credentials": [{ "accessKey": "$SHOP_ACCESS_KEY", "secretKey": "$SHOP_SECRET_KEY" }],
      "actions": ["Admin:$BUCKET", "Read:$BUCKET", "Write:$BUCKET", "List:$BUCKET"]
    }
  ]
}
JSON
chown seaweed "$config"
exec /entrypoint.sh server -dir=/data -ip=127.0.0.1 -ip.bind=127.0.0.1 \
    -s3 -s3.ip.bind=0.0.0.0 -s3.config="$config" -s3.iam=false \
    -s3.port.iceberg=0 -s3.port.lance=0 -master.telemetry=false
