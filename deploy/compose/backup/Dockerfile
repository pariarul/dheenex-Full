# Backup runner: pg_dump/pg_restore (client >= server version), rclone for off-site copies, tini.
ARG PG_MAJOR=18
FROM postgres:${PG_MAJOR}-alpine
RUN apk add --no-cache rclone tini tzdata
COPY --chmod=0755 backup.sh restore.sh backup-loop.sh /usr/local/bin/
ENTRYPOINT ["/sbin/tini", "--"]
CMD ["backup-loop.sh"]
