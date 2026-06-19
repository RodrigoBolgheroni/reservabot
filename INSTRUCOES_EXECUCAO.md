# Instrucoes de Execucao - ReservaBot Fase 1

Este arquivo explica como preparar, validar e executar o ReservaBot com seguranca.

## Aviso de Privacidade e Compliance

Antes de rodar testes reais:

- Nao use maquina, rede corporativa, numero de WhatsApp ou dados pessoais sem aprovacao.
- O bot pode enviar mensagens pelo WhatsApp Web e processar respostas usando a API externa da Groq.
- Nome, telefone e conteudo de conversa sao dados pessoais.
- Use apenas contatos de teste com consentimento claro.
- Nao desative verificacao SSL, por exemplo com `WDM_SSL_VERIFY=0`.
- Nao compartilhe nem versione o arquivo `.env`.

Para validar o sistema sem risco de envio real, use os testes offline.

## Requisitos

- Python 3.13+.
- Google Chrome instalado.
- Conta WhatsApp disponivel para login no WhatsApp Web.
- `GROQ_API_KEY` valida no arquivo `.env`.
- Ambiente aprovado para uso de WhatsApp Web + Groq.

## Setup

### Windows, ambiente final recomendado

```powershell
python --version
.\scripts\setup_windows.ps1 -TestarGroq
```

### macOS/Linux, ambiente de desenvolvimento

```bash
python3 --version
python3 -m pip install -r requirements.txt
python3 setup_project.py
```

## Validacao Segura Sem Envio Real

Rode estes comandos antes de qualquer teste com WhatsApp:

```bash
python3 preflight.py --testar-groq
python3 -m unittest discover -v
python3 scripts/audit_spec.py
python3 scripts/smoke_offline.py
```

Resultado esperado:

```text
preflight OK, exceto aviso de sistema se nao estiver no Windows
tests OK
audit_spec OK
smoke_offline OK
```

## Dashboard

Abra no navegador:

```text
dashboard/index.html
```

Se o navegador bloquear leitura automatica dos JSONs em modo `file://`, use os botoes `Enviados JSON` e `Reservas JSON` na aba Inicio.

## Teste Real Controlado

Use somente um numero de teste autorizado.

### Bash/macOS/Linux

```bash
NUMERO="11999999999"

python3 preflight.py --testar-groq
python3 scripts/reset_state.py
python3 scripts/seed_test_contact.py --nome "Amigo Teste" --telefone "$NUMERO"
python3 scripts/whatsapp_smoke.py --telefone "$NUMERO"
python3 run.py --disparar-agora --sem-scheduler
```

### PowerShell/Windows

```powershell
$NUMERO = "11999999999"

python preflight.py --testar-groq
python scripts\reset_state.py
python scripts\seed_test_contact.py --nome "Amigo Teste" --telefone $NUMERO
python scripts\whatsapp_smoke.py --telefone $NUMERO
python run.py --disparar-agora --sem-scheduler
```

O `whatsapp_smoke.py` abre a conversa sem enviar mensagem. Para enviar uma mensagem curta de teste de forma explicita:

```bash
python3 scripts/whatsapp_smoke.py --telefone "$NUMERO" --enviar
```

No Windows:

```powershell
python scripts\whatsapp_smoke.py --telefone $NUMERO --enviar
```

## Durante o Teste Real

1. O Chrome abre o WhatsApp Web.
2. Escaneie o QR Code se necessario.
3. Confirme que a conversa do numero de teste abriu.
4. Rode o fluxo completo com `run.py --disparar-agora --sem-scheduler`.
5. Peça para o contato responder algo como:

```text
Quero reservar amanhã às 20h para 4 pessoas
```

6. Verifique se a resposta da IA nao mostra `RESERVA_CONFIRMADA`.
7. Confira a reserva salva em:

```text
data/reservas.json
```

Para parar o bot:

```text
Ctrl+C
```

## Operacao Normal

Depois do teste real aprovado:

```bash
python3 run.py
```

No Windows:

```powershell
python run.py
```

Isso inicia WhatsApp, monitor de respostas e scheduler diario.

## Arquivos de Estado

- `data/aniversariantes.xlsx`: base de contatos.
- `data/enviados.json`: controle de mensagens enviadas no dia.
- `data/reservas.json`: reservas confirmadas.
- `data/chrome_profile/`: perfil persistente do Chrome/WhatsApp Web.

## Problemas Comuns

### Python errado

Se aparecer Python 3.9, 3.10, 3.11 ou 3.12:

```text
Instale/ative Python 3.13+
```

### Groq falhou

Rode:

```bash
python3 scripts/check_groq.py --chat
```

No Windows:

```powershell
python scripts\check_groq.py --chat
```

### Certificado corporativo / Zscaler

O projeto usa `truststore` e `certifi` para respeitar a loja de certificados do sistema. Se ainda houver erro SSL, nao desative SSL. Use uma rede/maquina aprovada ou peça apoio de TI.

### WhatsApp nao abriu

Verifique:

- Chrome instalado.
- Internet liberada.
- WhatsApp Web acessivel no navegador.
- Ambiente aprovado para Selenium.
- Se o ChromeDriver conseguiu ser baixado pelo `webdriver-manager`.

## O Que Falta Para Produção

Antes de usar com clientes reais:

- Aprovar ambiente de execucao.
- Aprovar uso da Groq com dados de conversa.
- Testar WhatsApp real com contato autorizado.
- Validar mensagem, tom do agente e fluxo de reserva.
- Definir rotina operacional para atualizar `aniversariantes.xlsx`.
- Confirmar quem pode acessar o dashboard local.

