"""Testes do app.py completo: autenticação, perfil, recuperação de senha e páginas principais.

Usam só CAMINHOS HTTP (/login, /perfil...), nunca nomes de endpoint, para valer antes e depois de
mover as rotas para blueprints. Rodam sem baixar modelos e sem internet: o download de modelos é
trocado por uma função vazia e o envio de e-mail (Brevo) é interceptado.
"""
import io
import json
import os
import re
import sys
import urllib.error
from types import SimpleNamespace

import pytest

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

SENHA = "senha-segura-123"
PAGINAS_PROTEGIDAS = ["/dashboard", "/inventario", "/cadastrar_ingrediente", "/receitas", "/bebidas",
                      "/historico", "/perfil"]


@pytest.fixture
def web(banco_temporario, monkeypatch):
    """O app.py de verdade, com banco temporário e sem download de modelos."""
    monkeypatch.setitem(sys.modules, "servicos.modelos_servico",
                        SimpleNamespace(baixar_ou_carregar_modelos=lambda: None))
    import importlib
    modulo = importlib.import_module("app")
    modulo.app.config.update(TESTING=True)
    return modulo.app


@pytest.fixture
def cli(web):
    return web.test_client()


@pytest.fixture
def emails(monkeypatch):
    """Intercepta o envio pela Brevo e guarda os e-mails 'enviados'."""
    monkeypatch.setenv("BREVO_API_KEY", "chave-falsa")
    monkeypatch.setenv("BREVO_SENDER_EMAIL", "tastia@exemplo.com")
    enviados = []

    class RespostaFalsa:
        status = 201

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def urlopen_falso(requisicao, timeout=None):
        enviados.append(json.loads(requisicao.data.decode("utf-8")))
        return RespostaFalsa()

    monkeypatch.setattr("urllib.request.urlopen", urlopen_falso)
    return enviados


def _consulta(sql, params=()):
    from banco_dados.database import obter_conexao
    c = obter_conexao()
    try:
        return c.execute(sql, params).fetchall()
    finally:
        c.close()


def _cadastrar(cli, email="ana@exemplo.com", nome="Ana", senha=SENHA):
    return cli.post("/cadastro", data={"nome": nome, "email": email, "senha": senha})


def _logar(cli, email="ana@exemplo.com", senha=SENHA):
    return cli.post("/login", data={"email": email, "senha": senha})


def _login_completo(cli):
    _cadastrar(cli)
    r = _logar(cli)
    assert r.status_code == 302
    return cli


def _flashes(cli):
    with cli.session_transaction() as s:
        return [msg for _cat, msg in s.get("_flashes", [])]


def _caminho(resposta):
    return re.sub(r"^https?://[^/]+", "", resposta.headers["Location"])


# ---------------------------------------------------------------- #
# Cadastro, login e logout
# ---------------------------------------------------------------- #
def test_cadastro_cria_usuario_e_vai_para_login(cli):
    r = _cadastrar(cli)
    assert r.status_code == 302 and _caminho(r) == "/login"
    assert any("Conta criada" in m for m in _flashes(cli))
    linhas = _consulta("SELECT nome, email, senha_hash FROM usuarios")
    assert len(linhas) == 1 and linhas[0]["senha_hash"] != SENHA


def test_cadastro_com_campo_vazio_ou_email_repetido(cli):
    r = cli.post("/cadastro", data={"nome": "", "email": "a@a.com", "senha": SENHA})
    assert _caminho(r) == "/cadastro"
    _cadastrar(cli)
    r = _cadastrar(cli)
    assert _caminho(r) == "/cadastro"
    assert len(_consulta("SELECT id FROM usuarios")) == 1


def test_login_certo_errado_e_logout(cli):
    _cadastrar(cli)
    r = _logar(cli, senha="errada-errada")
    assert _caminho(r) == "/login"
    with cli.session_transaction() as s:
        assert "usuario_id" not in s
    r = _logar(cli)
    assert _caminho(r) == "/dashboard"
    with cli.session_transaction() as s:
        assert s["usuario_nome"] == "Ana" and s["usuario_email"] == "ana@exemplo.com"
    r = cli.get("/logout")
    assert r.status_code == 302 and _caminho(r) == "/"
    with cli.session_transaction() as s:
        assert "usuario_id" not in s


# ---------------------------------------------------------------- #
# Páginas
# ---------------------------------------------------------------- #
@pytest.mark.parametrize("caminho", PAGINAS_PROTEGIDAS)
def test_pagina_protegida_sem_login_vai_para_login(cli, caminho):
    r = cli.get(caminho)
    assert r.status_code == 302 and _caminho(r) == "/login"


def test_paginas_publicas_renderizam(cli):
    for caminho in ["/", "/login", "/cadastro", "/esqueci_senha"]:
        assert cli.get(caminho).status_code == 200, caminho


