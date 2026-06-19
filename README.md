# ReservaBot

ReservaBot automatiza mensagens de aniversário via WhatsApp Web e conduz o atendimento com Groq até a confirmação de reserva. Esta implementação cobre a Fase 1 especificada: execução local, Selenium, arquivos `.xlsx`/`.json` e dashboard estático sem backend.

## Estrutura

```text
run.py
pyproject.toml
requirements.txt
setup_project.py
services/
  agente.py
  whatsapp.py
  disparador.py
  planilha.py
  dados.py
scheduler/
  __init__.py
data/
  aniversariantes.xlsx
  enviados.json
  reservas.json
dashboard/
  index.html
scripts/
  setup_windows.ps1
  run_bot.ps1
  smoke_offline.py
  check_groq.py
  reset_state.py
  seed_test_contact.py
  whatsapp_smoke.py
  audit_spec.py
tests/
```

## Instalação

Use Python 3.13+ na máquina de operação da Fase 1.

Antes de criar o ambiente, confira:

```bash
python --version
```

Se aparecer Python 3.9, 3.10, 3.11 ou 3.12, instale/ative Python 3.13 antes de rodar `pip install -r requirements.txt`.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python setup_project.py
```

Se preferir instalar o projeto em modo editável com comandos de console:

```bash
pip install -e .
reservabot-setup
reservabot-preflight
```

No Windows, também é possível rodar o setup guiado:

```powershell
.\scripts\setup_windows.ps1 -TestarGroq
```

No macOS/Linux, a ativação equivalente é:

```bash
source .venv/bin/activate
```

## Configuração

Preencha o arquivo `.env` a partir de `.env.example`.

Campos principais:

```text
GROQ_API_KEY=...
GROQ_MODEL=llama-3.3-70b-versatile
HORARIO_DISPARO=09:00
TIMEZONE=America/Sao_Paulo
WHATSAPP_PROFILE_DIR=data/chrome_profile
```

`WHATSAPP_PROFILE_DIR` mantém a sessão do Chrome para evitar QR Code a cada reinício.

## Planilha

O bot lê `data/aniversariantes.xlsx`.

As três primeiras colunas são tratadas como:

```text
Nome | Telefone | Aniversário
```

Regras aplicadas por `services/planilha.py`:

- nomes com menos de 3 letras são descartados;
- telefones com 10 ou 11 dígitos recebem prefixo `55`;
- telefones já internacionais precisam começar com `55` e ter 12 ou 13 dígitos;
- telefones com letras, vírgulas ou tamanho inválido são ignorados;
- aniversário aceita `DD/MM`, `DD/MM/AAAA` ou célula de data do Excel.

## Execução

Antes de iniciar o bot, rode o preflight:

```bash
python preflight.py
```

Ele valida versão do Python, estrutura, `.env`, JSONs, planilha e dependências instaladas sem abrir WhatsApp nem chamar Groq.

Para saída consumível por automação:

```bash
python preflight.py --json
```

Para validar a chave Groq sem iniciar o bot:

```bash
python preflight.py --testar-groq
```

Se aparecer `Groq API: chave recusada: HTTP 401/403`, gere uma nova chave no console da Groq, atualize `GROQ_API_KEY` no `.env` e rode o preflight novamente. Não coloque aspas extras, espaços ou comentários na mesma linha da chave.

Para um diagnostico mais completo da Groq, incluindo formato local da chave, disponibilidade do modelo e uma chamada curta de chat:

```bash
python scripts/check_groq.py --chat
```

Ou, se o projeto foi instalado em modo editavel:

```bash
reservabot-check-groq --chat
```

Quando esse comando mostra `Groq Env: OK` e `Groq Modelos: HTTP 403`, o arquivo `.env` foi lido corretamente, mas a API recusou a chave. Nesse caso, gere uma nova chave ativa no console da Groq ou confirme permissoes/quota da conta.

Em redes corporativas com inspeção TLS, o diagnóstico usa `truststore` para aproveitar a loja de certificados do sistema operacional. Isso evita falhas como `CERTIFICATE_VERIFY_FAILED` quando a conexão passa por certificados locais confiados pelo Windows/macOS.

O preflight também avisa quando o sistema não é Windows ou quando não encontra Chrome/Chromium. Isso é esperado em máquinas de desenvolvimento diferentes da máquina final da Fase 1, mas precisa estar OK no computador que vai operar o bot.

Iniciar bot com scheduler e monitoramento:

```bash
python run.py
```

Se o projeto foi instalado com `pip install -e .`:

```bash
reservabot
```

No Windows, após o setup:

```powershell
.\scripts\run_bot.ps1 -TestarGroq
```

Com `-TestarGroq`, o script roda `scripts\check_groq.py --chat` antes de iniciar o Selenium.

Executar também o disparo imediatamente:

```bash
python run.py --disparar-agora
```

Com entry point:

```bash
reservabot --disparar-agora
```

Equivalente no PowerShell:

```powershell
.\scripts\run_bot.ps1 -DispararAgora -TestarGroq
```

Iniciar sem abrir WhatsApp na inicialização:

```bash
python run.py --sem-whatsapp
```

Iniciar sem scheduler:

```bash
python run.py --sem-scheduler
```

## Fluxo Da Fase 1

1. Scheduler dispara no horário configurado.
2. `services/planilha.py` filtra aniversariantes do dia.
3. `services/dados.py` verifica se o contato já recebeu mensagem hoje.
4. `services/whatsapp.py` abre conversa por URL direta e envia via clipboard.
5. `services/disparador.py` marca enviado e mantém a conversa ativa.
6. O monitor lê a última mensagem recebida da conversa aberta.
7. `services/agente.py` chama Groq com histórico individual por telefone.
8. Se a IA retornar `RESERVA_CONFIRMADA`, a flag é removida antes do envio.
9. A reserva é registrada em `data/reservas.json` e a conversa sai do monitoramento.

## Dashboard

Abra:

```text
dashboard/index.html
```

Abas implementadas:

- Início: métricas, conversas, reservas, conversão e aniversariantes de hoje.
- Aniversariantes: importação/exportação XLSX, busca e edição manual em `localStorage`.
- Reservas: calendário mensal e tabela.
- Agente: preferências locais de mensagem, horário, modelo e personalidade.

O dashboard tenta ler `../data/enviados.json` e `../data/reservas.json` automaticamente. Se o navegador bloquear `fetch()` em modo `file://`, use os botões `Enviados JSON` e `Reservas JSON` na aba Início para carregar os arquivos manualmente; os dados ficam preservados em `localStorage`.

