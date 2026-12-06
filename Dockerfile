FROM ros:jazzy-ros-base

RUN apt-get update && \
    DEBIAN_FRONTEND=noninteractive apt-get install -y \
    ros-jazzy-demo-nodes-cpp \
    ros-jazzy-demo-nodes-py \
    ros-jazzy-rmw-cyclonedds-cpp \
    iproute2 \
    iputils-ping \
    tcpdump \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