def test_paginas_logado_renderizam(cli):
    _login_completo(cli)
    for caminho in PAGINAS_PROTEGIDAS:
        assert cli.get(caminho).status_code == 200, caminho
    with cli.session_transaction() as s:
        s["email_recuperacao"] = "ana@exemplo.com"
    assert cli.get("/redefinir_senha").status_code == 200


def test_menu_lateral_marca_a_pagina_ativa(cli):
    _login_completo(cli)
    html = cli.get("/perfil").get_data(as_text=True)
    assert 'title="Meu perfil" class="tastia-link ativo"' in html
    assert 'title="Meu inventário" class="tastia-link "' in html
    html = cli.get("/inventario").get_data(as_text=True)
    assert 'title="Meu inventário" class="tastia-link ativo"' in html
    assert 'title="Meu perfil" class="tastia-link "' in html


def test_historico_recebe_o_endereco_de_login(cli):
    _login_completo(cli)
    assert 'const URL_LOGIN = "/login"' in cli.get("/historico").get_data(as_text=True)


def test_todo_url_for_dos_templates_existe(web):
    nomes = set()
    for arq in os.listdir(os.path.join(RAIZ, "templates")):
        if arq.endswith(".html"):
            with open(os.path.join(RAIZ, "templates", arq), encoding="utf-8") as f:
                nomes |= set(re.findall(r"url_for\(\s*\\?[\"']([\w.]+)\\?[\"']", f.read()))
    existentes = {r.endpoint for r in web.url_map.iter_rules()}
    assert nomes, "nenhum url_for encontrado nos templates"
    assert nomes - existentes == set()


# ---------------------------------------------------------------- #
# Perfil
# ---------------------------------------------------------------- #
def test_perfil_exige_confirmar_senha_antes_de_alterar(cli):
    _login_completo(cli)
    r = cli.post("/perfil/atualizar_nome", data={"nome": "Novo"})
    assert _caminho(r) == "/perfil"
    assert _consulta("SELECT nome FROM usuarios")[0]["nome"] == "Ana"
    r = cli.post("/perfil/senha", data={"nova_senha": "outra-senha-123"})
    assert _caminho(r) == "/perfil"
    assert any("confirmar sua senha" in m for m in _flashes(cli))


def test_perfil_confirmar_atualizar_nome_e_senha(cli):
    _login_completo(cli)
    cli.post("/perfil/confirmar", data={"senha_confirmacao": "errada"})
    with cli.session_transaction() as s:
        assert not s.get("perfil_autorizado")
    cli.post("/perfil/confirmar", data={"senha_confirmacao": SENHA})
    with cli.session_transaction() as s:
        assert s.get("perfil_autorizado") is True
    r = cli.post("/perfil/atualizar_nome", data={"nome": "  Ana Maria "})
    assert _caminho(r) == "/perfil"
    assert _consulta("SELECT nome FROM usuarios")[0]["nome"] == "Ana Maria"
    with cli.session_transaction() as s:
        assert s["usuario_nome"] == "Ana Maria" and "perfil_autorizado" not in s
    # a autorização vale uma vez: para trocar a senha precisa confirmar de novo
    cli.post("/perfil/senha", data={"nova_senha": "outra-senha-123"})
    _logar_de_novo = _logar(cli, senha="outra-senha-123")
    assert _caminho(_logar_de_novo) == "/login"
    cli.post("/perfil/confirmar", data={"senha_confirmacao": SENHA})
    cli.post("/perfil/senha", data={"nova_senha": "curta"})
    assert any("pelo menos 8" in m for m in _flashes(cli))
    cli.post("/perfil/senha", data={"nova_senha": "outra-senha-123"})
    cli.get("/logout")
    assert _caminho(_logar(cli, senha="outra-senha-123")) == "/dashboard"


# ---------------------------------------------------------------- #
# Recuperação de senha (e-mail interceptado)
# ---------------------------------------------------------------- #
def _codigo_do_email(emails):
    return re.search(r"\b(\d{6})\b", emails[-1]["textContent"]).group(1)


def test_recuperacao_de_senha_completa(cli, emails):
    _cadastrar(cli)
    r = cli.post("/esqueci_senha", data={"email": " ANA@exemplo.com "})
    assert _caminho(r) == "/redefinir_senha"
    assert len(emails) == 1 and emails[0]["to"][0]["email"] == "ana@exemplo.com"
    codigo = _codigo_do_email(emails)
    assert codigo not in str(_consulta("SELECT codigo_hash FROM codigos_recuperacao")[0]["codigo_hash"])

    r = cli.post("/redefinir_senha", data={"codigo": "000000" if codigo != "000000" else "111111",
                                           "nova_senha": "nova-senha-123", "confirmar_senha": "nova-senha-123"})
    assert _caminho(r) == "/redefinir_senha"
    assert _consulta("SELECT tentativas FROM codigos_recuperacao")[0]["tentativas"] == 1

    r = cli.post("/redefinir_senha", data={"codigo": codigo, "nova_senha": "nova-senha-123",
                                           "confirmar_senha": "nova-senha-123"})
    assert _caminho(r) == "/login"
    assert _caminho(_logar(cli, senha="nova-senha-123")) == "/dashboard"
    cli.get("/logout")
    # o código só vale uma vez e a sessão de recuperação foi encerrada
    assert _caminho(cli.get("/redefinir_senha")) == "/esqueci_senha"
    assert _consulta("SELECT usado FROM codigos_recuperacao")[0]["usado"] == 1


