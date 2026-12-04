"""把老师给的文档解析成题目草稿。

支持 .docx / .md / .txt。.docx 用标准库 zipfile 直接读 word/document.xml，
不引入额外的重依赖。

约定的文档格式（越简单越不容易解析错）：

    # 两数之和
    输入两个整数 a 和 b，输出它们的和。
    样例：1 2 => 3
    样例：10 20 => 30
    难度：1
    标签：入门, 数学

    # 数组求和
    第一行输入 n，第二行输入 n 个整数，输出它们的和。
    样例：3 / 1 2 3 => 6

规则：
  · 每道题以 `# 标题`（或 `题目：标题`）开头；
  · `样例：<输入> => <输出>` 中 `=>`（或 `->`）左边是输入、右边是输出，
    输入里的 `/` 会换成换行，方便写「3 / 1 2 3」这种多行输入；
  · `难度：1..4`、`标签：A,B` 可选；
  · 其余正文按原样当作题面。
解析不出来时会给出 warning，前端让老师手改，不静默丢内容。
"""

from __future__ import annotations

import base64
import html
import io
import re
import zipfile

from .schemas import ProblemDraft, SampleIn

MAX_CHARS = 200_000


def _docx_to_text(raw: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        xml = zf.read("word/document.xml").decode("utf-8", errors="replace")
    # 段落边界转成换行，<w:br/> 也当换行，再去掉所有标签
    text = xml.replace("</w:p>", "\n").replace("<w:br/>", "\n").replace("<w:br />", "\n")
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text)


def decode_upload(filename: str, content_b64: str) -> str:
    try:
        raw = base64.b64decode(content_b64, validate=False)
    except Exception:  # noqa: BLE001 - 用户传的文件，任何解码错误都按内容问题处理
        raise ValueError("文件内容不是合法的 base64") from None

    if len(raw) > 5 * 1024 * 1024:
        raise ValueError("文件超过 5MB")

    lower = (filename or "").lower()
    if lower.endswith(".docx"):
        try:
            text = _docx_to_text(raw)
        except Exception:  # noqa: BLE001
            raise ValueError("这个 .docx 打不开，确认是 Word 文档而不是改了后缀的别的文件") from None
    else:
        for enc in ("utf-8-sig", "utf-8", "gb18030"):
            try:
                text = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        else:
            raise ValueError("文本编码无法识别，请另存为 UTF-8 后重试")

    return text[:MAX_CHARS]


SPLIT_INPUT = re.compile(r"\s/\s")
ARROW = re.compile(r"\s*(?:=>|->|→)\s*")


def _parse_sample_line(line: str):
    body = line.split("：", 1)[1] if "样例：" in line else line.split(":", 1)[1]
    parts = ARROW.split(body, maxsplit=1)
    if len(parts) != 2:
        return None
    raw_in, out = parts
    stdin = SPLIT_INPUT.sub("\n", raw_in.strip())
    if stdin and not stdin.endswith("\n"):
        stdin += "\n"
    stdout = out.strip()
    if stdout and not stdout.endswith("\n"):
        stdout += "\n"
    return SampleIn(input=stdin, output=stdout)


def parse_drafts(text: str) -> tuple[list[ProblemDraft], list[str]]:
    drafts: list[ProblemDraft] = []
    warnings: list[str] = []

    blocks: list[tuple[str, list[str]]] = []
    current_title: str | None = None
    current_body: list[str] = []

    for raw_line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = raw_line.rstrip()
        stripped = line.strip()
        title = None
        if stripped.startswith("#"):
            title = stripped.lstrip("#").strip()
        elif stripped.startswith("题目：") or stripped.startswith("题目:"):
            title = stripped.split("：", 1)[-1].split(":", 1)[-1].strip()

        if title is not None:
            if current_title is not None:
                blocks.append((current_title, current_body))
            current_title = title or "未命名题目"
            current_body = []
        elif current_title is not None:
            current_body.append(line)

    if current_title is not None:
        blocks.append((current_title, current_body))

    if not blocks:
        # 没有标题行：整篇当成一道题，标题取第一行
        lines = [l for l in text.split("\n") if l.strip()]
        if not lines:
            return [], ["文档是空的，没有解析出任何内容"]
        blocks = [(lines[0].strip()[:60], lines[1:])]
        warnings.append("文档里没有找到「# 标题」行，已把第一行当作题目名，请核对。")

    for title, body in blocks:
        statement_lines: list[str] = []
        samples: list[SampleIn] = []
        difficulty = 1
        tags: list[str] = []

        for line in body:
            s = line.strip()
            if not s:
                statement_lines.append("")
                continue
            if s.startswith("样例：") or s.startswith("样例:"):
                sample = _parse_sample_line(s)
                if sample is None:
                    warnings.append(f"《{title}》：这行样例缺少「=>」，已忽略 → {s[:40]}")
                else:
                    samples.append(sample)
                continue
            if s.startswith("难度：") or s.startswith("难度:"):
                try:
                    difficulty = max(1, min(4, int(s.split("：", 1)[-1].split(":", 1)[-1].strip())))
                except ValueError:
                    warnings.append(f"《{title}》：难度写成了「{s}」，按默认 1 处理")
                continue
            if s.startswith("标签：") or s.startswith("标签:"):
                raw_tags = s.split("：", 1)[-1].split(":", 1)[-1]
                tags = [t.strip() for t in re.split(r"[,，\s]+", raw_tags) if t.strip()][:10]
                continue
            statement_lines.append(s)

        statement = "\n".join(statement_lines).strip()
        if not statement:
            statement = title
            warnings.append(f"《{title}》：没有题面正文，已用标题代替，请补全")
        if not samples:
            samples = [SampleIn(input="\n", output="\n")]
            warnings.append(f"《{title}》：没有解析到样例，已放一组空样例，请补全")

        drafts.append(
            ProblemDraft(
                title=title,
                statement=statement,
                samples=samples,
                difficulty=difficulty,
                tags=tags,
            )
        )

    return drafts, warnings
