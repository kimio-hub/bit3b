# bit3b

`bit3b` 是面向北京理工大学场景的只读校园 CLI，也是 AutoBit 的底层适配器。

当前目录是一个独立 Python 项目。建议在本目录下运行命令：

```bash
cd bit3b
python bit3b.py doctor --json
```

完整命令参考见 [docs/commands.md](docs/commands.md)。

## 项目定位

v0.1 明确不做作业提交。当前只覆盖适合自动化调用的读取、发现和下载能力：

- 会话状态和本地配置检查
- Lexue 乐学课程、公告、作业、资料发现
- Lexue 资料、文件夹、作业附件下载
- BITshare 公开课程资源和往年题搜索、下载
- BIT101/WebVPN 部分只保留已验证的成绩、日历/订阅信息等只读能力
- 面向 agent/AutoBit 的结构化 JSON 输出

## 开发安装

```bash
python -m pip install -e ".[dev]"
```

## 常用命令

```bash
bit3b doctor
bit3b config show --json
bit3b auth status --json
bit3b auth login-lexue --username STUDENT_ID
bit3b auth login-lexue --username STUDENT_ID --remember-password
bit3b auth refresh-lexue
bit3b auth login-bit101 --username STUDENT_ID
bit3b auth login-bit101 --username STUDENT_ID --remember-password
bit3b auth refresh-bit101
bit3b credentials setup-lexue --username STUDENT_ID
bit3b credentials setup-bit101 --username STUDENT_ID
bit3b credentials status --json
bit3b auth setup-bit101 --fake-cookie "..."
bit3b auth import-header webvpn-cookie "..."
bit3b auth import-cookie SESSION "..."
bit3b schedule --term 2025-2026-1 --json
bit3b calendar --json
bit3b grades --term 2025-2026-1 --json
bit3b grades-summary --json
bit3b exams --term 2025-2026-1 --json
bit3b courses --term 2025-2026-1 --json
bit3b lexue courses --json
bit3b lexue notices --course COURSE_ID --json
bit3b lexue assignments --course COURSE_ID --json
bit3b lexue files --course COURSE_ID --json
bit3b lexue inspect --course COURSE_ID --json
bit3b lexue download-course --course COURSE_ID --out downloads/lexue --dry-run --json
bit3b lexue download-assignment --course COURSE_ID --url ASSIGNMENT_URL --out downloads/assignments --dry-run --json
bit3b sync --out snapshots/lexue-workspace --json
bit3b papers probe --json
bit3b papers search --course "矩阵分析" --json
bit3b papers download --course "矩阵分析" --out downloads/papers --dry-run --json
bit3b probe all --json
bit3b snapshot get --url "https://lexue.bit.edu.cn/my/" --out snapshots/lexue-my.html --json
```

## 安全边界

`bit3b` v0.1 没有 submit 命令，也没有上传/提交作业的路径。所有作业相关能力都只用于发现、查看和附件下载。

未来如果要加入提交能力，必须作为单独、显式确认的工作流实现，不能混入当前只读命令。

## 当前适配范围

当前只读实现会尽量复用学校现有入口：

- Lexue 乐学：推荐使用直接登录，支持课程、公告、作业、资料和下载。
- BITshare：免登录，但通常需要校园网环境；用于搜索和下载公开课程资源、往年题。
- BIT101/WebVPN：BIT101 课程目录可用账号密码换取 `fake-cookie`；成绩等接口已做只读适配，WebVPN 自动登录后续再深挖。

## Lexue 登录

推荐使用直接登录：

```bash
bit3b auth login-lexue --username STUDENT_ID
```

密码会通过隐藏输入读取，不会保存明文。登录成功后只保存会话 cookie。

如果希望后续自动刷新 Lexue 会话，可以选择把密码保存到系统 keyring：

```bash
bit3b auth login-lexue --username STUDENT_ID --remember-password
bit3b auth refresh-lexue --json
```

也可以单独配置学号和 keyring 密码，不立即发起登录：

```bash
bit3b credentials setup-lexue --username STUDENT_ID
bit3b auth refresh-lexue --json
```

`setup-lexue` 只会把用户名元数据写入 `credentials.json`；密码进入操作系统 keyring，不会进入项目文件。