Observação: como a Fase 1 não possui backend, dados editados no dashboard ficam em `localStorage`. Para alimentar o bot, exporte a planilha e substitua manualmente `data/aniversariantes.xlsx`.

## Testes

Rodar validação local sem abrir Selenium nem chamar Groq real:

```bash
python -m unittest discover -v
```

Rodar um smoke test offline do fluxo completo simulado:

```bash
python scripts/smoke_offline.py
```

Ou, com entry point:

```bash
reservabot-smoke
```

Rodar um smoke test real apenas do canal WhatsApp/Selenium:

```bash
python scripts/whatsapp_smoke.py --telefone "11999999999"
```

Sem `--enviar`, o script apenas inicia o Chrome, abre a conversa e tenta ler a última mensagem recebida. Para enviar uma mensagem curta de teste de forma explícita:

```bash
python scripts/whatsapp_smoke.py --telefone "11999999999" --enviar
```

Ou, com entry point:

```bash
reservabot-whatsapp-smoke --telefone "11999999999"
```

Rodar auditoria estrutural contra a especificação da Fase 1:

```bash
python scripts/audit_spec.py
```

Ou:

```bash
reservabot-audit
```

Para JSON:

```bash
python scripts/audit_spec.py --json
```

Checagens cobertas:

- limpeza e filtro da planilha;
- normalização de telefone;
- leitura/escrita de `enviados.json` e `reservas.json`;
- remoção da flag `RESERVA_CONFIRMADA`;
- fallback sem `GROQ_API_KEY`;
- fluxo simulado de disparo, resposta e reserva confirmada.
- script executável de smoke offline.
- smoke real isolado do WhatsApp/Selenium.
- auditoria da estrutura, restrições da Fase 1 e abstração pública do WhatsApp.
- diagnostico dedicado da Groq sem expor a chave.
- preparo de teste real com limpeza de estado e contato controlado.

Em máquinas que ainda não possuem Python 3.13 ou dependências instaladas, este comando ainda pode rodar parcialmente se `pandas` e `openpyxl` estiverem disponíveis, mas o `preflight.py` vai apontar o que falta para execução real.

## Checklist De Teste Real

Antes do primeiro teste real:

1. Use uma máquina Windows com Chrome instalado.
2. Instale Python 3.13+ e confira `python --version`.
3. Instale as dependências.
4. Preencha `GROQ_API_KEY`.
5. Rode `python preflight.py` e `python scripts/check_groq.py --chat` até não haver erros.
6. Limpe o controle de enviados para permitir um disparo novo:

```bash
python scripts/reset_state.py
```

Para limpar também reservas de testes anteriores:

```bash
python scripts/reset_state.py --reservas
```

7. Insira um contato controlado em `data/aniversariantes.xlsx` com aniversário no dia:

```bash
python scripts/seed_test_contact.py --nome "Cliente Teste" --telefone "11999999999"
```

8. Valide o canal WhatsApp isoladamente:

```bash
python scripts/whatsapp_smoke.py --telefone "11999999999"
```

9. Execute `python run.py --disparar-agora`.
10. Faça login no WhatsApp Web quando o Chrome abrir.
11. Verifique se a mensagem chega ao contato.
12. Responda com dia, horário e número de pessoas.
13. Confirme se a resposta da IA não contém `RESERVA_CONFIRMADA`.
14. Confira a reserva em `data/reservas.json`.

Com entry points instalados:

```bash
reservabot-reset-state
reservabot-seed-test-contact --nome "Cliente Teste" --telefone "11999999999"
reservabot-whatsapp-smoke --telefone "11999999999"
reservabot --disparar-agora
```

## Limites Conhecidos

- A Fase 1 depende do WhatsApp Web e de uma sessão Chrome local estável.
- O monitoramento lê a última mensagem da conversa aberta; múltiplas conversas simultâneas são uma limitação natural do canal Selenium.
- O dashboard não grava arquivos locais diretamente por restrição do navegador em modo `file://`.
- A integração oficial Meta Cloud API fica para a Fase 2.
