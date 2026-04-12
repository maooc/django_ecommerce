FROM python:3.9.6-alpine3.14

ENV PROJECT_DIR=/opt/project

RUN true \
    && apk add --upgrade \
    && apk add \
      musl-dev \
      build-base \
      postgresql-dev \
      libffi-dev \
      jpeg-dev \
      zlib-dev \
      libjpeg

WORKDIR $PROJECT_DIR

COPY requirements.txt requirements.txt

RUN true \
    && python -m pip install --upgrade pip \
    && python -m pip install -r $PROJECT_DIR/requirements.txt

COPY . .

RUN mkdir -p $PROJECT_DIR/ecom/static

RUN addgroup -g 1000 appgroup && adduser -u 1000 -G appgroup -s /bin/sh -D appuser

RUN chown -R appuser:appgroup $PROJECT_DIR

USER appuser

ENTRYPOINT ["sh", "-c", "python manage.py migrate && python manage.py collectstatic --noinput && gunicorn ecom.wsgi:application -c ecom/gunicorn.py"]

EXPOSE 8000
