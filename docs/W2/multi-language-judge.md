# 多语言判题与代码提示

日期：2026-12-17

## 语言契约

`POST /api/submissions` 与教师题解接口支持：

| 规范值 | 前端显示 | 判题镜像内编译/运行 |
| --- | --- | --- |
| `python` | Python | Python 3.12（`-I -B -u`） |
| `c` | C | `gcc -O2 -std=gnu17` |
| `cpp` | C++ | `g++ -O2 -std=gnu++17` |
| `java` | Java | `javac`/`java`（OpenJDK 17，`-Xmx` 受题目内存约束） |

兼容别名：`python3`/`py` → `python`；`gcc` → `c`；`C++`/`cxx`/`g++` → `cpp`。未知语言返回 400。

## Worker 隔离

- 多语言判题镜像由 `judge-worker/judge-image/Dockerfile` 构建为 `oj-judge-runtime:1.0`。
- 每个测试点独立容器：`network_mode=none`、只读根文件系统、非 root `65534:65534`、`cap_drop=ALL`、`no-new-privileges`、1 CPU、32 进程、输出 64KiB。
- `/work` 匿名 volume 只读源码；`/run/judge` 为可执行 tmpfs，用于编译产物；`/tmp` 为 noexec tmpfs。
- Python/C/C++ 用 `RLIMIT_AS` 限制内存；Java 使用 `-Xmx`、`MaxMetaspaceSize`、`MaxDirectMemorySize` 并检测 `OutOfMemoryError`/容器 OOM。
- 编译超时 20 秒；学生程序墙钟超时由 sandbox 计时并杀死进程组；编译时间不计入学生 `timeUsedMs`。
- Java 自动识别 `public class <Name>` 并保存为 `<Name>.java`；默认主类名为 `Main`。

## 前端代码提示

- `frontend/shared/code.js`：四语言语法高亮、语言元数据、代码片段 `CODE_HINTS`。
- 学生端题目页：语言下拉（Python/C/C++/Java）、草稿同时保存代码与语言；编辑时输入字母自动弹出补全提示，`Ctrl+Space` / `Alt+H` 可手动触发补全；桌面 Monaco 注册四语言补全提供器与 Monarch 高亮，窄屏/降级文本框提供同样自动补全弹层。
- 教师端题解编辑：编程语言改为规范语言下拉；学生端、教师端、管理端代码查看器均按语言高亮并显示语言标签。
