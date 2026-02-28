from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any, Iterable

from crewai import LLM


@dataclass(frozen=True)
class ProviderConfig:
    kind: str  # sambanova | groq | cloudflare | cerebras
    name: str
    priority: int
    index: int
    model: str
    api_key: str
    base_url: str | None = None
    provider: str | None = None  # passed to CrewAI BaseLLM (e.g. "openai")

    @property
    def provider_id(self) -> str:
        return f"{self.kind}:{self.index}"


class HydraRotator:
    """
    Backend-stable multi-provider HydraRotator with session blacklisting.
    
    V3.6 UPGRADE: "ANTI-503 SHIELD"
    - 503/unavailable/high demand -> wait 30s and retry without blacklist.
    - Only blacklists explicit 429/401/invalid key errors.
    """

    # Only hard-ban in explicit auth/quota failures.
    _BLACKLIST_MARKERS = (
        "401",
        "unauthorized",
        "invalid key",
        "invalid api key",
        "api key not valid",
        "429",
    )

    # Temporary overload: wait/retry, no blacklist.
    _SOFT_BACKOFF_MARKERS = (
        "503",
        "unavailable",
        "high demand",
        "service unavailable",
        "temporarily unavailable",
        "overloaded",
    )

    _SOFT_ROTATE_MARKERS = (
        "timeout",
        "connection error",
        "502",
        "504",
        "ratelimit",
        "rate limit",
        "too many requests",
    )

    def __init__(self) -> None:
        self.providers: list[ProviderConfig] = []
        self.current_index: int = 0
        self.blacklist: set[str] = set()
        self._rotation_log: list[str] = []

        self._load_providers()
        if not self.providers:
            raise RuntimeError(
                "No LLM providers configured. Add at least one provider key in your environment/.env."
            )

        self._ensure_current_is_usable()
        self._log(
            "HYDRA_READY " + ", ".join(f"[{i}] {p.name}" for i, p in enumerate(self.providers))
        )

    def _log(self, msg: str) -> None:
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        self._rotation_log.append(f"{ts} {msg}")
        self._rotation_log = self._rotation_log[-1200:]

    def rotation_log_tail(self, n: int = 30) -> str:
        return "\n".join(self._rotation_log[-max(1, int(n)) :])

    def _read_indexed_keys(self, prefix: str, max_n: int) -> list[str]:
        keys: list[str] = []

        direct = os.getenv(prefix)
        if isinstance(direct, str) and direct.strip():
            keys.append(direct.strip())

        for i in range(1, max_n + 1):
            v = os.getenv(f"{prefix}_{i}")
            if isinstance(v, str) and v.strip():
                keys.append(v.strip())

        seen: set[str] = set()
        deduped: list[str] = []
        for k in keys:
            if k in seen:
                continue
            seen.add(k)
            deduped.append(k)
        return deduped

    def _load_providers(self) -> None:
        self.providers = []

        # Priority 1 — SambaNova
        samba_keys = self._read_indexed_keys("SAMBANOVA_API_KEY", max_n=31)
        samba_model_raw = os.getenv("SAMBANOVA_MODEL", "Meta-Llama-3.3-70B-Instruct")
        samba_base_url = os.getenv("SAMBANOVA_BASE_URL", "https://api.sambanova.ai/v1")
        
        for idx, key in enumerate(samba_keys, start=1):
            clean_model = samba_model_raw.replace("sambanova/", "").replace("openai/", "")
            self.providers.append(
                ProviderConfig(
                    kind="sambanova",
                    name=f"SambaNova #{idx}",
                    priority=1,
                    index=idx,
                    model=clean_model,
                    api_key=key,
                    base_url=samba_base_url,
                    provider="openai"
                )
            )

        # Priority 2 — Groq
        groq_keys = self._read_indexed_keys("GROQ_API_KEY", max_n=7)
        groq_model = os.getenv("GROQ_MODEL", "groq/llama-3.3-70b-versatile")
        groq_base_url = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
        for idx, key in enumerate(groq_keys, start=1):
            self.providers.append(
                ProviderConfig(
                    kind="groq",
                    name=f"Groq #{idx}",
                    priority=2,
                    index=idx,
                    model=groq_model,
                    api_key=key,
                    base_url=groq_base_url,
                )
            )

        # Priority 3 — Cloudflare
        cloudflare_keys = self._read_indexed_keys("CLOUDFLARE_API_KEY", max_n=5)
        cloudflare_model = os.getenv("CLOUDFLARE_MODEL", "@cf/meta/llama-3.3-70b-instruct-fp8")
        cloudflare_base_url = os.getenv("CLOUDFLARE_BASE_URL")
        cloudflare_account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")
        if not cloudflare_base_url and cloudflare_account_id:
            cloudflare_base_url = (
                f"https://api.cloudflare.com/client/v4/accounts/{cloudflare_account_id}/ai/v1"
            )
        if cloudflare_base_url:
            for idx, key in enumerate(cloudflare_keys, start=1):
                self.providers.append(
                    ProviderConfig(
                        kind="cloudflare",
                        name=f"Cloudflare #{idx}",
                        priority=3,
                        index=idx,
                        model=cloudflare_model,
                        api_key=key,
                        base_url=cloudflare_base_url,
                        provider="openai",
                    )
                )

        # Priority 99 — Cerebras
        cerebras_keys = self._read_indexed_keys("CEREBRAS_API_KEY", max_n=5)
        cerebras_model = os.getenv("CEREBRAS_MODEL", "llama-3.1-70b")
        cerebras_base_url = os.getenv("CEREBRAS_BASE_URL", "https://api.cerebras.ai/v1")
        for idx, key in enumerate(cerebras_keys, start=1):
            self.providers.append(
                ProviderConfig(
                    kind="cerebras",
                    name=f"Cerebras #{idx}",
                    priority=99,
                    index=idx,
                    model=cerebras_model,
                    api_key=key,
                    base_url=cerebras_base_url,
                    provider="openai",
                )
            )

        # Sort: Priority -> Index -> Kind
        self.providers.sort(key=lambda p: (p.priority, p.index, p.kind))

        preferred = os.getenv("HYDRA_PREFERRED_PROVIDER")
        if preferred and self.providers:
            preferred = preferred.strip().lower()
            for i, p in enumerate(self.providers):
                if p.kind.lower() == preferred:
                    self.current_index = i
                    self._log(f"PREFERRED_KIND {p.name}")
                    break

    def _is_blacklisted(self, cfg: ProviderConfig) -> bool:
        return cfg.provider_id in self.blacklist

    def _next_usable_index(self, start: int | None = None) -> int | None:
        if not self.providers:
            return None

        n = len(self.providers)
        idx = self.current_index if start is None else start % n
        
        # Try finding a non-blacklisted provider
        for step in range(n):
            cand = (idx + step) % n
            if not self._is_blacklisted(self.providers[cand]):
                return cand
        
        # LAST RESORT: If ALL are blacklisted, clear blacklist for Soft Errors?
        # For now, we return None and let it crash to force attention,
        # but with the new smart logic, this should happen much less.
        return None

    def _ensure_current_is_usable(self) -> None:
        if not self.providers:
            raise RuntimeError("No providers loaded.")

        current = self.providers[self.current_index]
        if not self._is_blacklisted(current):
            return

        nxt = self._next_usable_index(start=self.current_index + 1)
        if nxt is None:
            raise RuntimeError("All providers are blacklisted for this session.")
        self.current_index = nxt

    def rotate(self, reason: str | None = None) -> ProviderConfig:
        if not self.providers:
            raise RuntimeError("No providers loaded; cannot rotate.")

        nxt = self._next_usable_index(start=self.current_index + 1)
        if nxt is None:
            raise RuntimeError("All providers are blacklisted for this session.")

        self.current_index = nxt
        cfg = self.providers[self.current_index]
        self._log(f"ROTATE -> {cfg.name}" + (f" reason={reason}" if reason else ""))
        return cfg

    def blacklist_current_key(self, reason: str | None = None) -> ProviderConfig:
        """
        Blacklist the current provider key for this session and rotate.
        
        🛡️ SMART SHIELD: 
        If the reason is 'rate_limit', we DO NOT blacklist. We only ROTATE.
        This prevents burning through 20 keys just because of a temporary 429 error.
        """
        if not self.providers:
            raise RuntimeError("No providers loaded; cannot blacklist.")

        # Proteção: Se for apenas Rate Limit, não mata a chave.
        reason_low = str(reason or "").lower()
        if reason in ("rate_limit", "soft_error") or any(
            marker in reason_low for marker in self._SOFT_BACKOFF_MARKERS
        ):
            current = self.providers[self.current_index]
            self._log(
                f"PROTECTED {current.name} from blacklist (reason={reason_low or 'soft'}). "
                "Applying 30s backoff."
            )
            time.sleep(30)
            return current

        if not any(marker in reason_low for marker in self._BLACKLIST_MARKERS):
            self._log(
                f"PROTECTED {self.providers[self.current_index].name} from blacklist "
                f"(reason={reason_low or 'unspecified'}). Rotating without ban."
            )
            return self.rotate(reason=reason or "safe_rotate")

        current = self.providers[self.current_index]
        self.blacklist.add(current.provider_id)
        self._log(f"BLACKLIST_CURRENT {current.name}" + (f" reason={reason}" if reason else ""))
        return self.rotate(reason=reason or "blacklist_current_key")

    def track_provider_error(self, error_msg: str) -> dict[str, Any]:
        """
        Analyze error message and decide action.
        """
        msg = str(error_msg or "")
        low = msg.lower()

        if not self.providers:
            return {"action": "none", "provider": None}

        current = self.providers[self.current_index]

        # 1. HARD FAILURES -> BLACKLIST (429/401/invalid key)
        if any(m in low for m in self._BLACKLIST_MARKERS):
            self.blacklist.add(current.provider_id)
            self._log(f"BLACKLIST {current.name} hard_error={msg[:240]}")
            try:
                self.rotate(reason="blacklisted")
            except Exception:
                pass
            return {"action": "blacklist", "provider": current.name}

        # 2. 503/unavailable/high demand -> wait and retry same key
        if any(m in low for m in self._SOFT_BACKOFF_MARKERS):
            self._log(f"BACKOFF_30S {current.name} soft_overload={msg[:240]}")
            time.sleep(30)
            return {"action": "retry_same_key", "provider": current.name}

        # 3. Other transient errors -> rotate (NO BLACKLIST)
        if any(m in low for m in self._SOFT_ROTATE_MARKERS):
            self._log(f"SOFT_ROTATE {current.name} error={msg[:240]}")
            try:
                self.rotate(reason="soft_error")
            except Exception:
                pass
            return {"action": "rotate", "provider": current.name}

        return {"action": "none", "provider": current.name}

    def get_llm(self, *args: Any, **kwargs: Any) -> LLM:
        if not self.providers:
            raise RuntimeError("No providers loaded; cannot create LLM.")

        self._ensure_current_is_usable()
        cfg = self.providers[self.current_index]
        self._log(f"GET_LLM -> {cfg.name} kind={cfg.kind} model={cfg.model}")

        llm_kwargs: dict[str, Any] = dict(kwargs)
        llm_kwargs.setdefault("api_key", cfg.api_key)
        
        if cfg.base_url:
            llm_kwargs.setdefault("base_url", cfg.base_url)
        
        model_string = cfg.model
        if cfg.provider == "openai" and not model_string.startswith("openai/"):
            model_string = f"openai/{model_string}"

        return LLM(model=model_string, **llm_kwargs)


hydra_rotator = HydraRotator()


def get_llm(*args: Any, **kwargs: Any) -> LLM:
    return hydra_rotator.get_llm(*args, **kwargs)
