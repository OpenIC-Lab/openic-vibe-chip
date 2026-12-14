# Participant tools only. All tasks, solutions and scoring code stay outside.
FROM debian:bookworm-slim AS pdk
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates git
ARG IHP_REV=e73adb4045731ddec21634146d536380057f6a26
RUN git init /src && cd /src && \
    git fetch --depth 1 https://github.com/IHP-GmbH/IHP-Open-PDK.git "$IHP_REV" && \
    git checkout FETCH_HEAD -- LICENSE ihp-common ihp-sg13g2 && \
    test -s ihp-sg13g2/libs.ref/sg13g2_stdcell/lib/sg13g2_stdcell_typ_1p20V_25C.lib

FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    iverilog ngspice yosys python3 make && rm -rf /var/lib/apt/lists/* && \
    useradd -m -u 10001 designer && mkdir /work && chown designer /work
COPY --from=pdk /src/LICENSE /opt/pdks/LICENSE
COPY --from=pdk /src/ihp-common /opt/pdks/ihp-common
COPY --from=pdk /src/ihp-sg13g2 /opt/pdks/ihp-sg13g2
ENV PDK_ROOT=/opt/pdks PDK=ihp-sg13g2
ENV STD_CELL_LIB=/opt/pdks/ihp-sg13g2/libs.ref/sg13g2_stdcell/lib/sg13g2_stdcell_typ_1p20V_25C.lib
USER designer
WORKDIR /work
RUN iverilog -V && ngspice --version && yosys -Q -p "read_liberty -lib -ignore_miss_func $STD_CELL_LIB"
CMD ["/bin/bash"]
