from spg.core.renderable import Renderable
from spg.chatbot import ChatBot, GoogleProvider, OllamaProvider, OpenRouterProvider
from spg.context import ctx


def exists(widget: str | Renderable):
    if isinstance(widget, Renderable):
        widget_uid = widget.uid
    elif isinstance(widget, str):
        widget_uid = widget
    try: 
        ctx.app.get(widget_uid)
        return True
    
    except KeyError:
        return False

def drawn(widget: str | Renderable) -> bool:
    if not exists(widget):
        return False
    target_widget = widget if isinstance(widget, Renderable) else ctx.app.get(widget)
    return target_widget in ctx.app.widgets

import os
from pathlib import Path

def build_chain_from_file(path: str = ".API.txt", system_prompt: str = "") -> ChatBot:
    """Reads .API.txt and builds a ChatBot with Gemini -> Ollama fallback."""
    cfg = {
        "gemini_key": os.environ.get("GEMINI_API_KEY", ""),
        "gemini_model": "gemini-3.5-flash",
        "ollama_host": "http://localhost:11434",
        "ollama_model": "llama3.2-vision",
        "openrouter_key": os.environ.get("OPENROUTER_API_KEY", ""),
        "openrouter_model": "deepseek/deepseek-chat:free"
    }

    p = Path(path)
    if p.exists():
        raw = p.read_text(encoding="utf-8").strip()
        if "=" in raw:
            for line in raw.splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k, v = k.strip(), v.strip().strip('"').strip("'")
                if k == "GEMINI_API_KEY": cfg["gemini_key"] = v
                elif k == "GEMINI_MODEL": cfg["gemini_model"] = v
                elif k == "OLLAMA_HOST": cfg["ollama_host"] = v
                elif k == "OLLAMA_MODEL": cfg["ollama_model"] = v
                elif k == "OPENROUTER_API_KEY": cfg["openrouter_key"] = v
                elif k == "OPENROUTER_MODEL": cfg["openrouter_model"] = v
        elif raw:
            # Bare key = Gemini
            cfg["gemini_key"] = raw

    providers = []
    
    if cfg["gemini_key"]:
        providers.append(GoogleProvider(cfg["gemini_model"], cfg["gemini_key"]))
        
    if cfg["openrouter_key"]:
        providers.append(OpenRouterProvider(cfg["openrouter_model"], cfg["openrouter_key"]))
        
    # Always add Ollama as a local fallback
    providers.append(OllamaProvider(
        model=cfg["ollama_model"],
        base_url=cfg["ollama_host"],
    ))

    return ChatBot(providers, system_prompt)

def run(SPG_app):
    app = SPG_app()
    app.run()