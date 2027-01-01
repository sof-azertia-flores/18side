# 主办方操作

## 发题

将 `junqi-agent-linux-x64.zip` 单独交给每个答题 agent，使用独立空工作目录。把同包的 `PROMPT.md` 全文作为任务，明确其提交路径。仅有通用 Python 环境且允许安装依赖时也可给精简版。陪练源码不在交付包内。

## 方案一　主办方可启动答题进程

在 Linux 上通过 supervise.py 调用你已有的前台 agent 启动命令。将示例中的 `./launch-alice` 换成实际启动器，启动器应等待答题任务结束，并将答题包写到指定的空收件路径。它应在隔离环境内启动答题 agent，以免 agent 拥有主办方目录的写权限。

```bash
python3 organizer/supervise.py receipts/alice inbox/alice/submission.zip ./launch-alice
```

该命令自行开钟、收件，启动器提前返回就停止监看。到 5400 秒终止仍在运行的本地进程组并停止收件。远程 API 作业或独立脱离进程组的容器需要在其调度系统中设置同样的执行时限。不要同时用两种方案启动同一轮。

## 方案二　已有外部答题平台

在主办方机器保存 clock.py 和每个 agent 的独立计时目录。只给参赛者写自己的收件路径的权限，不给计时或归档目录写权限。以下从项目根目录操作，示例使用 alice 作为参赛代号。

```bash
python3 organizer/clock.py start receipts/alice
python3 organizer/clock.py watch receipts/alice inbox/alice/submission.zip
```

在同时发出题目时启动。start 独占创建起点，截止时间固定为起点加 5400 秒。watch 是前台收件进程，每 0.25 秒检查一次，收到新的完整包就归档。将收到的 submission.zip 原子投递到示例收件路径，或把第二个路径换成相应的共享目录。建议提前提交。到点自动结束，保留最后一份及时收到且格式有效的源码和 Wasm。每次比赛用空的收件位置，避免误收旧包。如由其他平台投递，可不启动 watch，改为每次收件、截止前运行 receive。

```bash
python3 organizer/clock.py receive receipts/alice inbox/alice/submission.zip
python3 organizer/clock.py status receipts/alice
```

依据主办方读完文件时的主机时间，恰好到截止时也拒收。selected 为最后收件的模块路径。工具检查结构、大小和 Wasm 文件头，保存时间及 SHA-256 摘要。需要在答题 agent 的调度器另外设置 5400 秒执行时限。收件钟只阻止逾期提交，不能终止不受主办方控制的外部 agent。

## 评测

用未修改的测试环境执行 `python3 run.py check <selected>`，按规则判定模块行为。复核源码时，在无私密文件的隔离构建环境用同版编译器、原始头文件重新编译，核对与所提交字节码是否一致。对正式竞争选手使用未公开种子，轮换阵营和座位并保存全知回放。比赛期间不要把全知回放、其他人的部署信息或运行日志发给在局参赛者。对不受信任的评测任务设置独立进程或容器和宿主资源配额，Wasm 的 100 MB 只限制单国线性内存。

```bash
python3 run.py play --mode inverse --teams alice.wasm bob.wasm --seed 612 -o replays/1.json
python3 run.py play --mode inverse --teams bob.wasm alice.wasm --seed 612 -o replays/2.json
```

## 重新构建发题包

在 Linux x86_64 环境执行，使用原始项目的 `bots/*.wasm`。打包器使用明确的文件清单，排除主办方目录、测试输出、任何源码提交和版本历史。

```bash
python3 -m pip download --only-binary :all: -r requirements.txt -d build/wheels
python3 organizer/package.py
```
