<h1 align="center">V9ProTray</h1>

<p align="center">
  <img src="assets/app.png" alt="Ícone do V9ProTray" title="Monitor de bateria do MCHOSE V9 Pro" width="180">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-0.1.0-blue" alt="Versão 0.1.0">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/platform-Windows%2011-0078D4" alt="Windows 11">
  <img src="https://img.shields.io/badge/headset-MCHOSE%20V9%20Pro-333333" alt="MCHOSE V9 Pro">
</p>

**Idioma:** Português | [English](README.md)

Monitor não oficial da bateria do **MCHOSE V9 Pro**. Lê a carga pelo receptor USB de **2,4 GHz** (ou pelo cabo USB) e mostra a porcentagem na área de notificação do Windows, sem depender do M HUB.

## O que o programa faz

- Mostra a porcentagem com número grande e alto contraste em dois estilos: bateria preenchida ou bateria sem preencher.
- Colore o ícone (ou só o número) por nível: verde, âmbar e vermelho; anima enquanto carrega.
- Indica carregando, carregado, dormindo e desconectado.
- Avisa quando a bateria atinge o limite configurado (padrão: 20%, crítico: 10%).
- Redescobre o fone sozinho e pode iniciar com o Windows.
- Interface em português (padrão), inglês e espanhol; a escolha fica salva.
- Inclui um diagnóstico de HID para inspecionar as coleções e a resposta bruta.

O foco é o **V9 Pro conectado pelo receptor 2,4 GHz**. O modo Bluetooth não expõe esta coleção HID e não é suportado. O modo com cabo USB usa o mesmo receptor/interface e também foi previsto.

## Como funciona

O V9 Pro é um dispositivo USB composto. A interface 0 expõe várias coleções HID; a de bateria é:

| Item | Valor |
| --- | --- |
| VID:PID | `291D:385D` |
| Interface | 0 |
| Coleção | `Col05` — Usage Page `FF90`, Usage `0001` |
| Relatório | ID `0x55`, 64 bytes |
| Comando | `55 65 01` + zeros até 64 bytes |
| Resposta | `55 65 <porcentagem> <status> ...` |

Status observados no M HUB:

| Valor | Significado |
| --- | --- |
| `2` | Descarregando |
| `3` | Carregando |
| `4` | Carregado |
| `26` | Dormindo |

O programa envia o comando de bateria a cada 5 segundos e lê a resposta no mesmo handle. Não altera configuração, EQ, firmware nem qualquer registro do fone.

> [!NOTE]
> A leitura foi validada no hardware em 2026-12-12 com o receptor 2,4 GHz, Windows 11 e o M HUB aberto: resposta `55 65 46 02`, ou seja, **70% descarregando**. Se o M HUB estiver ocupando a interface e a leitura falhar, feche-o e use **Atualizar agora**.

## Requisitos

- Windows 11.
- MCHOSE V9 Pro ligado, com o receptor 2,4 GHz conectado (recomendado) ou o cabo USB.
- Python 3.10 ou mais recente para rodar pelo código-fonte ou gerar o pacote.
- `vendor/hidapi.dll`, já incluído no repositório.

Não é necessário instalar o .NET SDK nem compilar extensão nativa.

## Instalação e primeiro uso

1. Abra o PowerShell na pasta do projeto.
2. Crie o ambiente e instale as dependências:

   ```powershell
   py -3 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Ligue o fone e conecte o receptor 2,4 GHz.
4. Rode o diagnóstico:

   ```powershell
   .\diagnostics.bat
   ```

   Se aparecer `BATTERY: NN%`, salve a coleção para acelerar as próximas inicializações:

   ```powershell
   .\diagnostics.bat --save
   ```

5. Inicie o monitor:

   ```powershell
   .\start-monitor.bat
   ```

O ícone pode ficar na área oculta da bandeja; clique na seta `^` ao lado do relógio para encontrá-lo.

## Criar o pacote portátil

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-build.txt
.\build.bat
```

O build gera `dist\V9ProTray-portable.zip`. Extraia e execute `V9ProTray.exe`; mantenha a pasta inteira, pois ela contém o runtime Python, a `hidapi.dll` e sua licença.

