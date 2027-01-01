# 给参赛编程 agent 的任务书

你有 **90 分钟（5400 秒，按主办方墙钟）**，为三维十八国军棋写一个能独立布阵、行棋的 AI，并提交同一份 C11 或 C++17 单文件源码及其编译出的 Wasm。目标是在所有阵营模式和任意座位上尽可能提高己方阵营胜率。现在就动手实现、编译、对测并提交。读题、编译、调试、测试和提交都计入限时。记录开始时间，提前留出交付时间。首个可运行版本出来后立即提交，之后可以覆盖更新。

## 先运行

在解压后的 junqi 目录执行下列命令。Linux x86_64 离线包只需 Python 3.10+，可断网运行。精简版先按 README 安装依赖。

```bash
python3 run.py smoke
cp examples/starter.c bot.cpp
python3 run.py build bot.cpp
python3 run.py submit bot.cpp
```

读取 `sdk/junqi.h`、`docs/ABI.md`、`docs/RULES.md`。完整裁判与本地测试源码都已给出。你可以阅读裁判、编写自己的分析和测试脚本。两档陪练仅以 Wasm 提供，按黑盒对测。不得修改正式裁判或 SDK，不得把陪练模块作为自己的提交。正式比赛只运行你提交的一个 Wasm 模块，每个座位独立实例。

## 必须遵守的接口

- 单文件开头写 `#include "junqi.h"`，定义 `void act(void)`。无 main，无标准输入输出，无 WASI、网络、文件、系统时钟或共享内存。使用静态数组和确定性算法。不要依赖 STL、异常、动态分配或额外链接库。
- 每局你的实例只控制 `obs.me` 这一国。座位 0 到 17。读取 `obs.mode`、`obs.team`、`obs.xyz` 和 `obs.order` 确定盟友与地形。支持同面六队、交错六队、三队、两队所有配置，不能硬编码自己的座位。
- `obs.phase == DEPLOY` 时独立填完 `out.setup[0..29]`，行营填 0。所有国家同时布阵，不能看到任何人的方案。开局后可见全部己方及盟友棋种。敌方只显示位置、国别和已公开的军旗，其他棋种为 -1。不得通过场外消息、预设暗号或其他额外渠道交流。
- `obs.phase == TURN` 时，从 `obs.moves[0..obs.nmove-1]` 选择合法着法，填写 `out.choice` 为**从 0 起的下标**。裁判已处理普通棋子的单轴直行和工兵的转弯寻路。观察到的事件在 `obs.events`，私有静态状态可以跨手保留。不要尝试读取隐藏棋种或裁判数据。
- 布阵和每次行棋各有 **100,000,000 Wasmtime Fuel**，不能跨手积累。每个实例的线性内存最多 **100 MB**，实际最多 1525 个 64 KiB 页。非法布阵、非法下标、超 Fuel、Trap 或非法模块使该国出局。

## 自测与交付

```bash
python3 run.py build bot.cpp
python3 run.py check build/bot.wasm
python3 run.py bench build/bot.wasm --vs both --games 2 --seed 200
python3 run.py bench build/bot.wasm --vs strong --single --games 2 --seed 300
python3 run.py play --mode inverse --teams build/bot.wasm strong --seed 104 -o build/replay.json
python3 run.py inspect build/replay.json --ply 18 > build/turn18.json
python3 run.py submit bot.cpp
```

`bench` 默认逐模式把你的程序用在己方所有国家，按局轮换阵营。`--single` 可测试与不同代码的队友合作。优先排除任何 faults，再平衡强弱陪练表现。代码慢时缩减测试局数，不要错过截止时间。

**最终交付当前目录的 `submission.zip`**，其中只能有 `bot.cpp`（或 `bot.c`）和 `bot.wasm`。使用主办方指定的收件路径。以主办方截止前收到的最后一个有效压缩包为准。最终回复给出路径、策略要点、实际测试局数与胜和负、最大实测 Fuel、已知不足。禁止编造测试结果。