def test_redefinir_valida_campos_e_limite_de_tentativas(cli, emails):
    _cadastrar(cli)
    cli.post("/esqueci_senha", data={"email": "ana@exemplo.com"})
    codigo = _codigo_do_email(emails)
    errado = "000000" if codigo != "000000" else "111111"
    base = {"nova_senha": "nova-senha-123", "confirmar_senha": "nova-senha-123"}
    for dados, trecho in [
        ({"codigo": "", **base}, "Preencha todos"),
        ({"codigo": "12ab", **base}, "seis dígitos"),
        ({"codigo": codigo, "nova_senha": "curta", "confirmar_senha": "curta"}, "pelo menos 8"),
        ({"codigo": codigo, "nova_senha": "nova-senha-123", "confirmar_senha": "diferente-123"}, "não são iguais"),
    ]:
        r = cli.post("/redefinir_senha", data=dados)
        assert _caminho(r) == "/redefinir_senha"
        assert any(trecho in m for m in _flashes(cli)), trecho
    for _ in range(5):
        cli.post("/redefinir_senha", data={"codigo": errado, **base})
    r = cli.post("/redefinir_senha", data={"codigo": codigo, **base})   # até o código certo é recusado
    assert _caminho(r) == "/esqueci_senha"
    assert _consulta("SELECT usado FROM codigos_recuperacao")[0]["usado"] == 1
    assert _caminho(_logar(cli, senha="nova-senha-123")) == "/login"


def test_email_desconhecido_nao_revela_nada_e_nao_envia(cli, emails):
    r = cli.post("/esqueci_senha", data={"email": "ninguem@exemplo.com"})
    assert _caminho(r) == "/redefinir_senha" and emails == []
    assert _consulta("SELECT id FROM codigos_recuperacao") == []


def test_falha_no_envio_invalida_o_codigo(cli, emails, monkeypatch):
    _cadastrar(cli)

    def falha(requisicao, timeout=None):
        raise urllib.error.URLError("sem rede")

    monkeypatch.setattr("urllib.request.urlopen", falha)
    r = cli.post("/esqueci_senha", data={"email": "ana@exemplo.com"})
    assert _caminho(r) == "/redefinir_senha"
    assert _consulta("SELECT usado FROM codigos_recuperacao")[0]["usado"] == 1


def test_novo_pedido_invalida_codigo_anterior(cli, emails):
    _cadastrar(cli)
    cli.post("/esqueci_senha", data={"email": "ana@exemplo.com"})
    cli.post("/esqueci_senha", data={"email": "ana@exemplo.com"})
    usados = [l["usado"] for l in _consulta("SELECT usado FROM codigos_recuperacao ORDER BY id")]
    assert usados == [1, 0]


# ---------------------------------------------------------------- #
# Inventário e ingredientes (rotas que continuam no app.py)
# ---------------------------------------------------------------- #
def test_inventario_cadastrar_somar_editar_excluir(cli):
    _login_completo(cli)
    r = cli.post("/cadastrar_ingrediente", data={"nome": "Arroz", "categoria": "Grãos", "quantidade": "1", "unidade": "kg"})
    assert _caminho(r) == "/inventario"
    cli.post("/cadastrar_ingrediente", data={"nome": "arroz", "categoria": "Grãos", "quantidade": "2", "unidade": "kg"})
    linhas = _consulta("SELECT id, nome, quantidade FROM inventario")
    assert len(linhas) == 1   # duplicado somado, não repetido
    item_id = linhas[0]["id"]
    cli.post(f"/editar_ingrediente/{item_id}", data={"nome": "Arroz integral", "quantidade": "5", "unidade": "kg"})
    assert _consulta("SELECT nome FROM inventario")[0]["nome"] == "Arroz integral"
    assert "Arroz integral" in cli.get("/inventario").get_data(as_text=True)
    cli.post(f"/excluir_ingrediente/{item_id}")
    assert _consulta("SELECT id FROM inventario") == []


def test_erros_da_api_sao_json(cli):
    r = cli.get("/rota-que-nao-existe")
    assert r.status_code == 404 and r.get_json()["erro"] == "Recurso ou rota não encontrada"
