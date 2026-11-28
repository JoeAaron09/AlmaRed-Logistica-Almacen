FROM mysql:8.4
COPY secrets-entrypoint.sh /usr/local/bin/secrets-entrypoint.sh
RUN chmod 755 /usr/local/bin/secrets-entrypoint.sh
ENTRYPOINT ["/usr/local/bin/secrets-entrypoint.sh"]
CMD ["mysqld"]
