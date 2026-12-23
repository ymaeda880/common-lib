"""AIに渡す資料のコピーだけを、登録済みの表記で補正する。"""
import hashlib
import json
from pathlib import Path
import re

PATH = Path(__file__).with_suffix(".json")


def validate(rows):
    if not isinstance(rows, list):
        raise ValueError("辞書の形式が不正です。")
    seen = set()
    for row in rows:
        if (not isinstance(row, dict) or type(row.get("enabled")) is not bool
                or not all(isinstance(row.get(k), str) for k in ("wrong", "correct", "category", "note"))):
            raise ValueError("辞書の項目を確認してください。")
        wrong, correct = row["wrong"], row["correct"]
        if not wrong.strip() or not correct.strip() or wrong == correct:
            raise ValueError("誤読表記と正しい表記に異なる文字列を入力してください。")
        if wrong in seen:
            raise ValueError(f"「{wrong}」はすでに登録されています。")
        seen.add(wrong)
    if any(row["correct"] in seen for row in rows):
        raise ValueError("正しい表記を別の誤読表記として登録することはできません。")


class Dictionary:
    def __init__(self, raw):
        self.rows = json.loads(raw)
        validate(self.rows)
        self.version = hashlib.sha256(raw).hexdigest()
        self.mapping = {r["wrong"]: r["correct"] for r in self.rows if r["enabled"]}
        # 同じ位置では長い語を優先し、置換後の文字列には再適用しない。
        words = sorted(self.mapping, key=len, reverse=True)
        # OCRの字間空白・行折り返しを語の内部だけで許容する。空行は越えない。
        gap = r"[^\S\r\n]*(?:(?:\r\n?|\n)[^\S\r\n]*)?"
        patterns = []
        self.replacements = {}
        for i, word in enumerate(words):
            name = f"term{i}"
            # 空白を含めて登録した名称は、その区切りをそのまま尊重する。
            pattern = (re.escape(word) if re.search(r"\s", word)
                       else gap.join(map(re.escape, word)))
            patterns.append(f"(?P<{name}>{pattern})")
            self.replacements[name] = self.mapping[word]
        self.pattern = re.compile("|".join(patterns)) if words else None

    def correct(self, text):
        if not self.pattern:
            return text
        return self.pattern.sub(lambda m: self.replacements[m.lastgroup], text)


def load_dictionary():
    return Dictionary(PATH.read_bytes())
