FROM debian:bookworm-slim
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends gcc gcc-arm-none-eabi libnewlib-arm-none-eabi binutils-arm-none-eabi make python3 python3-dev python3-pip libffi-dev git ca-certificates >/dev/null
RUN pip3 install --break-system-packages -q "cffi==1.17.1" "greenlet>=3" "Jinja2==3.1.4" "markupsafe" "pyserial" "paho-mqtt" "numpy" 2>&1 | tail -1
# Pinned so results do not change under your feet; 7ac453b is Snapmaker's "firmware 2.1.0" release (4 Nov 2026).
# Still on 2.0.0? docker build --build-arg U1_KLIPPER_REF=93cb12f -t u1-dryrun .  On 2.2.0: U1_KLIPPER_REF=ec74215 (CI checks all three)
ARG U1_KLIPPER_REF=7ac453b
RUN git clone -q https://github.com/Snapmaker/u1-klipper.git /opt/klipper && git -C /opt/klipper checkout -q $U1_KLIPPER_REF
WORKDIR /opt/klipper
# one data dictionary per MCU type, built from Snapmaker's own Kconfig files
RUN mkdir -p /opt/dicts && for c in at32f403a_config at32f415_config klippy_mcu_config; do \
      make -s clean >/dev/null 2>&1; cp lava/$c .config; make -s olddefconfig >/dev/null 2>&1; make -s -j8 out/klipper.dict >/dev/null 2>&1 || make -s -j8 2>&1 | tail -3; \
      cp out/klipper.dict /opt/dicts/$c.dict && echo built $c; \
    done
# Snapmaker commented out chelper's auto-build, so it is compiled here
RUN cd klippy/chelper && gcc -Wall -g -O2 -shared -fPIC -flto -fwhole-program -fno-use-linker-plugin -o c_helper.so pyhelper.c serialqueue.c stepcompress.c itersolve.c trapq.c pollreactor.c msgblock.c trdispatch.c kin_*.c 2>&1 | tail -3; ls -la c_helper.so
RUN python3 -c "import sys;sys.path.insert(0,'klippy');import chelper;chelper.get_ffi();print('chelper ok')"
COPY dryrun /app/dryrun
ENTRYPOINT ["python3", "/app/dryrun/run.py"]
WORKDIR /work
