"""Список провайдеров веб-страницы классификации знает про свой сервер (custom).

Без него страница при LLM_PROVIDER=custom оставляла поле провайдера пустым и
висела на «LLM: загрузка…», а выбор в списке уводил запрос мимо .env — так на
стенде запрос ушёл в несуществующую Ollama (ноябрь 2026).

Эндпоинт вызывается напрямую: startup сервиса грузит модель.
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import config
from api_server import llm_options

ROOT = Path(__file__).parent.parent


def _options(monkeypatch, provider, base_url, model):
    monkeypatch.setattr(config, "LLM_PROVIDER", provider)
    monkeypatch.setattr(config, "CUSTOM_LLM_BASE_URL", base_url)
    monkeypatch.setattr(config, "CUSTOM_LLM_MODEL", model)
    return asyncio.run(llm_options())


def _custom(data):
    return next((p for p in data["providers"] if p["id"] == "custom"), None)


def test_custom_is_listed_when_configured(monkeypatch):
    data = _options(monkeypatch, "custom", "http://llm.example:8000/v1", "openai/gpt-oss-20b")
    custom = _custom(data)
    assert custom is not None
    assert custom["default_model"] == "openai/gpt-oss-20b"
    assert custom["models"] == ["openai/gpt-oss-20b"]
    assert "custom" in custom["label"]
    assert data["current_provider"] == "custom"


def test_custom_is_listed_when_set_up_but_not_active(monkeypatch):
    """Сервер прописан, а активен другой провайдер — на странице его можно выбрать."""
    data = _options(monkeypatch, "ario", "http://llm.example:8000/v1", "openai/gpt-oss-20b")
    assert _custom(data) is not None


def test_custom_is_hidden_when_not_configured(monkeypatch):
    """Не настроен и не выбран — пункт в списке только увёл бы запрос в никуда."""
    data = _options(monkeypatch, "ario", "", "")
    assert _custom(data) is None


def test_current_provider_is_always_in_the_list(monkeypatch):
    """Даже если адрес пустой, выбранный в .env провайдер в списке есть."""
    data = _options(monkeypatch, "custom", "", "")
    assert _custom(data) is not None


def test_page_does_not_hang_on_loading():
    """Провайдера нет в списке — страница пишет, что берёт его из настроек сервиса."""
    source = (ROOT / "src" / "static" / "app.js").read_text(encoding="utf-8")
    assert "из настроек сервиса" in source
