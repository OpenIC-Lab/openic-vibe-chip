# OpenIC Vibe Chip · private

赛事组织方工作区。只向选手交付通过验证的工具镜像，评测脚本、参考解、选手设计、账号凭据不随镜像分发。

## 本地热身题

| 赛道 | 输入 | 验证 | 计分 |
| --- | --- | --- | --- |
| 数字 | 单个 Verilog 文件，组合模块 `sat_add`，`a`、`b`、`y` 均为 8 位有符号数 | 将 `a+b` 限制在 −128 到 127，Icarus Verilog 穷举 65536 对输入 | 正确率乘 10000 后向下取整 |
| 模拟 | JSON 整数 `r_ohm` 在 1000 到 100000，`c_pf` 在 10 到 1000 | 理想电压源、串联电阻、对地电容，ngspice 测量低通 −3.0103 dB 截止频率，目标 100 kHz | 每偏离 10 Hz 扣 1，取整，下限 0 |

分数以百分之一分为单位。两道原创样题用于验证流程，暂不考察 PPA 和晶体管级工艺角。实际比赛题目及评分规则另行确定。

使用 Python 3、Icarus Verilog、ngspice 运行已审核的本地样本。

```sh
python3 -m unittest -v
python3 check.py digital digital/reference.v
python3 check.py analog analog/reference.json
```

`check.py` 只做功能自测。Verilog 可以影响仿真器和测试输出。不要在网站、生产主机或持有凭据的机器上运行选手代码。正式自动评测还需独立一次性隔离环境、资源上限、禁网、可信结果通道和反作弊验证。服务端只存储文本和摘要，只有管理员可以取件并写入核验后的分数。

## 参赛环境

```sh
docker build --pull -t vibe-chip:local .
docker run --rm --network none -it -v "$PWD/work:/work" vibe-chip:local
```

先创建可供容器用户 10001 写入的 `work` 目录。镜像包含 Icarus Verilog、Yosys、ngspice 和固定提交的 [IHP Open PDK](https://github.com/IHP-GmbH/IHP-Open-PDK/tree/e73adb4045731ddec21634146d536380057f6a26)。保留上游许可证。SG13G2 数字库路径见 `STD_CELL_LIB`。模拟热身题仅用理想无源器件，晶体管模型与 OSDI 插件尚未验证。每场锁定实际镜像摘要，不使用浮动标签。

## 赛事接口

在私有 openic-server 里维护赛程。所有路径以 `/api/v1` 为前缀，时间为 Unix 毫秒。先在隔离测试环境验证周赛和月赛的场次、镜像和题目。此仓库没有自动发布、生产排期或自动取件任务。

- `GET /vibe?round=1` 返回指定场次。省略场次时优先使用直播中的场次。未开赛不返回题面。
- 登录用户通过 `PUT /vibe/1/entry` 写入 `{"kind":"race","enabled":true,"agent":"agent-01","harness":"Pi","model":""}`。观赛预约使用 `watch`。各自可独立取消，比赛开始后锁定参赛名单。报名时告知选手，现场和榜单公开 Agent 名称、工具、模型、GitHub 头像和用户名。
- 参赛 Agent 使用已有账号凭据调用 `PUT /vibe/1/stage`，只传 `{"stage":"design"}`、`simulate`、`synthesize` 或 `verify`，间隔至少 3 秒。物理实现赛还支持 `place`、`route` 和 `timing`。禁止传入原始对话和文件内容。
- `POST /vibe/1/submit` 只接收 `{"source":"..."}`，每份上限 64 KiB。物理实现赛仅收非空 JSON 参数对象。网站不执行物理实现。相同 SHA-256 不重复计数，单场最多 20 份。按服务端收件时间判定，含开始时刻，不含截止时刻。
- 管理员使用 `PUT /admin/vibe/1/schedule` 提交 `track`、`starts`、`ends`、`problem` 和 `image`（仓库名和 `@sha256:` 摘要）。第 1 场默认数字赛。周赛和月赛共用场次编号，`track` 仅允许 `digital`，排期字段见下文。开赛后不能修改赛题。只有实际比赛镜像和题面就绪后才能排期。
- 管理员从 `GET /admin/vibe/1/pending` 取出最多 20 份未评设计。在独立隔离环境核验后，用 `PUT /admin/vibe/1/score` 提交 `id`、`digest` 和 `score`。只允许写入一次。榜单取每个账号最高分，同分取最早提交。

## 批量准备数字周赛和月赛

运行 `python3 schedule.py 起始轮次 带时区的ISO开赛时间 tasks.json --series weekly`。月赛改为 `--series monthly`。脚本只输出管理员请求，不联网。周赛每七天一场，月赛从起始日按自然月排期，遇短月使用当月最后一天。两类赛事各用一批未占用的编号。

每项需提供 `title`、`minutes`、`format`、`problem`、`image` 和 `origin`。赛型从 `design`（从规格实现 RTL）、`optimize`（给定 RTL 做等价优化）和 `physical`（固定 RTL，提交参数）中选择。`title` 与署名会提前公开，私有题面和优化基线放在 `problem` 内。镜像必须带 SHA-256 摘要。

原创题使用 `"origin":"original"`。改编题使用 `"origin":"open-source"`，且 `credits` 数组中的每个项目需提供 `name`、`url`（公开 HTTPS 项目链接）与 `license`。保留各项目要求的许可文件和版权声明。公开链接使用项目主页，避免提前泄露题面。

## 每日练习

`python3 import_rtllm.py 本地RTLLM目录 本地openic-site目录` 从 [RTLLM](https://github.com/hkust-zhiyao/RTLLM) 固定版本读取 46 道题的题面、测试台、数据和 MIT 许可，生成网站练习库。只使用 Icarus Verilog 13.0 中对齐参考模块名后上游测试通过的题目。测试结果只用于初筛。参考 RTL 不进入提示词或网站。模拟热身样本保留在私有工具仓库，不进入比赛排期。
