"""Build the practice library from the reviewed RTLLM git revision, without running upstream code."""
import argparse
import json
from pathlib import Path
import subprocess

REV = "51ed553d0ffd32797a1a0a13e051656bf302c81f"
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


def build(repo, site):
    def git(*args):
        return subprocess.check_output(["git", "-C", repo, *args]).decode("utf-8")

    def read(path):
        return git("show", f"{REV}:{path}")

    paths = [Path(p) for p in git("ls-tree", "-r", "--name-only", REV,
                                  "Arithmetic", "Control", "Memory", "Miscellaneous").splitlines()]
    tasks = []
    for row in TASKS.splitlines():
        key, zh, en = row.split("|")
        folder, = [p.parent for p in paths if p.parent.name == key and p.name == "design_description.txt"]
        files = {p.name: read(p) for p in paths if p.parent == folder
                 and (p.name == "testbench.v" or p.suffix in {".txt", ".dat"})}
        if not files.get("testbench.v") or len(folder.parts) != 3:
            raise ValueError(key)
        tasks.append(dict(id=key, zh=zh, en=en, path=str(folder),
                          module="fixed_point_subtractor" if key == "fixed_point_substractor" else key,
                          warning=key in WARNINGS, files=files))
    license_text = read("LICENSE")
    if not license_text.startswith("MIT License") or len({item["id"] for item in tasks}) != 46:
        raise ValueError("recheck upstream license and selection")
    output = site / "src/components/vibe/rtllm.json"
    output.write_text(json.dumps(dict(repo="https://github.com/hkust-zhiyao/RTLLM", rev=REV,
                                      license=license_text, tasks=tasks),
                                 ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repo", type=Path)
    cli.add_argument("site", type=Path)
    args = cli.parse_args()
    build(args.repo, args.site)
