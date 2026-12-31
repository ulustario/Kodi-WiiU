#!/usr/bin/env bash
# Ubuntu 24.04 system packages. Cemu upstream provides native package
# find modules (including FindwxWidgets with wx:: targets).
set -euo pipefail
sudo apt-get update
sudo apt-get install -y --no-install-recommends \
    clang lld cmake ninja-build nasm pkg-config git \
    libgtk-3-dev libwxgtk3.2-dev libglvnd-dev freeglut3-dev libx11-dev libx11-xcb-dev \
    libsdl2-dev libcurl4-openssl-dev libpugixml-dev rapidjson-dev \
    libboost-dev libboost-filesystem-dev libboost-program-options-dev libboost-nowide-dev \
    libboost-system-dev libzip-dev zipcmp zipmerge ziptool glslang-dev glslang-tools spirv-tools zlib1g-dev libzstd-dev \
    libssl-dev libglm-dev libfmt-dev libpng-dev libhidapi-dev \
    libusb-1.0-0-dev libbluetooth-dev libudev-dev libgcrypt20-dev libsecret-1-dev \
    libsystemd-dev libasound2-dev libpulse-dev libspeexdsp-dev \
    xvfb xauth mesa-vulkan-drivers vulkan-tools mesa-utils pulseaudio pulseaudio-utils
