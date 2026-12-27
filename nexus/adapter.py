"""Provider-neutral NEXUS/EMBER adapter; no implicit network calls."""
from dataclasses import dataclass
from typing import Callable
import os
@dataclass
class ResearchResult:
    text: str
    provider: str
    model: str
    warnings: list[str]
class NexusResearchAdapter:
    def __init__(self,provider_call: Callable[...,str] | None=None,provider="external",model="unspecified"):
        self.provider_call,self.provider,self.model=provider_call,provider,model
    def research(self,prompt: str) -> ResearchResult:
        if not prompt.strip(): raise ValueError("prompt must not be empty")
        if self.provider_call is None: return ResearchResult("",self.provider,self.model,["No provider configured; no external research was performed."])
        if not os.getenv("MODEL_API_KEY"): raise RuntimeError("MODEL_API_KEY is required for the configured provider")
        result=self.provider_call(prompt=prompt,api_key=os.environ["MODEL_API_KEY"])
        if not isinstance(result,str) or not result.strip(): raise RuntimeError("provider returned no usable text")
        return ResearchResult(result,self.provider,self.model,[])
