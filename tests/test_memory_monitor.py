"""Uso de RAM (app/ui/memory_monitor.py): quadro em Configurações › Ambiente e aviso perto do limite."""

from pathlib import Path

from app.ui import memory_monitor as mm

ROOT = Path(__file__).resolve().parents[1]


def test_memory_usage_is_read_from_the_process():
    usage = mm.get_memory_usage()
    assert 1 < usage < 100_000  # MB


def test_share_is_clamped_between_zero_and_one():
    assert mm.memory_share(512) == 0.5
    assert mm.memory_share(2048) == 1.0
    assert mm.memory_share(-1) == 0.0


def test_warning_starts_above_850_mb_of_1_gb():
    assert mm.MEMORY_LIMIT_MB == 1024
    assert not mm.is_near_limit(850)
    assert mm.is_near_limit(850.01)


def test_usage_text():
    assert mm.usage_text(246.05) == "246 MB de 1024 MB (24%)"


def test_footer_alert_only_near_the_limit():
    """03/12/2026: sem selo fixo; abaixo de 850 MB nada aparece no rodapé, acima dele, uma linha vermelha."""
    assert mm.memory_alert_html(400) == "" and mm.memory_alert_html(850) == ""
    alerta = mm.memory_alert_html(900)
    assert f'class="{mm.ALERT_CLASS}"' in alerta and "Memória alta: 900 MB de 1024 MB (88%)" in alerta
    assert "Configurações › Ambiente" in alerta and "position:fixed" not in alerta


def test_render_alert_writes_only_near_the_limit(monkeypatch):
    escritos = []
    monkeypatch.setattr(mm.st, "markdown", lambda t, **k: escritos.append(t))
    monkeypatch.setattr(mm, "get_memory_usage", lambda: 300.0)
    mm.render_memory_alert()
    assert escritos == []
    monkeypatch.setattr(mm, "get_memory_usage", lambda: 900.0)
    mm.render_memory_alert()
    assert len(escritos) == 1 and "Memória alta" in escritos[0]


def test_psutil_is_in_both_requirements_files():
    for path in ("requirements.txt", "app/requirements.txt"):
        lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
        assert any(line.startswith("psutil") for line in lines), path


def test_badge_left_every_page_and_panel_is_in_the_environment_tab():
    main = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
    assert "render_memory_monitor" not in main and "memory_badge" not in main
    footer = (ROOT / "app" / "ui" / "sidebar_footer.py").read_text(encoding="utf-8")
    assert "render_memory_alert()" in footer
    settings = (ROOT / "app" / "views" / "configuracoes.py").read_text(encoding="utf-8")
    env = settings[settings.index("with tab_env:"):]
    assert '"#### Uso de memória"' in env and "render_memory_panel()" in env


def test_panel_shows_usage_and_warns_near_the_limit(monkeypatch):
    from streamlit.testing.v1 import AppTest
    roteiro = """
from app.ui import memory_monitor as mm
mm.get_memory_usage = lambda: {uso}
mm.render_memory_panel()
"""
    at = AppTest.from_string(roteiro.format(uso=300.0)).run()
    assert not at.exception and at.metric[0].value == "300 MB" and len(at.warning) == 0
    assert "Atualizado a cada 10 segundos" in at.caption[0].value
    at = AppTest.from_string(roteiro.format(uso=900.0)).run()
    assert "próximo do limite" in at.warning[0].value
