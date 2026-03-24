FROM apache/spark:3.5.0-scala2.12-java11-python3-r-ubuntu

USER root

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3-pip tini \
    && rm -rf /var/lib/apt/lists/*

RUN pip3 install --no-cache-dir \
    ipykernel==6.29.5 \
    jupyterlab==4.2.7 \
    notebook==7.2.2

RUN mkdir -p /home/jovyan/work /home/jovyan/.local/share/jupyter \
    && chown -R spark:spark /home/jovyan

ENV HOME=/home/jovyan
ENV SPARK_HOME=/opt/spark
ENV PYSPARK_PYTHON=python3
ENV PYSPARK_DRIVER_PYTHON=python3
ENV PYTHONPATH=/opt/spark/python:/opt/spark/python/lib/py4j-0.10.9.7-src.zip

USER spark
WORKDIR /home/jovyan/work

EXPOSE 8888

ENTRYPOINT ["tini", "-g", "--"]
CMD ["bash", "-lc", "jupyter lab --ip=0.0.0.0 --port=8888 --no-browser --ServerApp.root_dir=/home/jovyan/work --IdentityProvider.token='' --ServerApp.password=''"]
