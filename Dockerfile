FROM python:3.9-alpine

ENV PROJECT_DIR=/opt/project
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN true \
    && apk add --no-cache \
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

EXPOSE 8000

CMD sh -c "python manage.py migrate && python manage.py collectstatic --noinput && gunicorn ecom.wsgi:application -b 0.0.0.0:8000"