## Privacidade e dados

- Não envia telemetria nem faz requisições de rede.
- Lê apenas a resposta HID da bateria; a única escrita é o comando de consulta `55 65 01`.
- Preferências em `%LOCALAPPDATA%\V9ProTray\settings.json`.
- Inicialização automática opcional em `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`.
- Nenhuma senha, token ou credencial é armazenada.

## Menu da bandeja

Clique com o botão direito no ícone:

- **Atualizar agora**: procura o fone novamente.
- **Alerta em**: 10%, 15%, 20%, 25% ou 30% (padrão: 20%; crítico: 10%).
- **Iniciar com Windows**: liga/desliga a inicialização do usuário atual.
- **Idioma**: Português (padrão), English ou Español.
- **Estilo do ícone**: bateria preenchida ou bateria sem preencher.
- **Sair**: encerra o monitor.

Os alertas são reiniciados ao carregar, ao completar a carga ou quando a carga sobe pelo menos 5 pontos acima do limite.

## Diagnóstico

`diagnostics.bat` aceita:

| Comando | Uso |
| --- | --- |
| `.\diagnostics.bat` | Testa a coleção de bateria e mostra a resposta bruta |
| `.\diagnostics.bat --save` | Salva a coleção que respondeu |
| `.\diagnostics.bat --json` | Saída em JSON |
| `.\diagnostics.bat --watch` | Acompanha as mudanças continuamente; `Ctrl+C` encerra |
| `.\diagnostics.bat --timeout-ms 2000` | Aumenta a espera por resposta |

## Solução de problemas

- **Nenhuma coleção encontrada**: confirme o receptor 2,4 GHz e que o fone está ligado. Bluetooth não é suportado.
- **A coleção aparece, mas não há resposta**: acorde o fone, feche o M HUB e rode `--watch`.
- **O ícone não aparece**: procure na área oculta da bandeja.
- **O `.bat` não inicia**: confirme que `.venv\Scripts\python.exe` e `pythonw.exe` existem.
- **A porcentagem não muda**: o fone dorme após um tempo; ele volta a responder quando é ligado/movido. A última leitura continua visível em cinza.

## Estrutura do projeto

- `v9protray/protocol.py`: IDs HID, comando `55 65 01`, leitura e interpretação da resposta.
- `v9protray/discovery.py` e `reader.py`: descoberta, polling e reconexão.
- `v9protray/tray.py`: ícone, menu, animação e alertas.
- `v9protray/settings.py`: preferências e inicialização com o Windows.
- `probe.py`: ferramenta de diagnóstico.
- `vendor/hidapi.dll`: biblioteca HID para Windows.
- `diagnostics.bat`, `start-monitor.bat` e `build.bat`: atalhos e empacotamento.

## Créditos e referências

- [aipno/mchose-linux — `docs/HEADSET.md`](https://github.com/aipno/mchose-linux/blob/main/docs/HEADSET.md) — documentação do protocolo C-Media BLK do V9 Pro: comando `0x65`, resposta de bateria, status e layout dos relatórios `0x55`/`0xAA`. É a principal referência do protocolo usado aqui.
- [Darlingyuann/MCHOSE-Battery-Tray](https://github.com/Darlingyuann/MCHOSE-Battery-Tray) — confirmação independente da coleção `FF90:0001` do V9 Pro e do uso do relatório `0x55` no Windows.
- [Sapd/HeadsetControl](https://github.com/Sapd/HeadsetControl) — implementação da família C-Media BLK para outros fones MCHOSE, usada como referência cruzada.
- [pyhidapi (`hid`)](https://github.com/apmorton/pyhidapi) e [hidapi](https://github.com/libusb/hidapi) — acesso HID e DLL do Windows.
- [pystray](https://github.com/moses-palmer/pystray) e [Pillow](https://python-pillow.org/) — bandeja e desenho do ícone.

Projeto não oficial, sem vínculo com a MCHOSE. MCHOSE, M HUB e V9 Pro pertencem aos seus respectivos titulares.
