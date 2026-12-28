"""Adapted for this release candidate from the Knowledge V2 text and citation routines.

Only plain dict citations are supported here. The standalone date filter
uses inclusive start dates and exclusive end dates.
"""
from __future__ import annotations

import hashlib
import math
import re


_CJK = r"\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff"
_TOKEN_RE = re.compile(rf"[{_CJK}]+|[a-z0-9_]+")
_IS_CJK = re.compile(rf"^[{_CJK}]$")


EMBED_DIM = 256
EMBED_MODEL = "hash-bigram-v1"


def tokenize(text: str) -> list[str]:
    """英文/数字按词，中文按连续双字（单字保留），兼容中文短语检索。"""
    out: list[str] = []
    for m in _TOKEN_RE.finditer((text or "").lower()):
        tok = m.group(0)
        if _IS_CJK.match(tok[0]):
            if len(tok) == 1:
                out.append(tok)
            else:
                out.extend(tok[i : i + 2] for i in range(len(tok) - 1))
        else:
            out.append(tok)
    return out


def fts_document(text: str) -> str:
    return " ".join(tokenize(text))


def fts_query(query: str) -> str | None:
    toks = tokenize(query)
    if not toks:
        return None
    seen, uniq = set(), []
    for t in toks:
        if t not in seen:
            seen.add(t)
            uniq.append(t)
    return " AND ".join('"' + t.replace('"', '""') + '"' for t in uniq)


def fts_query_relaxed(query: str) -> str | None:
    """面向中文自然语言问句的宽松 OR 检索表达式（剔除常见疑问停用词，BM25 自然按命中词数排序）。"""

    toks = query_terms(query)
    if not toks:
        return None
    # 限制最多 24 个高价值词元，避免过长表达式
    uniq = toks[:24]
    return " OR ".join('"' + t.replace('"', '""') + '"' for t in uniq)


def embed(text: str, dim: int = EMBED_DIM) -> list[float]:
    """确定性哈希向量：双字/词特征 + 带符号哈希，L2 归一化。零外部模型依赖。"""
    vec = [0.0] * dim
    for tok in tokenize(text):
        h = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(h[:4], "big") % dim
        sign = 1.0 if h[4] & 1 else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0:
        return vec
    return [round(v / norm, 8) for v in vec]


_QUERY_STOPWORDS = frozenset({
    "什么", "怎么", "如何", "现在", "目前", "是不是", "有没有", "多少", "哪个", "哪些",
    "哪里", "在哪", "是否", "可以", "能不", "不能", "还能", "要过", "分别", "最近",
    "已经", "还是", "或者", "以及", "关于", "一下", "一个", "这个", "那个", "吗", "呢",
    "啊", "呀", "的", "了", "和", "与", "在", "是", "要", "能", "还", "才", "给", "把",
    "被", "有", "做", "走", "开", "过", "到", "里", "上", "下", "中", "前", "后", "内",
})


def query_terms(query: str) -> list[str]:
    """提取去停用词后的查询关键项（保留英文/数字词与中文有意义词元）。"""
    q = (query or "").strip()
    if not q:
        return []
    alnum = re.findall(r"[a-z0-9][a-z0-9._/-]*", q.lower())
    cjk_chunks = re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]+", q)
    terms: list[str] = []
    seen: set[str] = set()
    for t in alnum:
        if t not in _QUERY_STOPWORDS and t not in seen:
            seen.add(t)
            terms.append(t)
    clean_cjk = re.sub(
        r"(?:是不是|有没有|能不能|是什么|怎么样|怎么|什么|如何|现在|目前|多少|哪个|哪些|哪里|在哪|是否|要过|分别|最近|吗|呢|啊|呀|的|了)",
        " ",
        " ".join(cjk_chunks),
    )
    for seg in clean_cjk.split():
        if not seg or seg in _QUERY_STOPWORDS:
            continue
        if len(seg) <= 2:
            if seg not in seen:
                seen.add(seg)
                terms.append(seg)
        else:
            for i in range(len(seg) - 1):
                bg = seg[i : i + 2]
                if bg not in _QUERY_STOPWORDS and bg not in seen:
                    seen.add(bg)
                    terms.append(bg)
    if not terms:
        for t in tokenize(q):
            if t not in seen:
                seen.add(t)
                terms.append(t)
    return terms


_HEX64 = re.compile(r"^[0-9a-f]{64}$")


class AnchorError(ValueError):
    """锚点字段非法。"""


def sha256_hex(data: bytes | str) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return "sha256:" + hashlib.sha256(data).hexdigest()


def normalize_source_hash(value: str | None) -> str | None:
    if value is None or value == "":
        return None
    v = str(value).strip().lower()
    if v.startswith("sha256:"):
        v = v[7:]
    if not _HEX64.fullmatch(v):
        raise AnchorError(f"source_hash 非法: {value!r}")
    return "sha256:" + v


def verify_source_hash(anchor: dict, current_hash: str | None) -> bool:
    """锚点记录的 source_hash 与当前源版本一致才返回 True；任一侧缺失视为无法确认（False）。"""
    a = dict(anchor)
    try:
        left = normalize_source_hash(a.get("source_hash"))
        right = normalize_source_hash(current_hash)
    except AnchorError:
        return False
    return bool(left and right and left == right)



_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")


def heading_paths(lines: list[str]) -> list[list[str]]:
    """返回每一行（1-based 对应下标 0）所处的标题路径；YAML front matter 不计入标题。"""
    paths: list[list[str]] = []
    stack: list[tuple[int, str]] = []
    in_fm = bool(lines) and lines[0].strip() == "---"
    for i, ln in enumerate(lines):
        if in_fm:
            paths.append([])
            if i > 0 and ln.strip() == "---":
                in_fm = False
            continue
        m = _HEADING.match(ln)
        if m:
            level = len(m.group(1))
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, m.group(2).strip()))
        paths.append([t for _, t in stack])
    return paths


def effective(meta: dict | None, as_of: str | None) -> bool:
    if not as_of or meta is None:
        return True
    vf, vt = meta.get("valid_from"), meta.get("valid_to")
    if vf and as_of < vf:
        return False
    if vt and as_of >= vt:  # 生效区间 [valid_from, valid_to)
        return False
    return True
