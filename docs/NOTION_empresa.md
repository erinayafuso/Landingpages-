# Prompt Regression Guard — Guia para Empresas

## O que é

Prompt Regression Guard é uma ferramenta de **controle de qualidade automático para prompts de IA**. Toda aplicação que usa um modelo de linguagem (chatbot, extrator de dados, resumidor, agente) depende de instruções de texto — os *prompts*. Quando alguém edita um prompt ou troca de modelo, o comportamento pode melhorar em alguns casos e piorar em outros, silenciosamente. Esta ferramenta roda uma bateria de testes contra o modelo, atribui uma nota de qualidade e **bloqueia a mudança quando a qualidade cai** — exatamente como testes automáticos protegem código.

---

## Como uma empresa se beneficia

- **Evita regressões em produção.** Um prompt "otimizado" que quebra 20% dos casos é pego antes de chegar ao cliente.
- **Decisões de modelo baseadas em dados.** Responde "vale trocar do modelo A para o B?" com números, não achismo.
- **Controle de custo.** Cada execução mede tokens consumidos, tornando o gasto visível e comparável.
- **Roda no CI/CD.** Integra-se ao fluxo de trabalho existente (GitHub Actions, etc.); nenhuma mudança de prompt entra sem passar na avaliação.
- **Custo zero para desenvolvimento e testes.** O modo mock e o sistema de cassetes permitem rodar toda a suíte offline, sem gastar tokens.

**Quem usa:** times de engenharia, ciência de dados e produto que colocam LLMs em produto real.

---

## Como funciona (fluxo)

1. A equipe escreve casos de teste em um arquivo de configuração (YAML/JSON) — perguntas + respostas esperadas.
2. A ferramenta envia cada caso ao modelo e coleta a resposta.
3. Três famílias de avaliadores dão nota: assertivos (regras exatas), semânticos (similaridade de sentido) e LLM-as-judge (qualidade julgada por um modelo).
4. Um relatório mostra o placar (aprovado/reprovado, nota, tokens). Se a nota fica abaixo do limiar, o processo falha automaticamente.

---

## Passo a passo de instalação segura

> Pré-requisitos: Python 3.11+ e Git instalados.

1. **Clonar o repositório**
   `git clone https://github.com/SEU-USUARIO/SEU-REPO.git`
   `cd SEU-REPO`

2. **Criar um ambiente isolado** (evita conflito com outros projetos)
   `python -m venv .venv`
   `source .venv/bin/activate`  *(no Windows: `.venv\Scripts\activate`)*

3. **Instalar apenas o necessário**
   `pip install -e ".[dev]"` — núcleo + testes, roda 100% offline.
   O SDK de acesso pago à API só é instalado sob demanda (`.[live]`), nunca por padrão.

4. **Validar a instalação sem custo**
   `prg run suites/example.yaml --mode mock`
   Deve exibir o placar e terminar em modo aprovado. Nenhum token foi gasto.

5. **(Opcional) Configurar acesso à API real, com segurança**
   - Copiar `.env.example` para `.env`.
   - Colocar a chave da API **apenas** no `.env` — nunca no código.
   - O `.env` já está no `.gitignore`: a chave nunca vai para o repositório.

---

## Boas práticas de segurança

- **Nunca versione segredos.** Chaves de API ficam só no arquivo `.env` local (ignorado pelo Git) ou em GitHub Secrets no CI. Não coloque chaves em código, YAML ou logs.
- **Use GitHub Secrets no CI/CD.** Em vez de expor a chave, configure-a em *Settings → Secrets and variables → Actions* e referencie por variável de ambiente.
- **Rode em modo mock/replay por padrão.** O CI de exemplo roda offline (sem segredos), eliminando risco de vazamento e de custo inesperado.
- **Revise cassetes antes de commitar.** Cassetes gravam respostas reais do modelo; confira que não contêm dados sensíveis antes de subir ao repositório.
- **Princípio do menor privilégio.** Use uma chave de API dedicada e com limite de gasto para as avaliações, separada da produção.
- **Fixe as versões das dependências.** Facilita auditoria e evita surpresas de atualização.
- **Ambiente isolado (venv/container).** Impede que a ferramenta interfira em outros sistemas da máquina.

---

## Modos de execução e custo

| Modo     | Rede | Custo   | Quando usar                                   |
|----------|------|---------|-----------------------------------------------|
| `mock`   | Não  | Zero    | Desenvolvimento e CI (respostas simuladas).   |
| `replay` | Não  | Zero    | Reproduz respostas reais já gravadas.         |
| `live`   | Sim  | Tokens  | Avaliação contra a API real, sem persistir.   |
| `record` | Sim  | Tokens  | Grava respostas reais para replay futuro.     |

**Recomendação:** desenvolver e rodar CI em `mock`/`replay` (custo zero); usar `record` uma vez para gerar cassetes e `live` apenas em validações pontuais.
