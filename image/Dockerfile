FROM python

WORKDIR /src

ARG DEBIAN_FRONTEND=noninteractive

ENV DISPLAY=":5"
ENV RESOLUTION=1280x1024x24

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    git \
    g++ \
    curl \
    wget \
    xvfb \
    meson \
    mesa-utils \
    libglm-dev \
    libpng-dev \
    libglfw3-dev \
    freeglut3-dev \
    libopencv-dev \
    libprotobuf-dev \
    libgl1-mesa-dev \
    libglu1-mesa-dev \
    x11-xserver-utils \
    protobuf-compiler \
    nlohmann-json3-dev \
    ca-certificates
RUN pip install --upgrade pip
RUN pip install opencv-python shapely scikit-learn Flask pathlib json

COPY src /src

CMD (/usr/bin/Xvfb :5 -screen 0 ${RESOLUTION} +extension GLX +extension RANDR &) && \
    python main.py