## BIT101 登录

BIT101 的课程目录接口需要 `fake-cookie`。推荐直接用学号和密码登录，bit3b 会自动向 BIT101 换取并保存 `fake-cookie`：

```bash
bit3b auth login-bit101 --username STUDENT_ID --json
bit3b courses --json
```

密码会通过隐藏输入读取，默认不保存。需要后续自动刷新时，可以选择写入系统 keyring：

```bash
bit3b auth login-bit101 --username STUDENT_ID --remember-password --json
bit3b auth refresh-bit101 --json
```

也可以只配置学号和 keyring 密码，不立即登录：

```bash
bit3b credentials setup-bit101 --username STUDENT_ID
bit3b auth refresh-bit101 --json
```

手动导入 `fake-cookie` 仍然保留为兜底：

```bash
bit3b auth setup-bit101 --fake-cookie "YOUR_BIT101_FAKE_COOKIE"
```

## WebVPN 兜底

成绩和日历/课表订阅信息目前仍依赖 WebVPN cookie：

```bash
bit3b auth import-header webvpn-cookie "YOUR_COOKIE_VALUE"
bit3b auth import-cookie SESSION "YOUR_COOKIE_VALUE"
```

这些值会保存在 bit3b 本地会话文件中，只作为 HTTP 请求头用于只读请求。`auth list` 只会显示已保存的 header/cookie 名称，不会打印具体值。

## BITshare 往年题

BITshare 公开资源可免登录搜索：

```bash
bit3b papers probe --json
bit3b papers search --course "矩阵分析" --json
bit3b papers search --course "矩阵分析" --keyword "期末" --json
bit3b papers download --course "矩阵分析" --out downloads/papers --dry-run --json
```

`papers` 命令默认每次请求间隔 1 秒，避免对站点造成压力。如果当前网络无法访问 BITshare，bit3b 会返回 `CAMPUS_NETWORK_REQUIRED`，错误信息为 `请在校园网环境下访问网站`。

默认情况下，`papers search` 和 `papers download` 会把 `往年题` 追加到课程名后面，减少普通课件的噪声。可以用 `--keyword` 搜索其他资源标签。

## Lexue 快照

给 AutoBit 上层使用时，可以生成本地只读快照：

```bash
bit3b sync --out snapshots/lexue-workspace --json
```

该命令会写入：

- `manifest.json`
- `courses.json`
- 每门 Lexue 课程一个目录

作业条目会在 Lexue 页面提供信息时尽力包含 `due_at` 和 `status` 字段。

## 下载策略

Lexue 下载命令支持：

- `--dry-run`：只规划下载，不写文件。
- `--skip-existing`：默认行为，遇到已有文件直接跳过。
- `--overwrite`：显式覆盖已有文件。

建议第一次运行下载命令时先加 `--dry-run --json` 检查计划。

## 真实环境检查

配置有效 Lexue 会话或 WebVPN/BIT101 cookie 后，可以运行：

```bash
bit3b probe all --json
bit3b lexue courses --json
bit3b grades --json
bit3b sync --out snapshots/lexue-workspace --json
bit3b snapshot get --url "https://lexue.bit.edu.cn/my/" --out snapshots/lexue-my.html --json
```

`probe` 会报告状态码、最终 URL、内容类型、字节数、是否跳转、是否看起来像登录页。`snapshot get` 会把原始响应保存到本地，便于后续构造解析测试样例。

## 致谢与参考

- [BIT101](https://github.com/BIT101-dev/BIT101)：北理工课程评价、课程资料和校园信息项目。bit3b 的 BIT101 适配参考了其公开接口和认证行为。
- [BITshare](https://app.bitshare.com.cn)：北理工公开课程资源与往年题站点。bit3b 仅以免登录、限速、只读方式访问公开资源。
- [pku3b](https://github.com/sshwy/pku3b)：北京大学底层校园 CLI，作为 bit3b 的同类适配器设计参考。
- [AutoPku](https://github.com/ICUlizhi/AutoPku)：面向 agent 的校园自动化 skill 设计参考。AutoBit 后续上层结构会借鉴其 `skill.md` 和子技能拆分方式。
