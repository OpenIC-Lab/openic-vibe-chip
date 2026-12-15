# OpenIC Vibe Chip · private

赛事组织方工作区，保持私有。赛题维护入口见[题库发布](#题库发布)。只向选手交付通过验证的工具镜像，评测脚本、参考解、选手设计、账号凭据不随镜像分发。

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

在私有 openic-server 里维护赛程。所有路径以 `/api/v1` 为前缀，时间为 Unix 毫秒。先在隔离测试环境验证周赛和月赛的场次、镜像和题目。正式比赛继续由管理员排期。每小时的展示题库同步不会排期、取件或提前发布赛题。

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

## 题库发布

题库维护在本仓库的 `chateda` 分支。仓库保持私有。`catalog/public` 只放已审阅、允许展示给平台访客的内容。提交前检查文件中的文本、链接、署名、许可证和测试向量。不要把参考实现、未开赛题目、隐藏用例、提交件、令牌或内部路径写入这些文件。

| 维护对象 | 编辑位置 | 交付文件 |
| --- | --- | --- |
| 模拟每日题与配对 | [原始目录](catalog/sources/analog.json)，在 [导入脚本](import_analog.py) 维护固定版本与署名规则 | [analog.json](catalog/public/analog.json) |
| 数字每日题 | [RTLLM 选择与导入脚本](import_rtllm.py)，只导入许可、题面及公开测试输入 | [digital.json](catalog/public/digital.json) |
| 历届冠军 | 直接维护各届档案、来源、指标与评分类型 | [champions.json](catalog/public/champions.json) |
| 同片运放 | 直接维护原题、负载、选通、版图散列与指标边界 | [podium.json](catalog/public/podium.json) |
| 获奖作品 | 直接维护原作 `brief`、改编题 `objective`、验证步骤与指标，`call` 为可选征题公告 | [awards.json](catalog/public/awards.json) |
| 性能挑战 | 直接维护上游版本、镜像摘要和各题按工艺划分的 `cases` | [limits.json](catalog/public/limits.json) |
| 长期科研方向 | 直接维护两个方向的简介及选题，每个选题包含名称、问题和实验 | [research.json](catalog/public/research.json) |

### 整理与提交

1. 维护上表相应源文件。保留已发布的 ID，避免破坏选手收藏与分享链接。每个双语文案使用 `{"zh":"中文","en":"English"}`。每日练习条目沿用 `zh`、`en` 和独立的题目字段。新增工艺时为每道性能题补齐该工艺的基线与约束。更新题面无需重新发布网页。新增评分算法或改变数据结构时需同步升级消费者。
2. 在仓库根目录运行 `python3 prepare_catalog.py`。脚本整理模拟练习，检查目录、重复字段、编号、工艺覆盖和体积，输出与后端相同的 SHA-256 快照版本。普通更新直接保留现有数字题包。
3. 更新数字题时，下载 [RTLLM 固定版本 ZIP](https://codeload.github.com/hkust-zhiyao/RTLLM/zip/51ed553d0ffd32797a1a0a13e051656bf302c81f)，运行 `python3 prepare_catalog.py --rtllm-zip /path/to/RTLLM.zip`。脚本按白名单读取归档中的文件，不执行上游代码。也可用单独的 `import_rtllm.py` 从已有离线源目录导入。
4. 将变动的源资料及对应的 `catalog/public/*.json` 放在同一次提交中。若版本回退，恢复这一组文件。服务端仅请求上述七个展示文件，其他目录不会同步。

### 后端同步

`openic-server` 主进程启动时和每小时读取 GitHub 目录列表，依据 Git blob SHA 直接下载有变化的文件。校验整批数据后原子更新缓存。下载或校验失败继续展示上一份。前端按需从 `/api/v1/vibe/catalog?section=…` 取数，切换页面或刷新时读取最新快照。研究记录和正式赛程仍由后端独立管理。

首次启用顺序为私有题库、后端、前端。仅向后端配置 `OPENIC_VIBE_CATALOG_TOKEN`，限定为本仓库的 Contents 只读权限。默认 `OPENIC_VIBE_CATALOG_REF=chateda`、`OPENIC_VIBE_CATALOG_INTERVAL=1h`。在独立验收环境将 `OPENIC_VIBE_CATALOG_DIR` 指向本仓库的 `catalog/public` 绝对路径，即可让前后端契约用例使用同一套数据。后端首次成功同步前且没有有效缓存时，题库接口返回 503。
