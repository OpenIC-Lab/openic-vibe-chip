"""Package public practice inputs from an offline checkout or a pinned GitHub ZIP.

Download https://codeload.github.com/hkust-zhiyao/RTLLM/zip/<REV> directly
or pass a local checkout containing REV. No upstream code is executed.
"""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path, PurePosixPath
import subprocess
from zipfile import ZipFile

REV = "51ed553d0ffd32797a1a0a13e051656bf302c81f"
METADATA = {
    "repo": "https://github.com/hkust-zhiyao/RTLLM",
    "rev": REV,
    "source": "RTLLM",
    "version": "2.1",
    "attribution": "© 2024 Nora Lu",
    "licenseId": "MIT",
}
FIXTURES = {
    "design_description.txt", "testbench.v", "tdata.txt", "test_data.dat",
    "reference.dat", "reference.txt", "rempty.txt", "tri_gen.txt", "wfull.txt",
}
GROUPS = ("Arithmetic", "Control", "Memory", "Miscellaneous")
OUTPUT = Path(__file__).resolve().parent / "catalog/public/digital.json"
# Keep the order stable. The Shanghai daily rotation starts at the first entry.
TASKS = """multi_pipe_8bit|8 位流水线乘法器|8-bit pipelined multiplier
fsm|Mealy 序列识别器|Mealy sequence detector
width_8to16|8 转 16 位数据拼接|8-to-16 bit converter
adder_8bit|8 位加法器|8-bit adder
LFSR|线性反馈移位寄存器|Linear feedback shift register
edge_detect|边沿检测器|Edge detector
accu|串行数据累加器|Serial accumulator
adder_16bit|16 位全加器|16-bit full adder
JC_counter|64 位约翰逊计数器|64-bit Johnson counter
parallel2serial|并串转换器|Parallel to serial
adder_bcd|4 位 BCD 加法器|4-bit BCD adder
LIFObuffer|后进先出缓冲区|LIFO buffer
freq_div|时钟分频器|Clock divider
multi_8bit|8 位移位加法乘法器|8-bit shift-add multiplier
counter_12|模 12 计数器|Modulo-12 counter
barrel_shifter|桶形移位器|Barrel shifter
pulse_detect|脉冲检测器|Pulse detector
adder_pipe_64bit|64 位流水线加法器|64-bit pipelined adder
sequence_detector|1001 序列检测器|1001 sequence detector
RAM|双端口 RAM|Dual-port RAM
multi_booth_8bit|8 位 Booth 乘法器|8-bit Booth multiplier
freq_divbyfrac|小数分频器|Fractional divider
comparator_3bit|3 位比较器|3-bit comparator
up_down_counter|可逆计数器|Up/down counter
asyn_fifo|异步 FIFO|Asynchronous FIFO
div_16bit|16 位除法器|16-bit divider
serial2parallel|串并转换器|Serial to parallel
ROM|只读存储器|Read-only memory
fixed_point_adder|定点加法器|Fixed-point adder
traffic_light|交通信号灯控制器|Traffic light controller
freq_divbyodd|奇数分频器|Odd clock divider
multi_pipe_4bit|4 位流水线乘法器|4-bit pipelined multiplier
right_shifter|右移寄存器|Right shift register
synchronizer|多位数据同步器|Multi-bit synchronizer
sub_64bit|64 位减法器|64-bit subtractor
instr_reg|指令寄存器|Instruction register
adder_32bit|32 位超前进位加法器|32-bit carry-lookahead adder
signal_generator|三角波发生器|Triangle wave generator
multi_16bit|16 位无符号乘法器|16-bit unsigned multiplier
alu|32 位算术逻辑单元|32-bit ALU
comparator_4bit|4 位比较器|4-bit comparator
calendar|万年历|Perpetual calendar
fixed_point_substractor|定点减法器|Fixed-point subtractor
square_wave|方波发生器|Square wave generator
pe|32 位乘累加器|32-bit multiply-accumulate unit
float_multi|单精度浮点乘法器|Single-precision multiplier"""
WARNINGS = {"alu", "asyn_fifo", "calendar", "square_wave", "adder_32bit"}


@contextmanager
def upstream(repo):
    if repo.is_file():
        prefix = f"RTLLM-{REV}/"
        with ZipFile(repo) as archive:
            # Never extract an upstream archive or include reference RTL.
            names = [name[len(prefix):] for name in archive.namelist()
                     if name.startswith(prefix) and not name.endswith("/")]
            if not names or len(names) != len(set(names)):
                raise ValueError("expected the reviewed GitHub revision ZIP")
            if archive.comment and archive.comment.strip() != REV.encode():
                raise ValueError("ZIP commit ID does not match REV")

            def read(path):
                entry = archive.getinfo(prefix + str(path))
                if entry.file_size > 1024 * 1024:
                    raise ValueError(f"large practice input {path}")
                return archive.read(entry).decode("utf-8")

            yield names, read
    else:
        def git(*args):
            return subprocess.check_output(["git", "-C", repo, *args]).decode("utf-8")

        def read(path):
            return git("show", f"{REV}:{path}")

        yield git("ls-tree", "-r", "--name-only", REV, *GROUPS).splitlines(), read


def build(names, read):
    paths = sorted(PurePosixPath(p) for p in names if p.split("/")[0] in GROUPS)
    tasks = []
    for row in TASKS.splitlines():
        key, zh, en = row.split("|")
        folder, = [p.parent for p in paths if p.parent.name == key and p.name == "design_description.txt"]
        files = {p.name: read(p) for p in paths if p.parent == folder and p.name in FIXTURES}
        if not files.get("testbench.v") or not files.get("design_description.txt") or len(folder.parts) != 3:
            raise ValueError(key)
        tasks.append(dict(id=key, zh=zh, en=en, path=folder.as_posix(),
                          module="fixed_point_subtractor" if key == "fixed_point_substractor" else key,
                          warning=key in WARNINGS, files=files))
    license_text = read("LICENSE")
    if (not license_text.startswith("MIT License") or not tasks or
            len({item["id"] for item in tasks}) != len(tasks)):
        raise ValueError("recheck upstream license and selection")
    return dict(METADATA, license=license_text, tasks=tasks)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repo", type=Path, help="offline RTLLM checkout or revision ZIP")
    args = cli.parse_args()
    with upstream(args.repo) as (names, read):
        compiled = build(names, read)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(compiled, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
