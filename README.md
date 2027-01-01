# 十八国军棋 · AI 对战实验室

[参赛任务书](PROMPT.md) · [棋盘与规则](docs/RULES.md) · [输入输出约定](docs/ABI.md) · [C/C++ 头文件](sdk/junqi.h)

18 个独立的 C / C++ 选手在三维棋盘上同时布阵，轮流行棋。每国有单独的 Wasm 实例，布阵与每手各限 1 亿 Fuel，线性内存上限为 100 MB。支持 6 阵营同面和交错、3 阵营、2 阵营四种配置。

## 下载与发题

- **[Linux x86_64 离线答题包](https://raw.githubusercontent.com/sof-azertia-flores/18side/bundles-v1.0.0/junqi-agent-linux-x64.zip)** 内置编译器、Wasmtime 和两档 Wasm 陪练。发给答题 Agent 时，附上 [90 分钟任务书](PROMPT.md) 全文。
- [精简答题包](https://raw.githubusercontent.com/sof-azertia-flores/18side/bundles-v1.0.0/junqi-agent.zip) 适合已有 Python 开发环境的机器。
- [主办方工具包](https://raw.githubusercontent.com/sof-azertia-flores/18side/bundles-v1.0.0/junqi-organizer.zip) 包含计时、收件及裁判源码。可查阅[主办方操作说明](https://github.com/sof-azertia-flores/18side/blob/main/organizer/README.md)。
- [查看棋盘截图](https://github.com/sof-azertia-flores/18side/blob/main/docs/arena.png) · [版本说明](https://github.com/sof-azertia-flores/18side/releases/tag/v1.0.0) · [SHA-256 校验值](https://github.com/sof-azertia-flores/18side/blob/bundles-v1.0.0/SHA256SUMS.txt)

## 从 GitHub 启动三维对战

以下命令只下载 main 分支的最新源码，跳过含离线工具链的下载标签。

```bash
git clone --depth 1 --single-branch --no-tags --branch main https://github.com/sof-azertia-flores/18side.git
cd 18side
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 run.py serve
```

用浏览器打开 <http://127.0.0.1:3000/>，可以直接回放示例对局，也可点击「新建对局」选择陪练或加载自己的 Wasm。

## 离线包与命令行测试

解压后进入 `junqi` 目录。推荐 Linux x86_64、Python 3.10 至 3.13，预留至少 1 GB 磁盘。离线压缩包带有 `wheels/`，首次运行会在本地展开 Python 依赖和 Zig 编译器，无需 pip、网络、系统 Clang、Node 或 Docker。精简包请先执行上方创建虚拟环境、激活并安装依赖的三行命令。

```bash
python3 run.py smoke
python3 run.py test
cp examples/starter.c bot.cpp
python3 run.py build bot.cpp
python3 run.py bench build/bot.wasm --vs both --games 1
python3 run.py submit bot.cpp
```

`smoke` 编译模板并在四种配置下各自战 72 手。`test` 检查规则、视野、资源限制、隔离和两种编译模式。`submit` 重新编译用户源文件，四种配置开局自测通过后在当前目录原子写入 `submission.zip`。正式截止由主办方外部记录，生成压缩包后应确保主办方已收到。

## 单局和批量测试

```bash
# 内置的初级、高级陪练分别用 weak 和 strong 指定
python3 run.py play --mode inverse --teams build/bot.wasm strong --seed 21 -o build/replay.json

# 逐阵营指定。顺序即阵营号 0、1、2。可混用自写和内置 Wasm
python3 run.py play --mode axis --teams strong weak build/bot.wasm

# 所有座位默认初级，再单独替换 0 和 17 国。--seat 可重复到 18 国
python3 run.py play --mode cross --teams weak --seat 0=build/bot.wasm --seat 17=strong

# 每种模式、每档对手各跑 3 局，共 24 局
python3 run.py bench build/bot.wasm --mode all --vs both --games 3 --seed 40

# 仅一个国家使用本人的策略，其余 17 国含队友都用指定的陪练
python3 run.py bench build/bot.wasm --single --seat 2 --mode face --vs strong --games 3

# 另一个提交也可作为对手
python3 run.py bench build/bot.wasm --vs other.wasm --mode inverse --games 4
```

`play` 的模式为 face、cross、axis、inverse。`--teams` 只给一个策略会填满 18 国，给多个则须刚好等于阵营数。相同模块在每个座位都从新的私有实例开始。单局结果和批量统计以逐行 JSON 打印。winner 为阵营号，−1 为无胜方。reason 取 victory、quiet、limit 或 empty。faults 为技术错误，出现时命令退出码非零。无棋可走属于正常比赛结果。

`bench` 中第 i 局从 0 起，种子为 seed+i，受测阵营为 i 对阵营数取余，其他阵营都用对手策略。单座模式轮换受测国家 (seat+i) % 18。win、draw、loss 按该座位所属阵营计算。max_fuel 取受测程序全部布阵和决策峰值，decisions 是其调用次数。若有错误，另外打印涉及国家及错误原因。

## 还原单手输入输出

```bash
python3 run.py inspect build/replay.json --deploy 0 > build/deploy.json
python3 run.py inspect build/replay.json --ply 18 > build/turn18.json
```

输出的 `obs` 与头文件字段逐一对应，省略未使用的 events 和 moves 尾部。手数从 1 开始，`--ply 18` 表示第 18 手执行前。正常决策的 `out` 是实际布阵或选中的下标，`fuel` 为实测消耗。技术错误时返回 null 和原因。无棋可走时没有调用，不存在该手输入。请只使用本地裁判生成的完整可信回放。

## 三维观战

```bash
python3 run.py serve
```

本地浏览器访问 <http://127.0.0.1:3000/>。初始为示例回放的第 18 手。拖动旋转，按 Shift 拖动平移，滚轮缩放，点击棋盘或右侧国家编号查看单国布局。切换视角检查暗棋。空格播放，方向键逐手查看。右侧可导入、导出全知 JSON。新建对局可上传多个编译好的 Wasm，按阵营分配或展开后按国家分配。网页单局在独立子进程运行，120 秒后中断并提示改用 CLI，正式批测使用 CLI 的每次决策 Fuel 约束。

## 陪练标定

`bots/` 只分发 weak.wasm 和 strong.wasm。可用以下命令复现强陪练单独控制一个阵营、其余阵营使用初级陪练的表现。

```bash
python3 run.py bench strong --vs weak --games 12 --seed 7200
```

|模式|胜|和|负|技术错误|
|---|---:|---:|---:|---:|
|face|12|0|0|0|
|cross|7|2|3|0|
|axis|11|1|0|0|
|inverse|12|0|0|0|
|合计|42|3|3|0|

该组数据只用于检查两档陪练是否有可辨别的差距。跨面配置中强陪练也会输，建议更换测试种子并轮换阵营。

## 代码导航

- `arena/board.py` 构造坐标、节点类型和道路。 `arena/game.py` 实现裁决与可见性。
- `arena/abi.py` 组装参赛输入。 `arena/runtime.py` 配置 Wasmtime 与资源限制。
- `arena/compiler.py` 使用 Zig 编译本地可信源码。 `arena/match.py` 管理同时布阵、轮转和回放。
- `arena/cli.py` 提供命令行工具，`arena/server.py` 与 `web/` 提供观战端。 `tests/` 为可运行的回归测试。
- 本地工具会编译指定的本地源文件。正式比赛请仅在隔离环境复核他人源码，并使用原始裁判。服务仅供私人测试，没有公共上传站点所需的身份、配额和调度管理。
