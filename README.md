# commit-msg-lint

轻量 Python CLI：按团队写死的 Conventional Commits 子集校验提交信息。

## 规范

```text
<type>(optional-scope): <subject>
```

- **type**（仅这些，小写）：`feat`、`fix`、`docs`、`chore`、`refactor`、`test`
- **scope**：可选；若出现须匹配 `[a-z0-9-]+`
- **subject**：必填；首字母（拉丁字母时）小写；结尾不加句号 `.`
- 只检查第一行（header）；不强制 body / BREAKING CHANGE / ticket
- 规则内置，无外部配置文件

## 运行

需要 Python 3.8+（仅标准库）。

```bash
# 模块入口（无需安装；本仓库示例统一用 python3，亦可用 python）
cd my-snake
python3 -m commit_msg_lint "feat: add commit message linter"

# 或安装 console script
pip install -e .
commit-msg-lint "feat: add commit message linter"
```

也可用仓库根目录的 `python3 main.py ...`（转发到同一 CLI）。

## 用法

### 单条

```bash
python3 -m commit_msg_lint "feat: add commit message linter"
python3 -m commit_msg_lint "Add new feature"          # 不合规 → 退出 1
echo "fix(api): handle empty payload" | python3 -m commit_msg_lint -
```

### 批量（文件 / 多行 stdin，一行一条；空行跳过）

```bash
python3 -m commit_msg_lint -f messages.txt
python3 -m commit_msg_lint messages.txt               # 已存在的路径按文件批量
printf 'feat: ok\n\nfix: also ok\n' | python3 -m commit_msg_lint -
```

## 退出码

| 码 | 含义 |
|----|------|
| `0` | 全部合规（成功时默认无 stdout） |
| `1` | 存在不合规，或用法 / IO 错误 |

不合规时向 **stderr** 输出原因与改写建议；批量模式带行号。

## 测试

```bash
python3 -m unittest discover -s tests -v
```
