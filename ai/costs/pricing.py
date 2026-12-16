# common_lib/ai/costs/pricing.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional


MILLION = 1_000_000


@dataclass(frozen=True)
class ChatPricePer1M:
    """Chat の単価（USD / 1M tokens）"""
    in_usd: float
    out_usd: float


@dataclass(frozen=True)
class AudioPricePerMin:
    """音声の単価（USD / 分）"""
    usd_per_min: float


# ============================================================
# 価格テーブル（ここが正本）
# - いまは旧 common_lib/openai/costs.py の値を移植
# - 将来 update するのはここだけ
# ============================================================

CHAT_PRICES_USD_PER_1M: Dict[str, ChatPricePer1M] = {
    "gpt-6.1-terra": ChatPricePer1M(in_usd=1.00, out_usd=5.00),
    "gpt-5": ChatPricePer1M(in_usd=1.25, out_usd=10.00),
    "gpt-5-mini": ChatPricePer1M(in_usd=0.25, out_usd=2.00),
    "gpt-5-nano": ChatPricePer1M(in_usd=0.05, out_usd=0.40),
    # OpenAI Standard、キャッシュ差額を除くテキスト入出力の概算用。
    "gpt-6.1-sol": ChatPricePer1M(in_usd=2.00, out_usd=10.00),
    "gpt-6.2-sol": ChatPricePer1M(in_usd=2.00, out_usd=10.00),

    # GPT-5.4
    "gpt-5.4-mini": ChatPricePer1M(
        in_usd=0.75,
        out_usd=4.50,
    ),

    # Azure OpenAI
    # - 現時点では OpenAI / gpt-5-mini と同額に設定
    # - Azure 側の正式単価を確認したらここだけ変更する
    "azure:gpt-5-mini": ChatPricePer1M(in_usd=0.25, out_usd=2.00),
       
    "gpt-4o": ChatPricePer1M(in_usd=2.50, out_usd=10.00),
    "gpt-4o-mini": ChatPricePer1M(in_usd=0.15, out_usd=0.60),

    # OpenAI Transcribe diarize（USD / 1M tokens）
    "gpt-4o-transcribe-diarize": ChatPricePer1M(
        in_usd=2.50,
        out_usd=10.00,
    ),

    # 参考（必要なら）
    "gpt-4.1": ChatPricePer1M(in_usd=2.00, out_usd=8.00),
    "gpt-4.1-mini": ChatPricePer1M(in_usd=0.40, out_usd=1.60),
    "gpt-3.5-turbo": ChatPricePer1M(in_usd=0.50, out_usd=1.50),
    # gemini
    "gemini-2.0-flash": ChatPricePer1M(in_usd=0.10, out_usd=0.40),
    "gemini-3.5-flash": ChatPricePer1M(
        in_usd=1.50,
        out_usd=9.00,
    ),
    # Gemini 3.6 Flash：標準料金（2026年12月31日まで）
    "gemini-3.6-flash": ChatPricePer1M(
        in_usd=0.75,
        out_usd=3.75,
    ),

    # Gemini 3.5 Transcribe（USD / 1M tokens）
    "gemini-3.5-transcribe": ChatPricePer1M(
        in_usd=2.00,
        out_usd=12.00,
    ),

}

@dataclass(frozen=True)
class LongContextPrice:
    above_input_tokens: int
    price: ChatPricePer1M


# 1リクエストの全入力が境界を超えたとき、入出力の全量に適用。
# https://developers.openai.com/api/docs/models/gpt-6.1-sol
# https://developers.openai.com/api/docs/models/gpt-6.2-sol
_SOL_LONG_CONTEXT = LongContextPrice(272_000, ChatPricePer1M(in_usd=4.00, out_usd=15.00))
LONG_CONTEXT_CHAT_PRICES = {
    "gpt-6.1-terra": LongContextPrice(272_000, ChatPricePer1M(in_usd=2.00, out_usd=7.50)),
    "gpt-6.1-sol": _SOL_LONG_CONTEXT,
    "gpt-6.2-sol": _SOL_LONG_CONTEXT,
}

EMBEDDING_PRICES_USD_PER_1M: Dict[str, float] = {
    "text-embedding-3-small": 0.02,
    "text-embedding-3-large": 0.13,
    "text-embedding-ada-002": 0.10,
}

AUDIO_PRICES_USD_PER_MIN: Dict[str, AudioPricePerMin] = {
    "whisper-1": AudioPricePerMin(usd_per_min=0.006),

    # OpenAI Transcribe models（Whisper互換・分単価）
    "gpt-4o-mini-transcribe": AudioPricePerMin(usd_per_min=0.006),
    "gpt-4o-transcribe": AudioPricePerMin(usd_per_min=0.006),

    # Gemini Transcribe models（暫定：分単価換算）
    #"gemini-3.5-flash": AudioPricePerMin(usd_per_min=0.000000),
}


# ============================================================
# 取得ユーティリティ
# ============================================================

def get_chat_price(model: str, *, input_tokens: Optional[int] = None) -> Optional[ChatPricePer1M]:
    tier = LONG_CONTEXT_CHAT_PRICES.get(model)
    if tier is not None and input_tokens is not None and input_tokens > tier.above_input_tokens:
        return tier.price
    return CHAT_PRICES_USD_PER_1M.get(model)


def get_embedding_price(model: str) -> Optional[float]:
    return EMBEDDING_PRICES_USD_PER_1M.get(model)


def get_audio_price(model: str) -> Optional[AudioPricePerMin]:
    return AUDIO_PRICES_USD_PER_MIN.get(model)


def price_per_1k_from_per_1m(price_per_1m: float) -> float:
    """USD/1M → USD/1K"""
    return float(price_per_1m) / 1000.0
