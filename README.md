# 🍽️ TastIA

> Descubra o que cozinhar com o que você já tem em casa.

O **TastIA** é uma aplicação web que usa **Inteligência Artificial** para transformar os ingredientes da sua cozinha em receitas e sugestões de bebidas. Você fotografa o que tem, o sistema reconhece os itens, guarda tudo em um inventário e, a partir de um pedido em linguagem natural, gera uma receita possível de preparar.

---

## Sumário

1. [Sobre o projeto](#sobre-o-projeto)
2. [Funcionalidades](#funcionalidades)
3. [Como funciona](#como-funciona)
4. [Tecnologias e modelos de IA](#tecnologias-e-modelos-de-ia)
5. [Requisitos](#requisitos)
6. [Instalação](#instalação)
7. [Configuração do .env](#configuração-do-env)
8. [Como executar](#como-executar)
9. [Testes](#testes)
10. [Recompilar o CSS](#recompilar-o-css)
11. [Estrutura do projeto](#estrutura-do-projeto)
12. [Problemas comuns](#problemas-comuns)
13. [Limitações e avisos](#limitações-e-avisos)
14. [Documentação adicional](#documentação-adicional)
15. [Equipe](#equipe)

---

## Sobre o projeto

### O problema

Muita gente abre a geladeira, vê ingredientes soltos e não sabe o que preparar. O resultado costuma ser desperdício de comida que passa da validade, ou a escolha de pedir comida pronta mesmo tendo o que cozinhar em casa.

### A solução

O TastIA conecta três ideias em um só lugar:

1. **Saber o que você tem.** Em vez de digitar tudo à mão, basta tirar uma foto. A IA identifica os ingredientes e você confere antes de salvar.
2. **Cozinhar com o que existe.** As receitas são geradas a partir do seu inventário e do seu pedido (por exemplo, *"uma comida leve para fazer em 15 minutos"*), respeitando tempo, dificuldade e restrições alimentares.
3. **Aproveitar melhor os alimentos.** O sistema controla a validade: itens vencidos são ignorados e os que estão perto de vencer ganham prioridade na receita.

Para completar a refeição, ele ainda sugere **bebidas sem álcool** que combinam com o prato.

### Diferenciais

- **IA 100% local:** os modelos rodam no seu computador, em CPU. Não há API de IA paga e as fotos não são enviadas a terceiros.
- **Não depende só da IA:** o modelo de linguagem é pequeno e pode errar, então a receita passa por camadas de validação e correção, com um plano B de receitas prontas.
- **O usuário no controle:** itens de baixa confiança na foto vêm desmarcados e a receita pode ser aprovada antes de entrar no histórico.

---

## Funcionalidades

| Recurso | O que faz |
|---|---|
| 📷 **Reconhecimento por foto** | Detecta e identifica os ingredientes de uma imagem. |
| 📦 **Inventário** | Cadastro por foto ou manual, com quantidade, unidade, categoria e validade. Itens repetidos são somados. |
| ⏳ **Controle de validade** | Ignora vencidos e prioriza os que vencem em até 3 dias. |
| 🍳 **Geração de receitas** | Pedido em linguagem natural, com filtros de tempo, dificuldade, restrições e itens a evitar. |
| 🥤 **Bebidas** | Sugere 3 bebidas sem álcool (de um catálogo de 40), com justificativa. |
| 🕘 **Histórico** | Guarda receitas e bebidas escolhidas. |
| 🔐 **Contas de usuário** | Cadastro, login, perfil e recuperação de senha por e-mail. |

---

## Como funciona

### Da foto aos ingredientes

1. A foto é validada e reduzida (até 10 MB; PNG, JPG, JPEG, WEBP ou BMP).
2. O **Florence-2** localiza os objetos na imagem.
3. Cada objeto é recortado e o **CLIP** diz qual alimento é.
4. Se nada aproveitável for encontrado, o sistema tenta de novo com a foto inteira e com partes dela (plano B).
5. Você confere os itens e confirma antes de salvar no inventário.

### Do pedido à receita

1. **Inventário:** itens vencidos saem; os que vencem logo ganham prioridade.
2. **Esqueleto:** o código escolhe o prato e define título, tempo, porções e ingredientes. O **SmolLM3** escreve apenas o modo de preparo.
3. **Limpeza e reparos:** corrige ingredientes esquecidos, quantidades absurdas e unidades erradas.
4. **Validação:** confere o formato, se só usa ingredientes do inventário e se respeita as restrições. Se falhar, tenta de novo.
5. **Plano B:** se ainda estiver ruim, usa uma de 30 receitas prontas montadas com o que você tem.

### Do prato às bebidas

O **MiniLM** compara o texto do prato com a descrição das bebidas. Regras gastronômicas e os filtros do usuário (sem lactose, sem gás etc.) escolhem as 3 melhores.

### Tarefas demoradas

Detectar ingredientes e gerar receitas podem levar tempo. Essas tarefas rodam em uma fila em segundo plano, uma por vez, e a tela consulta o andamento sem travar.

---

## Tecnologias e modelos de IA

- **Backend:** Python, Flask, SQLite
- **Frontend:** HTML, Jinja2, Tailwind CSS, JavaScript
- **IA:** PyTorch, Hugging Face Transformers, Sentence-Transformers
- **E-mail:** API da [Brevo](https://www.brevo.com/) (recuperação de senha)
- **Testes:** pytest

| Função | Modelo | Licença |
|---|---|---|
| Detectar objetos na foto | `Florence-2-base` | MIT |
| Identificar ingredientes | `CLIP ViT-B/32` | MIT (código); pesos sem licença declarada |
| Gerar receitas | `SmolLM3-3B` (otimizado em int8) | Apache 2.0 |
| Sugerir bebidas | `paraphrase-multilingual-MiniLM-L12-v2` | Apache 2.0 |

Os modelos são baixados automaticamente do Hugging Face na **primeira execução**.

---

## Requisitos

| Item | Necessário |
|---|---|
| Python | **3.11 ou superior** |
| Git | Para clonar o repositório |
| Internet | Na primeira execução (download dos modelos) |
| RAM | **16 GB ou mais** *(estimativa: o modelo de receitas é carregado em ~12 GB antes de ser otimizado)* |
| Disco livre | ~15 GB *(estimativa)* |
| Node.js | Opcional, só para recompilar o CSS |
| Conta Brevo | Opcional, só para a recuperação de senha |

---

## Instalação

**1. Clone o repositório e entre na pasta da aplicação**

```bash
git clone https://github.com/ReinaldoSD/PIEC_2_TastIA.git
cd PIEC_2_TastIA/TastIA/src
```

**2. Crie e ative o ambiente virtual**

```bash
python -m venv venv
```

| Sistema | Comando para ativar |
|---|---|
| Linux / macOS | `source venv/bin/activate` |
| Windows (PowerShell) | `venv\Scripts\Activate.ps1` |
| Windows (CMD) | `venv\Scripts\activate.bat` |

**3. Instale as dependências**

```bash
pip install -r requirements.txt
```

**4. Crie o arquivo `.env`** conforme a próxima seção.

---

## Configuração do .env

Crie um arquivo chamado **`.env`** dentro de `TastIA/src/` (na mesma pasta do `app.py`) com este conteúdo:

```env
SECRET_KEY=cole-aqui-sua-chave
BREVO_API_KEY=cole-aqui-sua-chave-da-brevo
BREVO_SENDER_EMAIL=seu-email-validado@exemplo.com
BREVO_SENDER_NAME=TastIA
```

| Variável | Obrigatória? | Para que serve |
|---|---|---|
| `SECRET_KEY` | **Sim** | Protege o login e as sessões. Sem ela, o login não funciona. |
| `BREVO_API_KEY` | Só para recuperar senha | Chave da API da Brevo, usada para enviar o código por e-mail. |
| `BREVO_SENDER_EMAIL` | Só para recuperar senha | E-mail remetente. Precisa estar **validado** na sua conta Brevo. |
| `BREVO_SENDER_NAME` | Não | Nome exibido no e-mail (padrão: `TastIA`). |

### Gerando a SECRET_KEY

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### Obtendo a chave da Brevo

1. Crie uma conta gratuita em [brevo.com](https://www.brevo.com/).
2. Em *Senders*, adicione e **valide** o e-mail que será o remetente.
3. Em *SMTP & API → API Keys*, gere a chave e cole em `BREVO_API_KEY`.

### Variáveis opcionais

Adicione ao `.env` somente se precisar:

```env
BEBIDAS_MOTOR=lexico
RECEITA_THREADS=4
```

| Variável | Padrão | Função |
|---|---|---|
| `BEBIDAS_MOTOR` | `auto` | `auto`, `minilm` ou `lexico`. Use `lexico` em computadores fracos para dispensar o modelo de bebidas. |
| `RECEITA_THREADS` | núcleos físicos da CPU | Threads usadas para gerar receitas (somente números). |
| `TASTIA_*` | ver `parametros.py` | Ajuste fino da precisão do reconhecimento por foto. Ex.: `TASTIA_CLF_PROB_MIN=0.40`. |

> **Dica sobre as variáveis `TASTIA_*`:** se aparecem ingredientes que não estão na foto, suba os valores; se faltam ingredientes que estavam, desça aos poucos. Todas estão listadas e comentadas em `src/percepcao/parametros.py`. Use `TASTIA_DEBUG_PERCEPCAO=1` para salvar as caixas e recortes numa pasta temporária e inspecioná-los.

> ⚠️ Nunca envie o `.env` ao GitHub (ele já está no `.gitignore`). Se trocar a `SECRET_KEY`, todos os usuários serão deslogados.

---

## Como executar

Dentro de `TastIA/src/`, com o ambiente virtual ativo:

```bash
python app.py
```

Acesse **http://localhost:5000**

### O que acontece na primeira execução

1. O banco de dados SQLite é criado automaticamente.
2. Os **4 modelos de IA são baixados** para `src/modelos_huggingface/`. O app só abre depois disso, e pode demorar.
3. O gerador de receitas é carregado em segundo plano. Aguarde a mensagem `Gerador de receitas pronto para utilização` no terminal.
4. Os modelos de foto são carregados no primeiro envio de imagem, então a primeira detecção é mais lenta.

### Primeiro uso

1. Crie uma conta em **Cadastro** e faça login.
2. Em **Inventário**, adicione ingredientes por foto ou manualmente (informe a validade).
3. Em **Receitas**, descreva o que deseja e gere a receita.
4. Em **Bebidas**, peça sugestões para o prato.

---

## Testes

Os testes não precisam de internet nem dos modelos de IA. O `pytest` não está no `requirements.txt`, então instale-o antes:

```bash
pip install pytest
python -m pytest -q
```

---

## Recompilar o CSS

O CSS já vem compilado. Só é necessário recompilar se você alterar os templates ou estilos:

```bash
npm install
npm run build:css
```

---

## Estrutura do projeto

```
PIEC_2_TastIA/
├── README.md
└── TastIA/
    ├── docs/            # API, arquitetura, banco de dados e licenças
    └── src/
        ├── app.py       # ponto de entrada
        ├── config.py    # configurações
        ├── .env         # você cria (não versionado)
        ├── banco_dados/ # SQLite
        ├── percepcao/   # foto → ingredientes
        ├── receitas/    # geração e validação de receitas
        ├── bebidas/     # recomendação de bebidas
        ├── rotas/       # API, login e perfil
        ├── servicos/    # fila, imagem, e-mail e modelos
        ├── templates/   # páginas HTML
        ├── static/      # CSS, JS e imagens
        └── tests/       # testes automatizados
```

---

## Problemas comuns

| Problema | Solução |
|---|---|
| Erro dizendo que não há *secret key* | Crie o `.env` com `SECRET_KEY` e reinicie o app. |
| O e-mail de recuperação não chega | Confira as chaves da Brevo, se o remetente está validado e a caixa de spam. |
| A primeira execução demora | É o download dos modelos. Se cair, rode `python app.py` novamente. |
| Aviso de que não foi possível carregar o gerador de receitas | Provável falta de RAM. Feche outros programas e confira os requisitos. |
| Receitas muito lentas | Ajuste `RECEITA_THREADS` para o número de núcleos físicos da sua CPU. |
| Ícones e fontes não aparecem | Eles vêm da internet (CDN). Conecte-se à rede. |
| Porta 5000 ocupada | Libere a porta ou troque `port=5000` no final do `app.py`. |
| `No module named pytest` | Rode `pip install pytest`. |
| Quero apagar todos os dados | Apague o arquivo `src/banco_dados/tastia.db`. |

---

## Limitações e avisos

- A foto gera **sugestões**: confira os ingredientes antes de salvar. A quantidade é uma contagem de objetos, não um peso.
- As receitas são geradas por IA: **revise quantidades, tempos e temperaturas**. O sistema não substitui orientação nutricional ou de segurança alimentar.
- As bebidas sugeridas são sempre **sem álcool**.
- A fila de tarefas fica na memória: reiniciar o servidor perde as tarefas em andamento.
- O `app.py` roda com `debug=True` e aberto à rede local. Use apenas para desenvolvimento.
- Este é um **protótipo acadêmico**. Os pesos do CLIP não têm licença declarada, então o projeto não deve ser usado comercialmente (veja `TastIA/docs/LICENSES.md`).
- Não envie ao GitHub a pasta `src/modelos_huggingface/` (baixada automaticamente). Adicione ao `.gitignore`:

```gitignore
TastIA/src/modelos_huggingface/
```

---

## Documentação adicional

| Documento | Conteúdo |
|---|---|
| [`TastIA/docs/arquitetura.md`](TastIA/docs/arquitetura.md) | Módulos e decisões de projeto |
| [`TastIA/docs/API.md`](TastIA/docs/API.md) | Rotas, campos e códigos de erro |
| [`TastIA/docs/BANCO_DE_DADOS.md`](TastIA/docs/BANCO_DE_DADOS.md) | Tabelas e relacionamentos |
| [`TastIA/docs/LICENSES.md`](TastIA/docs/LICENSES.md) | Licenças dos modelos de IA |

---

## Equipe

- Everton Guilherme Marinho Silva
- José Ednaldo dos Santos Filho
- Luiz Eduardo Cordeiro Araujo
- Reinaldo Sergio Dias da Silva

**Professora:** Camila Ascendina

**Projeto acadêmico** desenvolvido para a disciplina **Projeto Interdisciplinar em Engenharia da Computação 2 (PIEC 2)** — **UABJ/UFRPE**.
