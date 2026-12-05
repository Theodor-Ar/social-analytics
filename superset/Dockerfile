FROM apache/superset:4.1.1

USER root

RUN pip install --no-cache-dir psycopg2-binary

COPY init_superset.sh /app/init_superset.sh
RUN sed -i 's/\r$//' /app/init_superset.sh && chmod +x /app/init_superset.sh

USER superset