FROM debian:bookworm-slim
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends openssh-server ca-certificates iproute2 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd -m -s /bin/bash ops \
    && printf "ops:%s\n" "$(head -c 32 /dev/urandom | base64)" | chpasswd \
    && mkdir -p /run/sshd /hostkeys
COPY sshd_config /etc/ssh/sshd_config
COPY entrypoint.sh /entrypoint.sh
RUN chmod 755 /entrypoint.sh
EXPOSE 22
ENTRYPOINT ["/entrypoint.sh"]
