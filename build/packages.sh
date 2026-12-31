#!/bin/sh
set -eu
export DEBIAN_FRONTEND=noninteractive
apt-get -o Acquire::Retries=4 update
xargs apt-get -o Acquire::Retries=4 install -y --no-install-recommends </tmp/packages
