"""Testes para os motores configuráveis de IA (agy, OpenRouter, Gemini, Ollama/OpenAI-compat, Claude)."""
import json
from types import SimpleNamespace

import pytest

from autoclips import analyze, checagens, config_yaml
from autoclips.app import app
from autoclips.config import CONFIG_PATH, ROOT


@pytest.fixture(autouse=True)
def _preservar_config_e_env():
    cfg_orig = CONFIG_PATH.read_bytes()
    env_arq = ROOT / ".env"
    env_orig = env_arq.read_bytes() if env_arq.exists() else None
    yield
    CONFIG_PATH.write_bytes(cfg_orig)
    if env_orig is None:
        env_arq.unlink(missing_ok=True)
    else:
        env_arq.write_bytes(env_orig)


def test_motor_ia_resolucao(monkeypatch):
    for var in ("ANTHROPIC_API_KEY", "OPENROUTER_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(analyze.shutil, "which", lambda n: "/usr/bin/agy" if n == "agy" else None)
    assert analyze.motor_ia({"motor_ia": "auto"}) == "agy"

    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-teste")
    assert analyze.motor_ia({"motor_ia": "auto"}) == "openrouter"
    assert analyze.motor_ia({"motor_ia": "gemini"}) == "gemini"


def test_via_agy_parseia_structured_output(monkeypatch):
    capturado = {}

    def fake_run(cmd, **_kw):
        capturado["cmd"] = cmd
        return SimpleNamespace(
            returncode=0,
            stderr="",
            stdout=json.dumps({"status": "SUCCESS", "structured_output": {"ok": True}}),
        )

    monkeypatch.setattr(analyze, "_achar_agy", lambda: "/usr/bin/agy")
    monkeypatch.setattr(analyze.subprocess, "run", fake_run)
    cfg = {"motor_ia": "agy", "modelo_ia": "gemini-4-hydrogen-high"}
    res = analyze._chamar("contexto", "pedido", cfg, system="SYS",
                          schema={"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]},
                          esforco="low")
    assert res == {"ok": True}
    assert "/usr/bin/agy" in capturado["cmd"]
    assert "gemini-4-hydrogen-high" in capturado["cmd"]
    assert "--effort" not in capturado["cmd"]


def test_via_openrouter_e_fallback_json(monkeypatch):
    chamadas = []

    class FakeResp:
        def __init__(self, code, data):
            self.status_code = code
            self._data = data
            self.text = json.dumps(data)

        def json(self):
            return self._data

    def fake_post(url, headers=None, json=None, timeout=None):
        chamadas.append((url, headers, json))
        if len(chamadas) == 1:
            return FakeResp(400, {"error": "json_schema unsupported"})
        return FakeResp(200, {"choices": [{"message": {"content": '```json\n{"ok": true}\n```'}}]})

    monkeypatch.setattr(analyze.requests, "post", fake_post)
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    cfg = {"motor_ia": "openrouter", "modelo_ia": "google/gemini-2.5-flash"}
    res = analyze._chamar("", "teste", cfg, schema={"type": "object", "properties": {"ok": {"type": "boolean"}}})
    assert res == {"ok": True}
    assert chamadas[0][0] == "https://openrouter.ai/api/v1/chat/completions"
    assert chamadas[1][2]["response_format"] == {"type": "json_object"}


def test_via_gemini_limpa_additional_properties(monkeypatch):
    capturado = {}

    class FakeResp:
        status_code = 200
        text = ""

        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}}]}

    def fake_post(url, params=None, json=None, timeout=None):
        capturado["url"] = url
        capturado["json"] = json
        return FakeResp()

    monkeypatch.setattr(analyze.requests, "post", fake_post)
    monkeypatch.setenv("GEMINI_API_KEY", "gem-key")
    schema = {"type": "object", "properties": {"ok": {"type": "boolean"}}, "additionalProperties": False}
    res = analyze._chamar("", "teste", {"motor_ia": "gemini", "modelo_ia": "gemini-2.5-flash"}, schema=schema)
    assert res == {"ok": True}
    assert "additionalProperties" not in capturado["json"]["generationConfig"]["responseSchema"]
    assert "gemini-2.5-flash:generateContent" in capturado["url"]


def test_sistema_ia_tela_e_config_yaml(monkeypatch):
    err = config_yaml.definir_ia("openrouter", "google/gemini-2.5-flash", "", "OPENROUTER_API_KEY")
    assert err is None
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-ok")
    cfg = config_yaml._ler()[1]
    assert cfg["motor_ia"] == "openrouter"
    assert cfg["modelo_ia"] == "google/gemini-2.5-flash"
    itens = checagens.instalacao({"motor_ia": "openrouter", "modelo_ia": "google/gemini-2.5-flash",
                                  "ia": {"api_key_env": "OPENROUTER_API_KEY"},
                                  "nichos": {"neg": {}}, "edicao": {}})
    assert any("openrouter" in i["item"] and i["ok"] for i in itens)

    monkeypatch.setattr(analyze, "testar_motor", lambda _c: {"ok": True, "motor": "agy", "modelo": "gemini-4-hydrogen-high"})
    with app.test_client() as cl:
        r_page = cl.get("/ajustes/sistema")
        assert r_page.status_code == 200
        assert "Motor de IA" in r_page.get_data(as_text=True)

        r_post = cl.post("/sistema/ia", data={
            "motor_ia": "agy", "modelo_ia": "gemini-4-hydrogen-high", "base_url": "", "api_key_env": "",
        }, headers={"HX-Request": "true", "Host": "localhost:8765"})
        assert r_post.status_code == 200

        r_test = cl.post("/sistema/ia/testar", headers={"HX-Request": "true", "Host": "localhost:8765"})
        assert r_test.status_code == 200
        assert "Conectado" in r_test.get_data(as_text=True)


def test_aviso_proativo_ia_desconectada_e_salvar_tudo_na_tela(monkeypatch):
    from autoclips import estado
    from autoclips.config import ROOT

    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    config_yaml.definir_ia("openrouter", "google/gemini-2.5-flash", "", "OPENROUTER_API_KEY")
    st = analyze.status_ia(config_yaml._ler()[1])
    assert st["ok"] is False

    with app.test_client() as cl:
        html_cortar = cl.get("/cortar").get_data(as_text=True)
        assert 'id="aviso-ia"' in html_cortar
        assert "Configurar IA" in html_cortar

        # Salvar chave pelo formulário da tela grava no .env temporário e ativa na hora
        r_save = cl.post("/sistema/ia", data={
            "motor_ia": "openrouter", "modelo_ia": "google/gemini-2.5-flash",
            "api_key_env": "OPENROUTER_API_KEY", "api_key": "sk-or-nova-chave",
        }, headers={"HX-Request": "true", "Host": "localhost:8765"})
        assert r_save.status_code == 200
        assert "OPENROUTER_API_KEY=sk-or-nova-chave" in (ROOT / ".env").read_text(encoding="utf-8")

        # Erro recente de runtime também dispara aviso mesmo se CLI existir
        estado.put("ia_erro", {"motor": "openrouter", "msg": "401 Unauthorized", "quando": "2026-11-17T15:00:00"})
        assert "401 Unauthorized" in cl.get("/cortar").get_data(as_text=True)
        estado.put("ia_erro", None)

        # Novas configurações de regras, publicação, edição avançada e canal dark
        assert cl.post("/sistema/regras", data={
            "episodios_por_execucao": "4", "nota_minima": "7.5", "carencia_horas": "24",
            "idade_maxima_episodio_dias": "14", "duracao_minima_episodio_min": "25", "cortar_sozinho": "1",
        }, headers={"HX-Request": "true", "Host": "localhost:8765"}).status_code == 200

        assert cl.post("/sistema/publicacao", data={
            "yt_modo": "manual", "yt_priv": "unlisted", "tt_modo": "manual",
            "pub_canal": "Meu Canal", "pub_credito": "Credito {podcast}",
            "rejeitados_dias": "10", "publicados_dias": "45",
        }, headers={"HX-Request": "true", "Host": "localhost:8765"}).status_code == 200

        assert cl.post("/nichos/edicao-avancada", data={
            "cor_destaque": "#FFD400", "cor_palavra_chave": "#3DDC84", "palavras_por_legenda": "2",
            "palavra_ativa_escala": "1.15", "pausa_maxima_s": "0.35", "vinheta_segundos": "2",
            "vinheta_curto": "selo", "vinheta_selo": "@canal", "codificador": "auto",
            "remover_pausas": "1", "zoom": "1", "zoom_suave": "1",
        }, headers={"HX-Request": "true", "Host": "localhost:8765"}).status_code == 200

        assert cl.post("/sistema/dark-canal", data={
            "canal_id": "teste_dark", "nome": "Teste Dark", "arroba": "@testedark",
            "tema": "Negócios", "minutos": "6", "motor_voz": "kokoro", "i2v_padrao": "ken_burns",
        }, headers={"HX-Request": "true", "Host": "localhost:8765"}).status_code == 200

    cfg_final = config_yaml._ler()[1]
    assert cfg_final["limites"]["nota_minima"] == 7.5
    assert cfg_final["agenda"]["cortar_sozinho"] is True
    assert cfg_final["publicacao"]["youtube"]["privacidade"] == "unlisted"
    assert cfg_final["edicao"]["zoom_suave"] is True
    assert cfg_final["dark"]["canais"]["teste_dark"]["motor_voz"] == "kokoro"
    assert cfg_final["dark"]["i2v"]["provedor"] == "ken_burns"
